"""Crea el notebook de EDA de Persona B con nbformat."""

from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "notebooks" / "01_datos_eda.ipynb"

nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {
    "display_name": "Python (proyecto-videojuegos)",
    "language": "python",
    "name": "proyecto-videojuegos",
}
nb.metadata["language_info"] = {"name": "python", "version": "3.12"}

celdas = []

celdas.append(
    nbf.v4.new_markdown_cell(
        """# Análisis exploratorio de datos (EDA)

**Proyecto:** tienda online ficticia de videojuegos (Ciencia de Datos II, UPB).
**Rol:** Persona B — Data Scientist.

Este notebook describe el conjunto de trabajo generado por `src/preparar_datos.py`:
`datos/juegos.csv`, `datos/usuarios.csv` y `datos/reseñas.csv`.

La fuente, la licencia, la fecha de descarga y las limitaciones están documentadas en
`notebooks/00_procedencia_datos.md`. Los archivos crudos no se versionan en Git.

El conjunto de trabajo usa un muestreo estratificado por sentimiento (hasta 100
reseñas negativas y 200 positivas por juego). Eso permite tener suficientes ejemplos
de la clase minoritaria; por eso la proporción de negativas del notebook es mayor
que la de la población original de Steam.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

# Rutas relativas: funcionan si el notebook se ejecuta desde notebooks/ o desde la raíz.
RAIZ = Path.cwd()
if RAIZ.name == "notebooks":
    RAIZ = RAIZ.parent
DATOS = RAIZ / "datos"

JUEGOS = pd.read_csv(DATOS / "juegos.csv", encoding="utf-8")
USUARIOS = pd.read_csv(DATOS / "usuarios.csv", encoding="utf-8")
RESENAS = pd.read_csv(DATOS / "reseñas.csv", encoding="utf-8")

RESENAS["n_caracteres"] = RESENAS["texto"].str.len()
RESENAS["n_palabras"] = RESENAS["texto"].str.split().str.len()

print("Juegos:", len(JUEGOS))
print("Usuarios:", len(USUARIOS))
print("Reseñas:", len(RESENAS))
RESENAS.head()
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """## 1. Calidad y composición del conjunto

Se revisan valores nulos, duplicados de identificadores, cantidad de juegos y usuarios,
y la distribución de la variable objetivo. La fuente solo distingue recomendación
positiva o negativa; por eso no aparece la clase `neutra`.

La columna `estrellas` aparece vacía en el 100% de las filas porque Steam no publica
estrellas: es una decisión del contrato, no un error de carga.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """nulos = RESENAS.isna().sum().rename("nulos")
duplicados_resena = int(RESENAS["reseña_id"].duplicated().sum())
duplicados_usuario_juego = int(
    RESENAS.duplicated(["usuario_id", "juego_id", "texto"]).sum()
)

conteo_sentimiento = (
    RESENAS["sentimiento"]
    .value_counts()
    .reindex(["positiva", "negativa", "neutra"])
    .fillna(0)
    .astype(int)
)
tabla_sentimiento = pd.DataFrame(
    {
        "reseñas": conteo_sentimiento,
        "porcentaje": (conteo_sentimiento / len(RESENAS) * 100).round(2),
    }
)

print("Valores nulos por columna:")
display(nulos.to_frame().T)
print(f"Duplicados de reseña_id: {duplicados_resena}")
print(f"Duplicados de usuario + juego + texto: {duplicados_usuario_juego}")
print("\\nDistribución de sentimiento:")
display(tabla_sentimiento)

print("\\nEstadísticas de longitud (caracteres):")
display(RESENAS["n_caracteres"].describe().to_frame().T)
print("\\nEstadísticas de longitud (palabras):")
display(RESENAS["n_palabras"].describe().to_frame().T)
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """## 2. Distribución del sentimiento

El gráfico muestra el conteo y el porcentaje de cada clase. Es la variable que se usará
como objetivo en los modelos clásicos y en la evaluación del transformer.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """total = len(RESENAS)
conteo = (
    RESENAS["sentimiento"]
    .value_counts()
    .reindex(["positiva", "negativa", "neutra"])
    .fillna(0)
    .astype(int)
)
colores = {"positiva": "#2E8B57", "negativa": "#C0392B", "neutra": "#7F8C8D"}

fig, ax = plt.subplots(figsize=(7, 4.2))
barras = ax.bar(
    conteo.index,
    conteo.values,
    color=[colores.get(etiqueta, "#95A5A6") for etiqueta in conteo.index],
)
for barra, n in zip(barras, conteo.values):
    if n:
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            barra.get_height(),
            f"{n:,}\\n({n / total:.1%})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
ax.set_title("Distribución de sentimiento en las reseñas")
ax.set_xlabel("Sentimiento")
ax.set_ylabel("Cantidad de reseñas")
ax.set_ylim(0, max(conteo.values) * 1.18 if max(conteo.values) else 1)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """La clase positiva sigue siendo mayoritaria, pero el muestreo estratificado
garantiza una cantidad mínima de negativas por juego. La clase `neutra` no existe en
la fuente: Steam solo permite recomendar o no recomendar un juego. Esta diferencia de
tamaños se tendrá en cuenta al entrenar y evaluar los modelos.
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """## 3. Juegos con mayor cantidad de reseñas

Se cuentan las reseñas por `juego_id` y se muestran los 15 juegos con más registros.
Esto ayuda a detectar concentración del catálogo y juegos con poca representación.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """conteo_juegos = (
    RESENAS.groupby("juego_id", as_index=False)
    .size()
    .rename(columns={"size": "n_resenas"})
    .merge(JUEGOS[["juego_id", "titulo"]], on="juego_id", how="left")
    .sort_values("n_resenas", ascending=False)
)
top_juegos = conteo_juegos.head(15).sort_values("n_resenas")

fig, ax = plt.subplots(figsize=(9, 5.5))
ax.barh(top_juegos["titulo"], top_juegos["n_resenas"], color="#4C72B0")
for i, (_, fila) in enumerate(top_juegos.iterrows()):
    ax.text(fila["n_resenas"] + 2, i, f"{int(fila['n_resenas'])}", va="center", fontsize=8)
ax.set_title("15 juegos con más reseñas en el conjunto de trabajo")
ax.set_xlabel("Cantidad de reseñas")
ax.set_ylabel("Juego")
ax.set_xlim(0, top_juegos["n_resenas"].max() * 1.12)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()

print(f"Juegos representados: {conteo_juegos.shape[0]}")
print(f"Reseñas por juego: mínimo={conteo_juegos['n_resenas'].min()}, "
      f"máximo={conteo_juegos['n_resenas'].max()}, "
      f"mediana={conteo_juegos['n_resenas'].median():.0f}")
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """## 4. Distribución del largo de los textos

Se usa la cantidad de caracteres después de la limpieza. El histograma se limita a
1.000 caracteres para que la mayoría de los textos sean legibles; los valores por
encima de ese límite se resumen aparte.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """limite = 1000
mediana = RESENAS["n_caracteres"].median()
promedio = RESENAS["n_caracteres"].mean()
pct_largos = (RESENAS["n_caracteres"] > limite).mean() * 100

fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist(
    RESENAS["n_caracteres"].clip(upper=limite),
    bins=50,
    color="#5B8FF9",
    edgecolor="white",
)
ax.axvline(mediana, color="#E67E22", linestyle="--", label=f"Mediana: {mediana:.0f}")
ax.axvline(promedio, color="#C0392B", linestyle=":", label=f"Promedio: {promedio:.0f}")
ax.set_title("Distribución de la longitud de las reseñas")
ax.set_xlabel("Caracteres (recortado en 1.000)")
ax.set_ylabel("Cantidad de reseñas")
ax.legend()
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()

print(f"Reseñas con más de {limite} caracteres: {pct_largos:.1f}%")
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """La distribución es asimétrica hacia la derecha: hay muchas reseñas cortas y
una cola de textos largos. La mediana es menor que el promedio, así que conviene
reportar ambas medidas y no solo el promedio.
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """## 5. Sentimiento por género

`genero` es una lista separada por `;`, por lo que una reseña puede aportar a más de
un género. El gráfico muestra la composición porcentual del sentimiento para los
10 géneros con más reseñas (o todos los que existan). Es una lectura descriptiva, no una prueba causal.
"""
    )
)

celdas.append(
    nbf.v4.new_code_cell(
        """generos = RESENAS[["juego_id", "sentimiento"]].merge(
    JUEGOS[["juego_id", "genero"]], on="juego_id", how="left"
)
generos["genero"] = generos["genero"].fillna("").str.split(";")
generos = generos.explode("genero")
generos["genero"] = generos["genero"].str.strip()
generos = generos[generos["genero"] != ""]

top_generos = generos["genero"].value_counts().head(10).index
tabla_generos = pd.crosstab(generos["genero"], generos["sentimiento"], normalize="index")
tabla_generos = tabla_generos.reindex(top_generos)
for columna in ("positiva", "negativa", "neutra"):
    if columna not in tabla_generos.columns:
        tabla_generos[columna] = 0.0

fig, ax = plt.subplots(figsize=(9, 5.5))
tabla_generos[["positiva", "negativa"]].plot(
    kind="barh",
    stacked=True,
    color=["#2E8B57", "#C0392B"],
    ax=ax,
    width=0.75,
)
ax.set_title("Composición del sentimiento por género (top 10)")
ax.set_xlabel("Proporción de reseñas")
ax.set_ylabel("Género")
ax.set_xlim(0, 1)
ax.xaxis.set_major_formatter(PercentFormatter(1.0))
ax.legend(title="Sentimiento", loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()

print("Cantidad de reseñas por género (multietiqueta):")
display(generos["genero"].value_counts().head(10).to_frame("n_resenas"))
"""
    )
)

celdas.append(
    nbf.v4.new_markdown_cell(
        """### Notas para la entrega

- Los gráficos usan los archivos versionados en `datos/`, no el dataset crudo.
- Las cifras de este notebook son las del conjunto de trabajo, no las de las 21,7
  millones de reseñas originales.
- Cualquier interpretación de negocio debe validarse con el equipo antes de incluirla
  en el informe o en las diapositivas.
"""
    )
)

nb.cells = celdas
RUTA.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, RUTA)
print(f"Notebook escrito: {RUTA}")
