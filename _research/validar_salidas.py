"""Validación independiente de los cuatro CSV del contrato.

No modifica archivos: solo lee, comprueba y reporta.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
RE_STEAM = re.compile(r"\b7656119\d{10}\b")

ESPERADO = {
    "juegos.csv": ["juego_id", "titulo", "genero", "plataforma", "precio", "edad_minima", "multijugador", "descripcion"],
    "usuarios.csv": ["usuario_id", "plataforma_principal"],
    "reseñas.csv": ["reseña_id", "usuario_id", "juego_id", "texto", "sentimiento", "estrellas"],
    "set_oro.csv": ["reseña_id", "texto", "etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"],
}

reporte: dict[str, object] = {"archivos": {}, "validaciones": []}


def ok(mensaje: str) -> None:
    reporte["validaciones"].append({"estado": "ok", "detalle": mensaje})


for nombre, columnas in ESPERADO.items():
    ruta = DATOS / nombre
    crudo = ruta.read_bytes()
    assert not crudo.startswith(b"\xef\xbb\xbf"), f"{nombre} tiene BOM"
    assert b"\r\n" not in crudo, f"{nombre} usa CRLF"
    texto = crudo.decode("utf-8")
    df = pd.read_csv(ruta, encoding="utf-8")
    assert list(df.columns) == columnas, (nombre, list(df.columns))
    obligatorias = [c for c in columnas if c not in {"estrellas", "etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"}]
    assert not df[obligatorias].isna().any().any(), f"{nombre} tiene nulos en columnas obligatorias"
    assert not RE_STEAM.search(texto), f"{nombre} contiene Steam IDs crudos"
    reporte["archivos"][nombre] = {
        "filas": int(len(df)),
        "bytes": len(crudo),
        "sha256": hashlib.sha256(crudo).hexdigest(),
    }
    ok(f"{nombre}: columnas exactas, UTF-8 sin BOM, LF, sin nulos obligatorios ni Steam IDs")

juegos = pd.read_csv(DATOS / "juegos.csv", encoding="utf-8", dtype=str, keep_default_na=False)
usuarios = pd.read_csv(DATOS / "usuarios.csv", encoding="utf-8", dtype=str, keep_default_na=False)
resenas = pd.read_csv(DATOS / "reseñas.csv", encoding="utf-8", dtype=str, keep_default_na=False)
oro = pd.read_csv(DATOS / "set_oro.csv", encoding="utf-8", dtype=str, keep_default_na=False)

assert len(juegos) == 40, len(juegos)
assert len(resenas) == 12000, len(resenas)
assert len(oro) == 30, len(oro)
ok("Conteos exactos: 40 juegos, 12.000 reseñas, 30 filas en set_oro")

assert juegos["juego_id"].is_unique and juegos["titulo"].is_unique
assert usuarios["usuario_id"].is_unique
assert resenas["reseña_id"].is_unique
ok("IDs únicos: juego_id, titulo, usuario_id y reseña_id")

assert set(resenas["usuario_id"]) <= set(usuarios["usuario_id"])
assert set(resenas["juego_id"]) <= set(juegos["juego_id"])
assert set(oro["reseña_id"]) <= set(resenas["reseña_id"])
ok("Relaciones válidas: reseñas -> usuarios, reseñas -> juegos, set_oro -> reseñas")

assert set(juegos["multijugador"]) <= {"true", "false"}
assert set(juegos["plataforma"].str.split(";").explode()) <= {"Windows", "Mac", "Linux"}
assert (juegos["precio"].astype(float) >= 0).all()
assert (juegos["edad_minima"].astype(int) >= 0).all()
assert (juegos["genero"] != "").all() and (juegos["descripcion"] != "").all()
ok("juegos.csv: multijugador true/false, plataformas válidas, precio y edad no negativos, género y descripción no vacíos")

assert set(resenas["sentimiento"]) <= {"positiva", "negativa", "neutra"}
assert resenas["sentimiento"].isin(["positiva", "negativa"]).all()
assert (resenas["estrellas"] == "").all()
assert resenas["texto"].str.len().min() >= 20
assert len(resenas) == len(resenas.drop_duplicates(["usuario_id", "juego_id", "texto"]))
ok("reseñas.csv: sentimiento solo positiva/negativa (la fuente no tiene neutra), estrellas vacías, textos >=20 caracteres y sin duplicados usuario+juego+texto")

assert (oro[["etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"]] == "").all().all()
ok("set_oro.csv: etiqueta_A, etiqueta_B, etiqueta_C y etiqueta_final siguen vacías")

textos = resenas.set_index("reseña_id")["texto"]
assert (oro["texto"] == oro["reseña_id"].map(textos)).all()
sentimiento_oro = oro["reseña_id"].map(resenas.set_index("reseña_id")["sentimiento"])
conteo_oro = sentimiento_oro.value_counts().to_dict()
assert conteo_oro.get("positiva", 0) == 15 and conteo_oro.get("negativa", 0) == 15, conteo_oro
ok(f"set_oro.csv: los 30 textos coinciden con reseñas y hay 15 positivas / 15 negativas ({conteo_oro})")

por_juego = resenas.groupby("juego_id").agg(
    n=("reseña_id", "size"),
    negativas=("sentimiento", lambda s: int((s == "negativa").sum())),
    positivas=("sentimiento", lambda s: int((s == "positiva").sum())),
)
assert (por_juego["n"] == 300).all()
assert por_juego["negativas"].min() >= 30
ok(f"Por juego: 300 reseñas exactas; mínimo de negativas por juego = {int(por_juego['negativas'].min())}")

total_bytes = sum((DATOS / n).stat().st_size for n in ESPERADO)
assert total_bytes < 20 * 1024 * 1024
ok(f"Tamaño total de los cuatro CSV: {total_bytes:,} bytes (< 20 MB)")

reporte["resumen"] = {
    "juegos": int(len(juegos)),
    "usuarios": int(len(usuarios)),
    "resenas": int(len(resenas)),
    "set_oro": int(len(oro)),
    "sentimiento": {k: int(v) for k, v in resenas["sentimiento"].value_counts().items()},
    "sentimiento_set_oro": {k: int(v) for k, v in conteo_oro.items()},
    "por_juego_min": int(por_juego["n"].min()),
    "por_juego_max": int(por_juego["n"].max()),
    "negativas_por_juego_min": int(por_juego["negativas"].min()),
    "caracteres_promedio": round(float(resenas["texto"].str.len().mean()), 1),
    "caracteres_mediana": int(resenas["texto"].str.len().median()),
    "total_bytes": int(total_bytes),
}
print(json.dumps(reporte, ensure_ascii=False, indent=2))
