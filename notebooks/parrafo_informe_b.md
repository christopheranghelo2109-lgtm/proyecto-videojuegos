# Párrafo para el informe (Persona B) — datos y cifras reales

> Texto listo para copiar al informe. Solo contiene resultados medidos y limitaciones; la interpretación queda a cargo del equipo. Revisar las cifras si se vuelven a ejecutar los notebooks con los archivos pendientes de Persona A y Persona C.

## Tarea B7 — Métricas de Persona B

Para la línea base se trabajó con 12 000 reseñas de 40 juegos (8 482 positivas y 3 518 negativas) provenientes del *Steam Reviews Dataset 2021* (Kaggle) y filtradas con el pipeline reproducible `src/preparar_datos.py`; la muestra final sobremuestrea a propósito las reseñas negativas (hasta 100 por juego) y no representa la proporción original de Steam. Se usó una división 75/25 estratificada con `random_state=42` (9 000 de entrenamiento y 3 000 de prueba) y el vectorizador TF-IDF se ajustó únicamente con entrenamiento. En el test de 3 000 reseñas, TF-IDF + Regresión Logística obtuvo una accuracy de 0,8587 y el MLPClassifier obtuvo 0,8837. El transformer `nlptown/bert-base-multilingual-uncased-sentiment`, convertido de estrellas a las clases del proyecto (1–2 = negativa, 3 = neutra, 4–5 = positiva), se evaluó sobre una muestra reproducible de 100 reseñas del test y obtuvo una accuracy de 0,82. En la muestra estratificada de 8 reseñas por juego (320 reseñas, `random_state=42`), TF-IDF obtuvo 0,9125, MLP 0,9500 y el transformer 0,8156 (con 35 predicciones `neutra`, clase que no existe en las etiquetas de referencia y que cuenta como error). El LLM (Gemini), evaluado por Persona A sobre 295 de las 320 reseñas de esa misma muestra (faltan 25: 2 de j_019, 8 de j_020, 8 de j_021 y 7 de j_022), obtuvo una coincidencia de 89,2 % (263/295) frente a la etiqueta original, con 25 predicciones `neutra`; su accuracy sin contar las predicciones `neutra` fue 0,9741 (263/270), valor solo descriptivo. Por juego, la correlación de Pearson entre el porcentaje de positivas del LLM y el de las etiquetas originales fue 0,54, con una diferencia media absoluta de 14,2 puntos. En el set de oro (30 reseñas), frente al `sentimiento` original, TF-IDF y MLP obtuvieron accuracy 0,9333 cada uno y el transformer 0,70; la evaluación contra `etiqueta_final` y la tabla con el set de trampas quedan pendientes porque el etiquetado humano del set de oro, `datos/trampas.csv` (Persona C) y los CSV por reseña de Persona A (`reseñas_analizadas.csv`, `predicciones_llm.csv`) aún no están integrados en la copia local de la rama `b-datos`.

## Anexo B6 — Cifras de ROI (supuestos de ejemplo, no validados)

La tabla completa y la de sensibilidad están en `notebooks/03_roi_llm.ipynb`, `datos/roi_llm.csv` y `datos/roi_llm_sensibilidad.csv`. Los costos mensuales del LLM provienen de las salidas medidas por Persona A en Colab (`modelos/resumen_llm_notebook.json`, tipo de cambio 6,96 Bs/US$): 9,69 Bs/mes (1 500 reseñas de a una), 2,52 Bs/mes (1 500 por lotes de 25), 77,51 Bs/mes (12 000 de a una) y 20,19 Bs/mes (12 000 por lotes de 25). Los valores de segundos por reseña y costo por hora **son supuestos de ejemplo editables** (60 s/reseña y Bs 20/h), no costos reales:

| Reseñas/mes | Modo | Horas ahorradas | Ahorro bruto (Bs) | Costo LLM (Bs) | Diferencia neta (Bs) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 500 | De a una | 25,00 | 500,00 | 9,69 | 490,31 |
| 1 500 | Por lotes (25) | 25,00 | 500,00 | 2,52 | 497,48 |
| 12 000 | De a una | 200,00 | 4 000,00 | 77,51 | 3 922,49 |
| 12 000 | Por lotes (25) | 200,00 | 4 000,00 | 20,19 | 3 979,81 |

Fórmula usada: `ahorro_bruto_Bs = (segundos_por_reseña × reseñas_por_mes ÷ 3600) × costo_por_hora_Bs`; `diferencia_neta_bs = ahorro_bruto_bs − costo_llm_bs`. Es una estimación con supuestos de ejemplo, no un resultado contable; Andy debe reemplazar `SEGUNDOS_POR_RESENA` y `COSTO_HORA_BS` por los valores que el equipo decida justificar.

## Fuentes de cada cifra

- Datos y procedencia: `notebooks/00_procedencia_datos.md`, `notebooks/01_datos_eda.ipynb`, `datos/reseñas.csv`.
- Modelos clásicos y transformer: `notebooks/02_linea_base.ipynb`, `modelos/metricas_notebook.json`, `modelos/metricas_transformer.json`, `datos/tabla_comparativa.csv`.
- LLM y validación: salidas ejecutadas de `03_analista_llm.ipynb` (Persona A, Colab) extraídas a `modelos/resumen_llm_notebook.json`; verificación de correlación y diferencia media en `notebooks/04_validacion_llm.ipynb` y `modelos/validacion_llm_resumen.json`.
- ROI: `datos/roi_llm.csv` y `datos/roi_llm_sensibilidad.csv`.
