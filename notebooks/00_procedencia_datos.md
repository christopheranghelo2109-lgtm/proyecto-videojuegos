# Procedencia y calidad de los datos

Documento generado por `src/preparar_datos.py`. No editar a mano sin volver a ejecutar el pipeline.

## Fuente

- Dataset original: **Steam Reviews Dataset 2021** de `najzeko` en Kaggle.
  - URL: https://www.kaggle.com/datasets/najzeko/steam-reviews-2021
  - Licencia declarada en la ficha de Kaggle: **GPL 2** (consultada el 2026-12-15).
  - Descripción: ~21 millones de reseñas de usuarios de ~300 juegos de Steam, obtenidas con la API pública de reseñas de Steam.
  - Archivo CSV declarado en Kaggle: 8.17 GB; el CSV extraído localmente mide 8,171,787,229 bytes.
- Espejo utilizado para la descarga: `GianLucaSpagnolo/Steam_Reviews_Dataset_2021` en Hugging Face.
  - URL: https://huggingface.co/datasets/GianLucaSpagnolo/Steam_Reviews_Dataset_2021
  - El espejo expone el mismo esquema de columnas y un CSV de 8.17 GB, coherente con el tamaño declarado en la ficha de Kaggle; también contiene reseñas en español.
  - La API del espejo no declara una licencia propia; la licencia que se conserva es la de la ficha original de Kaggle.
  - **No se comprobó que el espejo sea idéntico byte a byte al archivo original de Kaggle**: no hay un checksum oficial publicado en Kaggle para comparar. Se verificaron esquema, tamaño, número de filas declarado y presencia de español; la identidad exacta queda como limitación.
- Fecha de descarga (mtime del ZIP): **2026-12-15 03:47 UTC**.
- Fecha de preparación del pipeline: **2026-12-15 04:05 UTC**.
- Archivo crudo: `datos/crudo/steam_reviews_2021.zip` (local, ignorado por Git).
- Tamaño del ZIP: **3,193,406,910 bytes**.
- SHA-256 del ZIP: `9733048d4fe53861a2a819b96b072a15bfc326cfd96d8e1e5c680908c68adc96`.

## Filtro de idioma

- Filtro primario reproducible: campo `language` del dataset, conservando `spanish` y `latam`.
- `latam` es la variante latinoamericana de español configurada por el usuario en Steam.
- Filas originales contadas localmente con DuckDB: **21,747,363**.
- Filas declaradas por el visor de Hugging Face: **21,747,371** (diferencia de 8 filas, ~0.00004%; posiblemente filas mal formadas omitidas al parsear).
- Reseñas en español/latam leídas: **882,659**.
- Validación con `lingua` sobre 300 reseñas: **93.33%** detectadas como español. Es una muestra de control; el filtro primario sigue siendo el campo `language`.

## Desbalance de clases

El conjunto original está muy desbalanceado: aproximadamente **92,5%–93% de reseñas positivas y 7%–7,5% negativas**. La referencia del equipo es 92,5% / 7,5%; la medición exacta de este pipeline es 92,96% / 7,04%.

| Conjunto | Positivas | Negativas | % positivas | % negativas |
| --- | ---: | ---: | ---: | ---: |
| Español/latam sin limpiar | 820,551 | 62,108 | 92.96% | 7.04% |
| Población limpia | 572,049 | 55,137 | 91.21% | 8.79% |
| Muestra final (estratificada) | 8,482 | 3,518 | 70.68% | 29.32% |

La muestra final sobremuestrea a propósito las negativas (hasta 100 por juego) para que los modelos tengan suficientes ejemplos de la clase minoritaria. Por eso su porcentaje de negativas es mayor que el de la población; no debe interpretarse como la proporción real de Steam.

## Limpieza

- Textos vacíos: **314**.
- Textos con menos de 20 caracteres: **246,612**.
- Textos sin al menos 3 letras: **1,084**.
- Duplicados por `review_id`: **7,457**.
- Duplicados por usuario + juego + texto: **6**.
- Reseñas limpias: **627,186**.

## Selección y salida

- Juegos seleccionados: **40** (entre 30 y 40 según el contrato).
- Usuarios únicos: **11,666**.
- Reseñas finales: **12,000** (muestreo estratificado por sentimiento: hasta 100 negativas y 200 positivas por juego; `random_state=42`).
  - Si un juego tiene menos negativas que el cupo, se completa con positivas hasta llegar a 300. Esto sobremuestrea la clase minoritaria para que los modelos tengan suficientes ejemplos; no altera los textos ni las etiquetas.
- Set de oro: **30** reseñas, etiquetas vacías para que A, B y C las completen.
  - Criterio: 15 reseñas positivas y 15 negativas elegidas al azar con `random_state=42`; si una clase tuviera menos de 15, se completa con la otra.
  - Propiedad de las etiquetas: `etiqueta_B` la completa únicamente Persona B en la tarea B2; `etiqueta_A` y `etiqueta_C` pertenecen a A y C; `etiqueta_final` se calcula por mayoría cuando las tres estén completas.
- Tamaño total de los cuatro CSV: **4,271,240 bytes** (< 20 MB).

## Campos derivados, sintéticos o no disponibles

- `usuario_id`: se anonimiza el `author.steamid` crudo a `u_0001`, `u_0002`, ...; los IDs crudos no se guardan en los CSV.
- `juego_id`: se asigna `j_001`, `j_002`, ... de forma estable a partir del `app_id`.
- `reseña_id`: se asigna `r_0001`, `r_0002`, ... después del muestreo reproducible.
- `plataforma_principal` en `usuarios.csv`: se usa `PC` para todos, porque la fuente es Steam; no se infiere la plataforma real de cada usuario.
- `estrellas`: queda vacío porque Steam no publica estrellas; solo existe la recomendación positiva/negativa.
- `sentimiento`: se deriva de `recommended` (`true` -> `positiva`, `false` -> `negativa`). La fuente no tiene clase `neutra`.
- `genero`, `plataforma`, `precio`, `edad_minima`, `multijugador` y `descripcion`: se obtienen de la API pública de la tienda de Steam (`appdetails`, `l=spanish`, `cc=us`) en la fecha de preparación. Los precios son USD actuales, no precios de 2021.
- Algunas descripciones devueltas por la tienda están en inglés porque el juego no tiene descripción oficial en español; no se tradujeron ni se inventaron.
- `precio` no es un dato histórico: la tienda devuelve el precio vigente al momento de la consulta.

## Limitaciones

- El dataset es una fotografía de reseñas hasta 2021; no representa la opinión actual de los jugadores.
- No se verificó que el espejo de Hugging Face sea idéntico byte a byte al dataset original de Kaggle. Coinciden el esquema y el tamaño redondeado del CSV (8.17 GB), y hay reseñas en español, pero Kaggle no publica un checksum oficial para comparar.
- La metadata de los juegos (precio, edad, categorías, descripción) se consultó en 2026 y puede no coincidir con la época de las reseñas.
- El `titulo` se toma del nombre del juego en el dataset de 2021 para que coincida con las reseñas; la descripción y el precio actuales pueden referirse a una edición remasterizada o a otro lanzamiento del mismo `app_id`.
- No hay etiqueta `neutra` en la fuente; el transformer puede predecirla y se evaluará como una clase no presente en el test.
- El campo `language` es la configuración del usuario, no una detección perfecta del idioma; se reporta la validación con `lingua`.
- La muestra final está limitada a 300 reseñas por juego para mantener el repositorio por debajo de 20 MB y un entrenamiento ágil; no es una muestra exhaustiva.
- El muestreo final es estratificado por sentimiento y sobremuestrea las reseñas negativas (hasta 100 por juego). Por eso el porcentaje de negativas de la muestra final es mayor que el de la población limpia; no debe interpretarse como la proporción real de Steam.

## Reproducibilidad

```bash
python src/preparar_datos.py
```

Los archivos crudos (`datos/crudo/`) están excluidos por `.gitignore` y no deben subirse.
