"""Genera el gráfico desde datos/tabla_comparativa.csv.

Ejecutar desde la raíz con python -m src.graficar_comparativa.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]


def graficar(raiz=RAIZ):
    with (raiz / "datos/tabla_comparativa.csv").open(encoding="utf-8-sig", newline="") as archivo:
        filas = {f["modelo"]: f for f in csv.DictReader(archivo)}
    modelos = ["TF-IDF", "MLP", "Transformer", "LLM"]
    conjuntos = [
        ("Muestra (320)", "accuracy_muestra_estratificada"),
        ("Test justo", "accuracy_test_justo"),
        ("Oro original (30)", "accuracy_set_oro_original"),
        ("Trampas (10)", "accuracy_trampas"),
    ]
    if all(filas[m].get("accuracy_set_oro_final") for m in modelos):
        conjuntos.append(("Oro final", "accuracy_set_oro_final"))
    fig, ax = plt.subplots(figsize=(12, 6))
    ancho = 0.8 / len(conjuntos)
    for j, (nombre, columna) in enumerate(conjuntos):
        valores = [float(filas[m][columna]) * 100 if filas[m].get(columna) else float("nan") for m in modelos]
        posiciones = [i - 0.4 + ancho * (j + 0.5) for i in range(len(modelos))]
        barras = ax.bar(posiciones, valores, ancho, label=nombre)
        ax.bar_label(barras, labels=[f"{v:.1f}%" if v == v else "" for v in valores], padding=3, fontsize=8)
    ax.set_xticks(range(len(modelos)), modelos)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 110)
    ax.set_title("Comparación de modelos por conjunto")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.23), ncol=len(conjuntos))
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(raiz / "notebooks/comparativa_modelos.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    graficar()
