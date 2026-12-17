"""Calcula el set de oro y sus métricas cuando A, B y C hayan votado.

Ejecutar desde la raíz con python -m src.actualizar_set_oro.
Los empates de tres votos distintos se asignan a neutra.
"""

import csv
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
VALIDAS = {"positiva", "negativa", "neutra"}


def leer(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        return list(lector), lector.fieldnames


def guardar(ruta, filas, campos):
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def actualizar(raiz=RAIZ):
    oro_ruta = raiz / "datos/set_oro.csv"
    tabla_ruta = raiz / "datos/tabla_comparativa.csv"
    detalle_ruta = raiz / "modelos/tabla_comparativa_detalle.csv"
    oro, campos_oro = leer(oro_ruta)
    if not oro:
        raise ValueError("El set de oro está vacío.")
    finales = {}
    for fila in oro:
        votos = [fila.get("etiqueta_" + persona, "").strip().lower() for persona in "ABC"]
        if not all(v in VALIDAS for v in votos):
            raise ValueError("Faltan votos válidos de A, B o C. No se modificó ningún archivo.")
        conteo = Counter(votos)
        etiqueta, cantidad = conteo.most_common(1)[0]
        identificador = fila["reseña_id"]
        if identificador in finales:
            raise ValueError("Hay identificadores duplicados en el set de oro.")
        finales[identificador] = etiqueta if cantidad >= 2 else "neutra"
        fila["etiqueta_final"] = finales[identificador]

    clasicos, _ = leer(raiz / "modelos/predicciones_set_oro_clasicos.csv")
    llm, _ = leer(raiz / "datos/predicciones_llm.csv")
    predicciones = {
        "TF-IDF": {f["reseña_id"]: f["tfidf"] for f in clasicos},
        "MLP": {f["reseña_id"]: f["mlp"] for f in clasicos},
        "Transformer": {f["reseña_id"]: f["transformer"] for f in clasicos},
        "LLM": {f["reseña_id"]: f["sentimiento_llm"] for f in llm if f["fuente"] == "set_oro"},
    }
    tabla, campos_tabla = leer(tabla_ruta)
    detalle, campos_detalle = leer(detalle_ruta)
    for modelo, pred in predicciones.items():
        if any(pred.get(i) not in VALIDAS for i in finales):
            raise ValueError("Faltan predicciones válidas para " + modelo)
        n = len(finales)
        aciertos = sum(pred[i] == etiqueta for i, etiqueta in finales.items())
        sin_neutras = sum(pred[i] != "neutra" for i in finales)
        aciertos_sin = sum(pred[i] != "neutra" and pred[i] == e for i, e in finales.items())
        filas_tabla = [f for f in tabla if f["modelo"] == modelo]
        filas_detalle = [f for f in detalle if f["modelo"] == modelo
                         and f["conjunto"] == "set_oro_30" and "etiqueta_final" in f["referencia"]]
        if len(filas_tabla) != 1 or len(filas_detalle) != 1:
            raise ValueError("Falta la fila de comparación de " + modelo)
        filas_tabla[0]["accuracy_set_oro_final"] = str(round(aciertos / n, 4))
        filas_detalle[0].update(
            n=str(n), accuracy=str(round(aciertos / n, 4)),
            accuracy_sin_neutra=str(round(aciertos_sin / sin_neutras, 4)) if sin_neutras else "",
            n_sin_neutra=str(sin_neutras), predicciones_neutra=str(n - sin_neutras),
            fuente="datos/set_oro.csv; predicciones por reseña",
            estado="medido", nota="Mayoría de A, B y C; empate asignado a neutra.",
        )
    guardar(oro_ruta, oro, campos_oro)
    guardar(tabla_ruta, tabla, campos_tabla)
    guardar(detalle_ruta, detalle, campos_detalle)
    return len(finales)


if __name__ == "__main__":
    try:
        print(f"Set de oro actualizado con {actualizar()} reseñas.")
    except ValueError as error:
        raise SystemExit(str(error))
