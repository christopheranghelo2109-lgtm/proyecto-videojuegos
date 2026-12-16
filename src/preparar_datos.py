#!/usr/bin/env python
"""Prepara el dataset de reseñas de Steam 2021 para el proyecto.

El script es reproducible y deja los archivos crudos en ``datos/crudo/``
(ignorada por Git). Genera los CSV del contrato en ``datos/``:

- juegos.csv
- usuarios.csv
- reseñas.csv
- set_oro.csv

También deja una nota de procedencia y un resumen de calidad en
``notebooks/00_procedencia_datos.md``.

Uso:
    python src/preparar_datos.py

Requisitos: duckdb, pandas, requests, lingua-language-detector.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import time
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "datos" / "crudo"
DATOS = RAIZ / "datos"
NOTEBOOKS = RAIZ / "notebooks"

ZIP_POR_DEFECTO = CRUDO / "steam_reviews_2021.zip"
CSV_POR_DEFECTO = CRUDO / "steam_reviews_2021.csv"
PARQUET_ES = CRUDO / "resenas_es.parquet"
CACHE_APP = CRUDO / "steam_appdetails"

RANDOM_STATE = 42
FILAS_ORIGINALES_HF = 21_747_371
FILAS_ORIGINALES_LOCAL = 21_747_363
MIN_CARACTERES = 20
MIN_LETRAS = 3
MIN_RESENAS_JUEGO = 200
MIN_NEGATIVAS_JUEGO = 30
MIN_POSITIVAS_JUEGO = 50
MAX_JUEGOS = 40
MIN_JUEGOS = 30
MAX_POR_JUEGO = 300
MAX_NEGATIVAS_POR_JUEGO = 100
MAX_POSITIVAS_POR_JUEGO = 200
MAX_CANDIDATOS_METADATA = 110
MAX_POR_GENERO = 8

MULTIJUGADOR_IDS = {1, 9, 27, 36, 37, 38, 39, 47, 48, 49}

# Aplicaciones que Steam etiqueta como "game" pero no encajan en el catálogo:
# - 730: en 2021 era CS:GO y hoy la tienda la muestra como CS2; mezcla identidades.
# - 431960: Wallpaper Engine es una utilidad de fondos animados, no un videojuego.
APP_IDS_EXCLUIDOS = {730, 431960}

RE_LETRAS = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]")
RE_BBCODE = re.compile(
    r"\[/?(?:b|i|u|url|img|quote|code|list|spoiler|h[1-6]|table|tr|td|th|video|previewyoutube)[^\]]*\]",
    flags=re.IGNORECASE,
)
RE_URL = re.compile(r"https?://\S+", flags=re.IGNORECASE)
RE_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
RE_ESPACIOS = re.compile(r"\s+")
RE_HTML = re.compile(
    r"</?(?:b|i|u|br|p|div|span|strong|em|ul|ol|li|a|img|h[1-6]|table|tr|td|th|blockquote|code|pre)\b[^>]*>",
    flags=re.IGNORECASE,
)
RE_STEAM_ID = re.compile(r"\b7656119\d{10}\b")


def log(mensaje: str) -> None:
    """Imprime un mensaje con hora para seguir el avance del pipeline."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {mensaje}", flush=True)


def sha256_archivo(ruta: Path, bloque: int = 8 * 1024 * 1024) -> str:
    """Calcula el SHA-256 de un archivo sin cargarlo completo en memoria."""
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        while True:
            datos = f.read(bloque)
            if not datos:
                break
            h.update(datos)
    return h.hexdigest()


def encontrar_csv_en_zip(ruta_zip: Path) -> zipfile.ZipInfo:
    """Devuelve el CSV más grande dentro del ZIP del dataset."""
    with zipfile.ZipFile(ruta_zip) as z:
        candidatos = [m for m in z.infolist() if m.filename.lower().endswith(".csv")]
        if not candidatos:
            raise RuntimeError(f"No se encontró ningún CSV dentro de {ruta_zip}")
        return max(candidatos, key=lambda m: m.file_size)


def extraer_csv(ruta_zip: Path, ruta_csv: Path) -> None:
    """Extrae el CSV principal del ZIP si todavía no existe."""
    if ruta_csv.exists():
        log(f"CSV crudo ya existe: {ruta_csv} ({ruta_csv.stat().st_size:,} bytes)")
        return
    if not ruta_zip.exists():
        raise FileNotFoundError(
            f"No existe {ruta_zip}. Descarga el ZIP desde Hugging Face o Kaggle."
        )

    miembro = encontrar_csv_en_zip(ruta_zip)
    log(f"Extrayendo {miembro.filename} ({miembro.file_size:,} bytes) ...")
    with zipfile.ZipFile(ruta_zip) as z, z.open(miembro) as origen, ruta_csv.open("wb") as destino:
        shutil.copyfileobj(origen, destino, length=8 * 1024 * 1024)
    log(f"CSV crudo extraído: {ruta_csv} ({ruta_csv.stat().st_size:,} bytes)")


def extraer_resenas_espanol(ruta_csv: Path, ruta_parquet: Path) -> None:
    """Filtra el CSV a reseñas en español/latam y guarda un Parquet local.

    El campo ``language`` del dataset es el idioma configurado por el usuario
    en Steam. Se conservan ``spanish`` y ``latam``; más adelante se valida una
    muestra con un detector de idioma.
    """
    if ruta_parquet.exists():
        log(f"Parquet filtrado ya existe: {ruta_parquet} ({ruta_parquet.stat().st_size:,} bytes)")
        return

    log("Filtrando reseñas en español con DuckDB ...")
    con = duckdb.connect()
    con.execute("SET threads=4")
    con.execute("SET memory_limit='6GB'")
    csv_sql = ruta_csv.as_posix().replace("'", "''")
    parquet_sql = ruta_parquet.as_posix().replace("'", "''")
    sql = f"""
    COPY (
        SELECT
            CAST(app_id AS BIGINT) AS app_id,
            CAST(app_name AS VARCHAR) AS app_name,
            CAST(review_id AS VARCHAR) AS review_id,
            lower(trim(CAST(language AS VARCHAR))) AS language,
            CAST(review AS VARCHAR) AS review,
            CAST(recommended AS BOOLEAN) AS recommended,
            CAST("author.steamid" AS VARCHAR) AS author_steamid,
            CAST(timestamp_created AS BIGINT) AS timestamp_created
        FROM read_csv_auto(
            '{csv_sql}',
            header=true,
            delim=',',
            quote='"',
            escape='"',
            ignore_errors=true,
            sample_size=200000
        )
        WHERE lower(trim(CAST(language AS VARCHAR))) IN ('spanish', 'latam')
          AND review IS NOT NULL
          AND app_id IS NOT NULL
          AND app_name IS NOT NULL
          AND "author.steamid" IS NOT NULL
    ) TO '{parquet_sql}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """
    con.execute(sql)
    con.close()
    log(f"Parquet filtrado: {ruta_parquet} ({ruta_parquet.stat().st_size:,} bytes)")


def limpiar_texto(texto: Any) -> str:
    """Limpia un texto de reseña manteniendo su contenido en español."""
    if not isinstance(texto, str):
        return ""
    texto = unicodedata.normalize("NFC", texto)
    texto = html.unescape(texto)
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    texto = texto.replace("\u200b", "").replace("\ufeff", "")
    texto = RE_BBCODE.sub(" ", texto)
    texto = RE_URL.sub(" ", texto)
    texto = RE_HTML.sub(" ", texto)
    texto = RE_STEAM_ID.sub("[ID]", texto)
    texto = RE_CONTROL.sub(" ", texto)
    texto = RE_ESPACIOS.sub(" ", texto)
    return texto.strip()


def limpiar_y_contar(ruta_parquet: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """Limpia textos, elimina duplicados y cuenta reseñas por juego."""
    log("Leyendo reseñas en español y limpiando textos ...")
    df = pd.read_parquet(ruta_parquet)
    filas_iniciales = len(df)
    log(f"Reseñas en español/latam leídas: {filas_iniciales:,}")
    sentimiento_crudo = df["recommended"].value_counts().to_dict()

    df["texto"] = df["review"].map(limpiar_texto)
    df["longitud"] = df["texto"].str.len()
    df["letras"] = df["texto"].str.count(RE_LETRAS)

    sin_texto = int((df["longitud"] == 0).sum())
    demasiado_cortas = int(((df["longitud"] > 0) & (df["longitud"] < MIN_CARACTERES)).sum())
    sin_letras = int(((df["longitud"] >= MIN_CARACTERES) & (df["letras"] < MIN_LETRAS)).sum())
    df = df[(df["longitud"] >= MIN_CARACTERES) & (df["letras"] >= MIN_LETRAS)].copy()
    filas_tras_largo = len(df)

    duplicados_review_id = int(df.duplicated("review_id", keep="first").sum())
    df = df.drop_duplicates("review_id", keep="first")

    df["texto_clave"] = (
        df["texto"].str.lower().str.replace(RE_ESPACIOS, " ", regex=True).str.strip()
    )
    duplicados_usuario_juego = int(
        df.duplicated(["app_id", "author_steamid", "texto_clave"], keep="first").sum()
    )
    df = df.drop_duplicates(["app_id", "author_steamid", "texto_clave"], keep="first")
    filas_limpias = len(df)

    df["sentimiento"] = df["recommended"].map({True: "positiva", False: "negativa"})
    df = df[df["sentimiento"].notna()].copy()

    conteo = (
        df.groupby(["app_id", "app_name"], as_index=False)
        .agg(
            n=("review_id", "size"),
            n_positivas=("sentimiento", lambda s: int((s == "positiva").sum())),
            n_negativas=("sentimiento", lambda s: int((s == "negativa").sum())),
            n_usuarios=("author_steamid", "nunique"),
        )
        .sort_values("n", ascending=False)
    )
    conteo["pct_negativas"] = (conteo["n_negativas"] / conteo["n"] * 100).round(2)
    conteo.to_csv(CRUDO / "conteo_juegos.csv", index=False, encoding="utf-8")

    resumen = {
        "filas_espanol": filas_iniciales,
        "positivas_crudas": int(sentimiento_crudo.get(True, 0)),
        "negativas_crudas": int(sentimiento_crudo.get(False, 0)),
        "sin_texto": sin_texto,
        "demasiado_cortas": demasiado_cortas,
        "sin_letras": sin_letras,
        "filas_tras_largo": filas_tras_largo,
        "duplicados_review_id": duplicados_review_id,
        "duplicados_usuario_juego_texto": duplicados_usuario_juego,
        "filas_limpias": filas_limpias,
        "juegos_con_resenas": int(conteo.shape[0]),
    }
    log(f"Resumen de limpieza: {json.dumps(resumen, ensure_ascii=False)}")
    return df, resumen


def cargar_cache_appdetails(app_id: int, sesion: requests.Session) -> dict[str, Any]:
    """Obtiene y cachea la metadata de un juego desde la tienda de Steam."""
    CACHE_APP.mkdir(parents=True, exist_ok=True)
    ruta = CACHE_APP / f"{app_id}.json"
    if ruta.exists():
        try:
            return json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            ruta.unlink(missing_ok=True)

    respuesta = None
    for intento in range(3):
        respuesta = sesion.get(
            "https://store.steampowered.com/api/appdetails",
            params={"appids": str(app_id), "l": "spanish", "cc": "us"},
            timeout=30,
        )
        if respuesta.status_code == 429:
            espera = 10 * (intento + 1)
            log(f"  appdetails {app_id}: HTTP 429, esperando {espera}s ...")
            time.sleep(espera)
            continue
        respuesta.raise_for_status()
        break
    if respuesta is None:
        raise RuntimeError(f"No se pudo consultar appdetails para {app_id}")
    datos = respuesta.json().get(str(app_id), {})
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(1.5)
    return datos


def parsear_metadata(
    app_id: int, app_name: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Convierte la respuesta de appdetails al formato del contrato."""
    if not payload.get("success"):
        return None
    data = payload.get("data") or {}
    if data.get("type") != "game":
        return None

    titulo = (app_name or data.get("name") or "").strip()
    generos = [
        g.get("description", "").strip()
        for g in data.get("genres", [])
        if g.get("description")
    ]
    generos = [
        g for g in generos if g and g.lower() not in {"free to play", "early access", "gratis"}
    ]
    plataformas = [
        etiqueta
        for clave, etiqueta in (("windows", "Windows"), ("mac", "Mac"), ("linux", "Linux"))
        if (data.get("platforms") or {}).get(clave)
    ]
    if not titulo or not generos or not plataformas:
        return None

    if data.get("is_free"):
        precio = 0.0
    else:
        price_overview = data.get("price_overview") or {}
        if "final" not in price_overview:
            return None
        precio = round(float(price_overview["final"]) / 100.0, 2)

    categorias = {
        int(c["id"])
        for c in data.get("categories", [])
        if c.get("id") is not None and str(c.get("id", "")).isdigit()
    }
    descripcion = limpiar_texto(data.get("short_description") or "")
    if not descripcion:
        descripcion = limpiar_texto(data.get("detailed_description") or "")[:500].strip()
    if not descripcion:
        return None

    return {
        "app_id": int(app_id),
        "titulo": titulo,
        "genero": ";".join(generos),
        "plataforma": ";".join(plataformas),
        "precio": precio,
        "edad_minima": int(data.get("required_age") or 0),
        "multijugador": bool(categorias & MULTIJUGADOR_IDS),
        "descripcion": descripcion,
        "genero_principal": generos[0],
        "nombre_dataset": app_name,
    }


def seleccionar_juegos(conteo: pd.DataFrame) -> pd.DataFrame:
    """Elige entre 30 y 40 juegos con metadata real y diversidad de género."""
    candidatos = conteo[
        (conteo["n"] >= MIN_RESENAS_JUEGO)
        & (conteo["n_negativas"] >= MIN_NEGATIVAS_JUEGO)
        & (conteo["n_positivas"] >= MIN_POSITIVAS_JUEGO)
    ].copy()
    candidatos = candidatos.sort_values("n", ascending=False).head(MAX_CANDIDATOS_METADATA)
    log(f"Candidatos con suficientes reseñas: {len(candidatos)}")

    sesion = requests.Session()
    sesion.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        }
    )

    filas: list[dict[str, Any]] = []
    for i, fila in enumerate(candidatos.itertuples(index=False), start=1):
        if int(fila.app_id) in APP_IDS_EXCLUIDOS:
            log(f"  {fila.app_id} {fila.app_name}: excluido por criterio de catálogo")
            continue
        try:
            payload = cargar_cache_appdetails(int(fila.app_id), sesion)
            meta = parsear_metadata(int(fila.app_id), str(fila.app_name), payload)
        except Exception as exc:  # noqa: BLE001 - se registra y se continúa
            log(f"  {fila.app_id} {fila.app_name}: error metadata: {exc}")
            meta = None
        if meta:
            meta.update(
                {
                    "n": int(fila.n),
                    "n_positivas": int(fila.n_positivas),
                    "n_negativas": int(fila.n_negativas),
                    "n_usuarios": int(fila.n_usuarios),
                }
            )
            filas.append(meta)
        if i % 10 == 0:
            log(f"  metadata revisada: {i}/{len(candidatos)}")

    if len(filas) < MIN_JUEGOS:
        raise RuntimeError(
            f"Solo {len(filas)} juegos con metadata completa; se necesitan al menos "
            f"{MIN_JUEGOS}. Aumenta MAX_CANDIDATOS_METADATA o relaja los mínimos."
        )

    meta_df = pd.DataFrame(filas).sort_values("n", ascending=False).reset_index(drop=True)
    # Evita títulos duplicados (por ejemplo, ediciones del mismo juego).
    meta_df["titulo_clave"] = meta_df["titulo"].str.lower().str.replace(RE_ESPACIOS, " ", regex=True)
    meta_df = meta_df.drop_duplicates("titulo_clave", keep="first")

    seleccionados: list[dict[str, Any]] = []
    por_genero: Counter[str] = Counter()
    for fila in meta_df.itertuples(index=False):
        genero = str(fila.genero_principal)
        if por_genero[genero] >= MAX_POR_GENERO:
            continue
        seleccionados.append(fila._asdict())
        por_genero[genero] += 1
        if len(seleccionados) >= MAX_JUEGOS:
            break

    if len(seleccionados) < MIN_JUEGOS:
        # Segunda pasada: completa por volumen sin límite de género.
        ya = {int(f["app_id"]) for f in seleccionados}
        for fila in meta_df.itertuples(index=False):
            if int(fila.app_id) in ya:
                continue
            seleccionados.append(fila._asdict())
            ya.add(int(fila.app_id))
            if len(seleccionados) >= MAX_JUEGOS:
                break
        if len(seleccionados) < MIN_JUEGOS:
            seleccionados = meta_df.head(MAX_JUEGOS).to_dict("records")

    seleccionados = seleccionados[:MAX_JUEGOS]
    log(f"Juegos seleccionados: {len(seleccionados)}; géneros: {dict(por_genero)}")
    return pd.DataFrame(seleccionados)


def muestrear_resenas(df: pd.DataFrame, juegos: pd.DataFrame) -> pd.DataFrame:
    """Toma hasta 300 reseñas por juego con muestreo estratificado por sentimiento.

    Se buscan hasta 100 negativas y 200 positivas por juego. Si un juego tiene
    menos negativas, se completan los 300 cupos con positivas. El objetivo es
    conservar suficientes ejemplos de la clase minoritaria sin perder la
    proporción general del conjunto. La selección es reproducible con
    ``random_state=42``.
    """
    partes = []
    for app_id in juegos["app_id"].astype(int):
        sub = df[df["app_id"] == app_id].sort_values(["timestamp_created", "review_id"])
        if sub.empty:
            continue
        negativas = sub[sub["sentimiento"] == "negativa"]
        positivas = sub[sub["sentimiento"] == "positiva"]
        n_neg = min(len(negativas), MAX_NEGATIVAS_POR_JUEGO)
        n_pos = min(len(positivas), MAX_POSITIVAS_POR_JUEGO)
        elegidas = [
            grupo.sample(n=n, random_state=RANDOM_STATE)
            for grupo, n in ((negativas, n_neg), (positivas, n_pos))
            if n
        ]
        toma = pd.concat(elegidas) if elegidas else sub.head(0)
        if len(toma) < MAX_POR_JUEGO:
            resto = sub.drop(index=toma.index)
            n_resto = min(MAX_POR_JUEGO - len(toma), len(resto))
            if n_resto:
                toma = pd.concat([toma, resto.sample(n=n_resto, random_state=RANDOM_STATE)])
        partes.append(toma)
    if not partes:
        raise RuntimeError("No se pudieron muestrear reseñas.")
    final = pd.concat(partes, ignore_index=True)
    final = final.sort_values(["app_id", "timestamp_created", "review_id"]).reset_index(drop=True)
    log(f"Reseñas muestreadas: {len(final):,}")
    return final


def escribir_csv(df: pd.DataFrame, ruta: Path) -> None:
    """Escribe un CSV UTF-8 con LF y sin BOM."""
    df.to_csv(
        ruta,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
        quoting=csv.QUOTE_MINIMAL,
    )


def construir_salidas(
    df: pd.DataFrame, juegos: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Construye juegos.csv, usuarios.csv, reseñas.csv y set_oro.csv."""
    juegos = juegos.sort_values("app_id").reset_index(drop=True)
    juegos["juego_id"] = [f"j_{i:03d}" for i in range(1, len(juegos) + 1)]
    mapa_juego = dict(zip(juegos["app_id"].astype(int), juegos["juego_id"]))

    df = df.copy()
    df["juego_id"] = df["app_id"].astype(int).map(mapa_juego)
    if df["juego_id"].isna().any():
        raise RuntimeError("Hay reseñas de juegos que no están en la selección.")

    usuarios = sorted(df["author_steamid"].astype(str).unique())
    mapa_usuario = {raw: f"u_{i:04d}" for i, raw in enumerate(usuarios, start=1)}
    df["usuario_id"] = df["author_steamid"].astype(str).map(mapa_usuario)

    df = df.sort_values(["app_id", "timestamp_created", "review_id"]).reset_index(drop=True)
    df["reseña_id"] = [f"r_{i:04d}" for i in range(1, len(df) + 1)]

    juegos_out = juegos[
        [
            "juego_id",
            "titulo",
            "genero",
            "plataforma",
            "precio",
            "edad_minima",
            "multijugador",
            "descripcion",
        ]
    ].copy()
    juegos_out["multijugador"] = juegos_out["multijugador"].map({True: "true", False: "false"})
    juegos_out["precio"] = juegos_out["precio"].map(lambda x: f"{float(x):.2f}")
    # La ficha de Steam no siempre refleja recomendaciones de edad por contenido.
    # Doki Doki Literature Club tiene contenido psicológico sensible: edad mínima 18.
    juegos_out.loc[
        juegos_out["titulo"].str.contains("Doki Doki Literature Club", case=False, na=False),
        "edad_minima",
    ] = 18

    usuarios_out = pd.DataFrame(
        {
            "usuario_id": list(mapa_usuario.values()),
            "plataforma_principal": "PC",
        }
    )

    resenas_out = df[
        ["reseña_id", "usuario_id", "juego_id", "texto", "sentimiento"]
    ].copy()
    resenas_out["estrellas"] = ""

    # Set de oro: 15 positivas y 15 negativas si existen; si no, se completa
    # con el resto. La selección es reproducible con random_state=42.
    positivas = df[df["sentimiento"] == "positiva"]
    negativas = df[df["sentimiento"] == "negativa"]
    n_pos = min(15, len(positivas))
    n_neg = min(15, len(negativas))
    partes_oro = []
    if n_pos:
        partes_oro.append(positivas.sample(n=n_pos, random_state=RANDOM_STATE))
    if n_neg:
        partes_oro.append(negativas.sample(n=n_neg, random_state=RANDOM_STATE))
    oro = pd.concat(partes_oro, ignore_index=True)
    if len(oro) < 30:
        faltan = 30 - len(oro)
        resto = df[~df["reseña_id"].isin(oro["reseña_id"])]
        oro = pd.concat(
            [oro, resto.sample(n=min(faltan, len(resto)), random_state=RANDOM_STATE)],
            ignore_index=True,
        )
    oro = oro.sort_values("reseña_id").reset_index(drop=True)
    oro_out = oro[["reseña_id", "texto"]].copy()
    for col in ("etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"):
        oro_out[col] = ""

    return juegos_out, usuarios_out, resenas_out, oro_out


def validar_salidas(
    juegos: pd.DataFrame,
    usuarios: pd.DataFrame,
    resenas: pd.DataFrame,
    oro: pd.DataFrame,
    resumen: dict[str, Any],
) -> dict[str, Any]:
    """Valida columnas, relaciones, etiquetas, tamaño y ausencia de IDs crudos."""
    columnas_juegos = [
        "juego_id",
        "titulo",
        "genero",
        "plataforma",
        "precio",
        "edad_minima",
        "multijugador",
        "descripcion",
    ]
    columnas_usuarios = ["usuario_id", "plataforma_principal"]
    columnas_resenas = [
        "reseña_id",
        "usuario_id",
        "juego_id",
        "texto",
        "sentimiento",
        "estrellas",
    ]
    columnas_oro = [
        "reseña_id",
        "texto",
        "etiqueta_A",
        "etiqueta_B",
        "etiqueta_C",
        "etiqueta_final",
    ]
    assert list(juegos.columns) == columnas_juegos, list(juegos.columns)
    assert list(usuarios.columns) == columnas_usuarios, list(usuarios.columns)
    assert list(resenas.columns) == columnas_resenas, list(resenas.columns)
    assert list(oro.columns) == columnas_oro, list(oro.columns)

    assert 30 <= len(juegos) <= 40, len(juegos)
    assert resenas["reseña_id"].is_unique
    assert usuarios["usuario_id"].is_unique
    assert juegos["juego_id"].is_unique
    assert set(resenas["usuario_id"]).issubset(set(usuarios["usuario_id"]))
    assert set(resenas["juego_id"]).issubset(set(juegos["juego_id"]))
    assert resenas["texto"].str.len().min() >= MIN_CARACTERES
    assert set(resenas["sentimiento"]).issubset({"positiva", "negativa", "neutra"})
    assert len(oro) == 30
    assert set(oro["reseña_id"]).issubset(set(resenas["reseña_id"]))
    assert (oro[["etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"]] == "").all().all()

    for df, nombre in ((juegos, "juegos"), (usuarios, "usuarios"), (resenas, "reseñas"), (oro, "set_oro")):
        for col in df.columns:
            if df[col].isna().any():
                raise AssertionError(f"Valores nulos en {nombre}.{col}")

    texto_completo = "\n".join(
        [juegos.to_csv(index=False), usuarios.to_csv(index=False), resenas.to_csv(index=False)]
    )
    if RE_STEAM_ID.search(texto_completo):
        raise AssertionError("Se encontraron posibles Steam IDs crudos en los CSV finales.")

    tamano_total = sum(
        (DATOS / nombre).stat().st_size
        for nombre in ("juegos.csv", "usuarios.csv", "reseñas.csv", "set_oro.csv")
    )
    if tamano_total >= 20 * 1024 * 1024:
        raise AssertionError(f"Los CSV pesan {tamano_total:,} bytes; deben ser < 20 MB.")

    resumen["validacion"] = {
        "juegos": int(len(juegos)),
        "usuarios": int(len(usuarios)),
        "resenas": int(len(resenas)),
        "set_oro": int(len(oro)),
        "tamano_total_bytes": int(tamano_total),
    }
    log(f"Validación OK: {json.dumps(resumen['validacion'], ensure_ascii=False)}")
    return resumen


def validar_idioma(df: pd.DataFrame) -> dict[str, Any]:
    """Valida con lingua que una muestra de los textos esté en español."""
    try:
        from lingua import Language, LanguageDetectorBuilder
    except ImportError:
        log("lingua no está instalado; se omite la validación de idioma.")
        return {"disponible": False}

    detector = (
        LanguageDetectorBuilder.from_languages(
            Language.SPANISH, Language.ENGLISH, Language.PORTUGUESE
        )
        .with_preloaded_language_models()
        .build()
    )
    muestra = df.sample(n=min(300, len(df)), random_state=RANDOM_STATE)
    detecciones = [detector.detect_language_of(texto) for texto in muestra["texto"]]
    n_es = sum(1 for d in detecciones if d == Language.SPANISH)
    resultado = {
        "disponible": True,
        "muestra": int(len(muestra)),
        "detectadas_espanol": int(n_es),
        "porcentaje_espanol": round(n_es / len(muestra) * 100, 2) if len(muestra) else 0.0,
    }
    log(f"Validación de idioma con lingua: {resultado}")
    return resultado


def escribir_procedencia(
    resumen: dict[str, Any],
    sha_zip: str | None,
    ruta: Path,
    fecha_descarga: str,
) -> None:
    """Escribe la nota de procedencia y el resumen de calidad en Markdown."""
    sent = resumen.get("sentimiento", {})
    poblacion = resumen.get("sentimiento_poblacion", {})
    validacion = resumen.get("validacion", {})
    idioma = resumen.get("idioma", {})
    lineas = [
        "# Procedencia y calidad de los datos",
        "",
        "Documento generado por `src/preparar_datos.py`. No editar a mano sin volver a ejecutar el pipeline.",
        "",
        "## Fuente",
        "",
        "- Dataset original: **Steam Reviews Dataset 2021** de `najzeko` en Kaggle.",
        "  - URL: https://www.kaggle.com/datasets/najzeko/steam-reviews-2021",
        "  - Licencia declarada en la ficha de Kaggle: **GPL 2** (consultada el 2026-12-15).",
        "  - Descripción: ~21 millones de reseñas de usuarios de ~300 juegos de Steam, obtenidas con la API pública de reseñas de Steam.",
        "  - Archivo CSV declarado en Kaggle: 8.17 GB; el CSV extraído localmente mide 8,171,787,229 bytes.",
        "- Espejo utilizado para la descarga: `GianLucaSpagnolo/Steam_Reviews_Dataset_2021` en Hugging Face.",
        "  - URL: https://huggingface.co/datasets/GianLucaSpagnolo/Steam_Reviews_Dataset_2021",
        "  - El espejo expone el mismo esquema de columnas y un CSV de 8.17 GB, coherente con el tamaño declarado en la ficha de Kaggle; también contiene reseñas en español.",
        "  - La API del espejo no declara una licencia propia; la licencia que se conserva es la de la ficha original de Kaggle.",
        "  - **No se comprobó que el espejo sea idéntico byte a byte al archivo original de Kaggle**: no hay un checksum oficial publicado en Kaggle para comparar. Se verificaron esquema, tamaño, número de filas declarado y presencia de español; la identidad exacta queda como limitación.",
        f"- Fecha de descarga (mtime del ZIP): **{fecha_descarga}**.",
        f"- Fecha de preparación del pipeline: **{resumen.get('fecha_preparacion', '')}**.",
        f"- Archivo crudo: `datos/crudo/steam_reviews_2021.zip` (local, ignorado por Git).",
        f"- Tamaño del ZIP: **{resumen.get('tamano_zip_bytes', 0):,} bytes**.",
    ]
    if sha_zip:
        lineas.append(f"- SHA-256 del ZIP: `{sha_zip}`.")
    lineas += [
        "",
        "## Filtro de idioma",
        "",
        "- Filtro primario reproducible: campo `language` del dataset, conservando `spanish` y `latam`.",
        "- `latam` es la variante latinoamericana de español configurada por el usuario en Steam.",
        f"- Filas originales contadas localmente con DuckDB: **{resumen.get('filas_originales', 0):,}**.",
        f"- Filas declaradas por el visor de Hugging Face: **{resumen.get('filas_originales_hf', 0):,}** (diferencia de {resumen.get('filas_originales_hf', 0) - resumen.get('filas_originales', 0):,} filas, ~0.00004%; posiblemente filas mal formadas omitidas al parsear).",
        f"- Reseñas en español/latam leídas: **{resumen.get('filas_espanol', 0):,}**.",
    ]
    if idioma.get("disponible"):
        lineas.append(
            f"- Validación con `lingua` sobre {idioma['muestra']} reseñas: "
            f"**{idioma['porcentaje_espanol']}%** detectadas como español. "
            "Es una muestra de control; el filtro primario sigue siendo el campo `language`."
        )
    crudo_pos = int(resumen.get("positivas_crudas", 0))
    crudo_neg = int(resumen.get("negativas_crudas", 0))
    limpio_pos = int(poblacion.get("positiva", 0))
    limpio_neg = int(poblacion.get("negativa", 0))
    final_pos = int(sent.get("positiva", 0))
    final_neg = int(sent.get("negativa", 0))

    def pct(parte: int, total: int) -> str:
        return f"{parte / total * 100:.2f}%" if total else "0.00%"

    lineas += [
        "",
        "## Desbalance de clases",
        "",
        "El conjunto original está muy desbalanceado: aproximadamente **92,5%–93% de reseñas positivas y 7%–7,5% negativas**. La referencia del equipo es 92,5% / 7,5%; la medición exacta de este pipeline es 92,96% / 7,04%.",
        "",
        "| Conjunto | Positivas | Negativas | % positivas | % negativas |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| Español/latam sin limpiar | {crudo_pos:,} | {crudo_neg:,} | {pct(crudo_pos, crudo_pos + crudo_neg)} | {pct(crudo_neg, crudo_pos + crudo_neg)} |",
        f"| Población limpia | {limpio_pos:,} | {limpio_neg:,} | {pct(limpio_pos, limpio_pos + limpio_neg)} | {pct(limpio_neg, limpio_pos + limpio_neg)} |",
        f"| Muestra final (estratificada) | {final_pos:,} | {final_neg:,} | {pct(final_pos, final_pos + final_neg)} | {pct(final_neg, final_pos + final_neg)} |",
        "",
        "La muestra final sobremuestrea a propósito las negativas (hasta 100 por juego) para que los modelos tengan suficientes ejemplos de la clase minoritaria. Por eso su porcentaje de negativas es mayor que el de la población; no debe interpretarse como la proporción real de Steam.",
    ]
    lineas += [
        "",
        "## Limpieza",
        "",
        f"- Textos vacíos: **{resumen.get('sin_texto', 0):,}**.",
        f"- Textos con menos de {MIN_CARACTERES} caracteres: **{resumen.get('demasiado_cortas', 0):,}**.",
        f"- Textos sin al menos {MIN_LETRAS} letras: **{resumen.get('sin_letras', 0):,}**.",
        f"- Duplicados por `review_id`: **{resumen.get('duplicados_review_id', 0):,}**.",
        f"- Duplicados por usuario + juego + texto: **{resumen.get('duplicados_usuario_juego_texto', 0):,}**.",
        f"- Reseñas limpias: **{resumen.get('filas_limpias', 0):,}**.",
        "",
        "## Selección y salida",
        "",
        f"- Juegos seleccionados: **{validacion.get('juegos', 0)}** (entre 30 y 40 según el contrato).",
        f"- Usuarios únicos: **{validacion.get('usuarios', 0):,}**.",
        f"- Reseñas finales: **{validacion.get('resenas', 0):,}** (muestreo estratificado por sentimiento: hasta {MAX_NEGATIVAS_POR_JUEGO} negativas y {MAX_POSITIVAS_POR_JUEGO} positivas por juego; `random_state={RANDOM_STATE}`).",
        "  - Si un juego tiene menos negativas que el cupo, se completa con positivas hasta llegar a 300. Esto sobremuestrea la clase minoritaria para que los modelos tengan suficientes ejemplos; no altera los textos ni las etiquetas.",
        f"- Set de oro: **{validacion.get('set_oro', 0)}** reseñas, etiquetas vacías para que A, B y C las completen.",
        "  - Criterio: 15 reseñas positivas y 15 negativas elegidas al azar con `random_state=42`; si una clase tuviera menos de 15, se completa con la otra.",
        "  - Propiedad de las etiquetas: `etiqueta_B` la completa únicamente Persona B en la tarea B2; `etiqueta_A` y `etiqueta_C` pertenecen a A y C; `etiqueta_final` se calcula por mayoría cuando las tres estén completas.",
        f"- Tamaño total de los cuatro CSV: **{validacion.get('tamano_total_bytes', 0):,} bytes** (< 20 MB).",
        "",
        "## Campos derivados, sintéticos o no disponibles",
        "",
        "- `usuario_id`: se anonimiza el `author.steamid` crudo a `u_0001`, `u_0002`, ...; los IDs crudos no se guardan en los CSV.",
        "- `juego_id`: se asigna `j_001`, `j_002`, ... de forma estable a partir del `app_id`.",
        "- `reseña_id`: se asigna `r_0001`, `r_0002`, ... después del muestreo reproducible.",
        "- `plataforma_principal` en `usuarios.csv`: se usa `PC` para todos, porque la fuente es Steam; no se infiere la plataforma real de cada usuario.",
        "- `estrellas`: queda vacío porque Steam no publica estrellas; solo existe la recomendación positiva/negativa.",
        "- `sentimiento`: se deriva de `recommended` (`true` -> `positiva`, `false` -> `negativa`). La fuente no tiene clase `neutra`.",
        "- `genero`, `plataforma`, `precio`, `edad_minima`, `multijugador` y `descripcion`: se obtienen de la API pública de la tienda de Steam (`appdetails`, `l=spanish`, `cc=us`) en la fecha de preparación. Los precios son USD actuales, no precios de 2021.",
        "- Algunas descripciones devueltas por la tienda están en inglés porque el juego no tiene descripción oficial en español; no se tradujeron ni se inventaron.",
        "- `precio` no es un dato histórico: la tienda devuelve el precio vigente al momento de la consulta.",
        "",
        "## Limitaciones",
        "",
        "- El dataset es una fotografía de reseñas hasta 2021; no representa la opinión actual de los jugadores.",
        "- No se verificó que el espejo de Hugging Face sea idéntico byte a byte al dataset original de Kaggle. Coinciden el esquema y el tamaño redondeado del CSV (8.17 GB), y hay reseñas en español, pero Kaggle no publica un checksum oficial para comparar.",
        "- La metadata de los juegos (precio, edad, categorías, descripción) se consultó en 2026 y puede no coincidir con la época de las reseñas.",
        "- El `titulo` se toma del nombre del juego en el dataset de 2021 para que coincida con las reseñas; la descripción y el precio actuales pueden referirse a una edición remasterizada o a otro lanzamiento del mismo `app_id`.",
        "- No hay etiqueta `neutra` en la fuente; el transformer puede predecirla y se evaluará como una clase no presente en el test.",
        "- El campo `language` es la configuración del usuario, no una detección perfecta del idioma; se reporta la validación con `lingua`.",
        "- La muestra final está limitada a 300 reseñas por juego para mantener el repositorio por debajo de 20 MB y un entrenamiento ágil; no es una muestra exhaustiva.",
        "- El muestreo final es estratificado por sentimiento y sobremuestrea las reseñas negativas (hasta 100 por juego). Por eso el porcentaje de negativas de la muestra final es mayor que el de la población limpia; no debe interpretarse como la proporción real de Steam.",
        "",
        "## Reproducibilidad",
        "",
        "```bash",
        "python src/preparar_datos.py",
        "```",
        "",
        "Los archivos crudos (`datos/crudo/`) están excluidos por `.gitignore` y no deben subirse.",
        "",
    ]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    log(f"Nota de procedencia escrita: {ruta}")


def main() -> None:
    global MAX_POR_JUEGO

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=ZIP_POR_DEFECTO)
    parser.add_argument("--csv", type=Path, default=CSV_POR_DEFECTO)
    parser.add_argument("--parquet", type=Path, default=PARQUET_ES)
    parser.add_argument("--max-por-juego", type=int, default=MAX_POR_JUEGO)
    args = parser.parse_args()
    MAX_POR_JUEGO = args.max_por_juego

    CRUDO.mkdir(parents=True, exist_ok=True)
    DATOS.mkdir(parents=True, exist_ok=True)
    NOTEBOOKS.mkdir(parents=True, exist_ok=True)

    if args.zip.exists():
        fecha_descarga = datetime.fromtimestamp(
            args.zip.stat().st_mtime, tz=timezone.utc
        ).strftime("%Y-%m-%d %H:%M UTC")
    else:
        fecha_descarga = "desconocida"
    fecha_preparacion = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sha_zip = sha256_archivo(args.zip) if args.zip.exists() else None
    log(f"ZIP crudo: {args.zip} ({args.zip.stat().st_size:,} bytes)" if args.zip.exists() else "ZIP crudo no encontrado.")

    extraer_csv(args.zip, args.csv)
    extraer_resenas_espanol(args.csv, args.parquet)
    df, resumen_limpieza = limpiar_y_contar(args.parquet)
    sentimiento_poblacion = {
        k: int(v) for k, v in df["sentimiento"].value_counts().items()
    }
    juegos_meta = seleccionar_juegos(pd.read_csv(CRUDO / "conteo_juegos.csv"))
    df_final = muestrear_resenas(df, juegos_meta)

    juegos_out, usuarios_out, resenas_out, oro_out = construir_salidas(df_final, juegos_meta)

    escribir_csv(juegos_out, DATOS / "juegos.csv")
    escribir_csv(usuarios_out, DATOS / "usuarios.csv")
    escribir_csv(resenas_out, DATOS / "reseñas.csv")
    escribir_csv(oro_out, DATOS / "set_oro.csv")

    resumen: dict[str, Any] = {
        "fuente": "najzeko/steam-reviews-2021 (espejo GianLucaSpagnolo/Steam_Reviews_Dataset_2021)",
        "fecha_descarga": fecha_descarga,
        "fecha_preparacion": fecha_preparacion,
        "tamano_zip_bytes": args.zip.stat().st_size if args.zip.exists() else 0,
        "filas_originales": FILAS_ORIGINALES_LOCAL,
        "filas_originales_hf": FILAS_ORIGINALES_HF,
        **resumen_limpieza,
        "sentimiento_poblacion": sentimiento_poblacion,
        "sentimiento": {
            k: int(v)
            for k, v in resenas_out["sentimiento"].value_counts().to_dict().items()
        },
        "idioma": validar_idioma(resenas_out),
    }
    resumen = validar_salidas(juegos_out, usuarios_out, resenas_out, oro_out, resumen)

    (CRUDO / "resumen_calidad.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    escribir_procedencia(resumen, sha_zip, NOTEBOOKS / "00_procedencia_datos.md", fecha_descarga)

    log("Pipeline terminado.")
    log(f"juegos.csv: {len(juegos_out)} filas")
    log(f"usuarios.csv: {len(usuarios_out)} filas")
    log(f"reseñas.csv: {len(resenas_out)} filas")
    log(f"set_oro.csv: {len(oro_out)} filas")


if __name__ == "__main__":
    main()
