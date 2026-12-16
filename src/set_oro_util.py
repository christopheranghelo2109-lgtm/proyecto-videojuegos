"""Utilidades para el etiquetado manual y la mayoría del set de oro (Persona B).

Uso desde la raíz del proyecto (``proyecto-videojuegos``)::

    python -m src.set_oro_util pendientes
    python -m src.set_oro_util etiquetar r_0259 positiva
    python -m src.set_oro_util mayoria            # solo informe, no escribe
    python -m src.set_oro_util mayoria --escribir # escribe etiqueta_final si hay mayoría

Reglas del contrato:
- ``etiqueta_B`` la completa únicamente Persona B; este módulo solo escribe esa columna
  (nunca ``etiqueta_A`` ni ``etiqueta_C``).
- ``etiqueta_final`` se calcula por mayoría simple de los tres votos (A, B y C).
- Si las tres etiquetas son distintas (empate 1-1-1) no se inventa un desempate:
  la fila queda con ``etiqueta_final`` vacía y se informa para que el equipo acuerde
  el criterio. Si falta algún voto, la fila también queda como incompleta.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RUTA_SET_ORO = RAIZ / "datos" / "set_oro.csv"
ETIQUETAS_VALIDAS = ("positiva", "negativa", "neutra")
COLUMNAS_ETIQUETAS = ("etiqueta_A", "etiqueta_B", "etiqueta_C")


def normalizar_etiqueta(valor) -> str | None:
    """Devuelve la etiqueta en minúsculas o None si la celda está vacía.

    Lanza ValueError si el texto no está vacío y no es una etiqueta permitida.
    """
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    texto = str(valor).strip().lower()
    if texto in ("", "nan", "none", "na"):
        return None
    if texto not in ETIQUETAS_VALIDAS:
        raise ValueError(
            f"Etiqueta inválida: {valor!r}. Valores permitidos: {', '.join(ETIQUETAS_VALIDAS)}."
        )
    return texto


def voto_mayoria(a, b, c) -> tuple[str | None, str]:
    """Calcula la etiqueta final por mayoría de tres votos.

    Devuelve ``(etiqueta_final, estado)`` donde estado es uno de:
    - ``"unanimidad"``: los tres votos coinciden (3/3).
    - ``"mayoria"``: dos votos coinciden y el tercero es distinto (2/3).
    - ``"empate"``: las tres etiquetas son distintas (1-1-1); no hay mayoría.
    - ``"incompleto"``: falta al menos un voto.
    """
    votos = [normalizar_etiqueta(v) for v in (a, b, c)]
    if any(v is None for v in votos):
        return None, "incompleto"
    conteo = Counter(votos)
    etiqueta, veces = conteo.most_common(1)[0]
    if veces == 3:
        return etiqueta, "unanimidad"
    if veces == 2:
        return etiqueta, "mayoria"
    return None, "empate"  # tres etiquetas distintas: el desempate lo decide el equipo


def leer_set_oro(ruta: Path | str = RUTA_SET_ORO) -> pd.DataFrame:
    """Lee set_oro.csv como texto para no alterar IDs, textos ni etiquetas vacías."""
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False, encoding="utf-8")
    esperadas = ["reseña_id", "texto", "etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"]
    faltan = [c for c in esperadas if c not in df.columns]
    if faltan:
        raise ValueError(f"Faltan columnas en {ruta}: {faltan}")
    return df


def _guardar_atomico(df: pd.DataFrame, ruta: Path | str) -> None:
    """Escribe el CSV en un archivo temporal y luego lo reemplaza (evita archivos a medias)."""
    ruta = Path(ruta)
    directorio = ruta.parent
    with tempfile.NamedTemporaryFile(
        "w", delete=False, suffix=".csv", encoding="utf-8", newline="", dir=directorio
    ) as tmp:
        nombre_tmp = tmp.name
    try:
        df.to_csv(nombre_tmp, index=False, encoding="utf-8")
        os.replace(nombre_tmp, ruta)
    finally:
        if os.path.exists(nombre_tmp):
            os.remove(nombre_tmp)


def etiquetas_pendientes(df: pd.DataFrame, columna: str = "etiqueta_B") -> pd.DataFrame:
    """Filas cuya etiqueta en ``columna`` está vacía."""
    if columna not in df.columns:
        raise ValueError(f"No existe la columna {columna}")
    vacias = df[columna].map(lambda v: normalizar_etiqueta(v) is None)
    return df[vacias].copy()


def escribir_etiqueta_B(
    ruta: Path | str,
    resena_id: str,
    etiqueta: str,
    *,
    forzar: bool = False,
) -> dict:
    """Registra el voto manual de Persona B para una reseña del set de oro.

    Solo modifica la celda ``etiqueta_B`` de la fila indicada. Si la fila ya tenía
    una etiqueta_B distinta y ``forzar`` es False, lanza ValueError para evitar
    cambios accidentales. Devuelve ``{"resena_id", "anterior", "nueva"}``.
    """
    nueva = normalizar_etiqueta(etiqueta)
    if nueva is None:
        raise ValueError("La etiqueta no puede estar vacía.")
    df = leer_set_oro(ruta)
    mascara = df["reseña_id"].astype(str).str.strip() == str(resena_id).strip()
    if mascara.sum() != 1:
        raise ValueError(f"reseña_id {resena_id!r}: se encontraron {int(mascara.sum())} filas (se esperaba 1).")
    idx = df.index[mascara][0]
    anterior = normalizar_etiqueta(df.at[idx, "etiqueta_B"])
    if anterior is not None and anterior != nueva and not forzar:
        raise ValueError(
            f"{resena_id} ya tiene etiqueta_B={anterior!r}; usa forzar=True si realmente quieres cambiarla."
        )
    df.at[idx, "etiqueta_B"] = nueva
    _guardar_atomico(df, ruta)
    return {"resena_id": str(resena_id), "anterior": anterior, "nueva": nueva}


def calcular_mayoria(ruta: Path | str, *, escribir: bool = False) -> dict:
    """Calcula la mayoría de A, B y C para las 30 reseñas del set de oro.

    Solo escribe ``etiqueta_final`` cuando ``escribir=True``. Las filas incompletas
    o con empate 1-1-1 quedan con ``etiqueta_final`` vacía. Devuelve un resumen con
    conteos, porcentajes de acuerdo y el detalle de filas sin mayoría.
    """
    df = leer_set_oro(ruta)
    estados = []
    finales = []
    for _, fila in df.iterrows():
        final, estado = voto_mayoria(fila["etiqueta_A"], fila["etiqueta_B"], fila["etiqueta_C"])
        finales.append(final or "")
        estados.append(estado)
    estados_serie = pd.Series(estados, index=df.index)
    filas_sin_mayoria = df.loc[estados_serie.isin(["empate", "incompleto"]), "reseña_id"].tolist()
    total = len(df)
    conteo = Counter(estados)
    if escribir:
        df["etiqueta_final"] = finales
        _guardar_atomico(df, ruta)
    resumen = {
        "total": total,
        "escrito": bool(escribir),
        "unanimidad_3_de_3": conteo.get("unanimidad", 0),
        "mayoria_2_de_3": conteo.get("mayoria", 0),
        "empate_1_1_1": conteo.get("empate", 0),
        "incompletas": conteo.get("incompleto", 0),
        "con_etiqueta_final": conteo.get("unanimidad", 0) + conteo.get("mayoria", 0),
        "unanimidad_pct": round(100 * conteo.get("unanimidad", 0) / total, 1) if total else 0.0,
        "acuerdo_mayoria_pct": round(
            100 * (conteo.get("unanimidad", 0) + conteo.get("mayoria", 0)) / total, 1
        ) if total else 0.0,
        "filas_sin_mayoria": filas_sin_mayoria,
    }
    return resumen


def _cli() -> int:
    # En consolas Windows (cp1252) algunos textos traen emojis u otros caracteres:
    # se fuerza UTF-8 con reemplazo para que imprimir nunca corte la ejecución.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Ayuda para etiquetar el set de oro (Persona B).")
    parser.add_argument("--ruta", default=str(RUTA_SET_ORO), help="Ruta a set_oro.csv")
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("pendientes", help="Muestra las reseñas que aún no tienen etiqueta_B")

    p_et = sub.add_parser("etiquetar", help="Registra manualmente etiqueta_B para una reseña")
    p_et.add_argument("resena_id")
    p_et.add_argument("etiqueta", choices=ETIQUETAS_VALIDAS)
    p_et.add_argument("--forzar", action="store_true", help="Sobrescribe una etiqueta_B existente distinta")

    p_may = sub.add_parser("mayoria", help="Calcula la mayoría de A, B y C")
    p_may.add_argument("--escribir", action="store_true", help="Escribe etiqueta_final en el CSV")

    args = parser.parse_args()
    ruta = Path(args.ruta)

    if args.comando == "pendientes":
        df = leer_set_oro(ruta)
        pend = etiquetas_pendientes(df)
        print(f"Set de oro: {len(df)} reseñas | con etiqueta_B: {len(df) - len(pend)} | pendientes: {len(pend)}")
        for _, fila in pend.iterrows():
            etiquetas = (
                f"A={fila['etiqueta_A'] or '-'} | C={fila['etiqueta_C'] or '-'}"
            )
            print(f"- {fila['reseña_id']} ({etiquetas}): {fila['texto']}")
        return 0

    if args.comando == "etiquetar":
        res = escribir_etiqueta_B(ruta, args.resena_id, args.etiqueta, forzar=args.forzar)
        print(f"etiqueta_B de {res['resena_id']}: {res['anterior'] or '(vacía)'} -> {res['nueva']}")
        return 0

    if args.comando == "mayoria":
        res = calcular_mayoria(ruta, escribir=args.escribir)
        for clave, valor in res.items():
            print(f"{clave}: {valor}")
        if res["empate_1_1_1"]:
            print(
                "AVISO: hay filas con tres votos distintos; no se inventó desempate. "
                "El equipo debe acordar el criterio antes de completar etiqueta_final."
            )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(_cli())
