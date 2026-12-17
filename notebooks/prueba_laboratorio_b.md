# Prueba del Laboratorio

Se ejecutó la función de Laboratorio de `main` localmente con los modelos clásicos disponibles, el transformer en caché y las respuestas LLM guardadas en `main`. Se usaron las tres primeras filas de `datos/trampas.csv`.

| Reseña | TF-IDF | MLP | Transformer | LLM en caché | Referencia |
| --- | --- | --- | --- | --- | --- |
| r_trampa_001 | negativa | negativa | negativa | positiva | positiva |
| r_trampa_002 | positiva | positiva | positiva | positiva | positiva |
| r_trampa_003 | negativa | negativa | negativa | negativa | negativa |

Los modelos clásicos acertaron 2 de 3 y el LLM en caché 3 de 3. Se comprobó la función de salida del Laboratorio en una copia local. La interfaz gráfica y las llamadas en vivo a Gemini quedan sin verificar por falta de Gradio y del SDK de Gemini en el entorno local.

El set de oro final sigue pendiente de las etiquetas de A y C. La tabla comparativa conserva vacía esa métrica hasta disponer de los votos.
