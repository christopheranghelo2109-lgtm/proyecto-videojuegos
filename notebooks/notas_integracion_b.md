# Notas de integración — Persona B (`b-datos`)

Estado al 15-dic-2026 (víspera de la Unión 2). Este archivo es de Persona B; no reemplaza `README.md`, `requirements.txt` ni `datos/CONTRATO_DATOS.md` (archivos de Persona C).

## 1. Qué quedó hecho y ejecutado en `b-datos`

| Archivo | Estado | Contenido |
| --- | --- | --- |
| `notebooks/02_linea_base.ipynb` | Ejecutado sin errores | TF-IDF + Regresión Logística, MLP, transformer (muestra de 100 del test), persistencia, evaluación de los 4 modelos en test, muestra estratificada de 320, set de oro y trampas (estas dos últimas con celdas condicionales), tabla central y gráfico. |
| `datos/tabla_comparativa.csv` | Generado | Tabla central (una fila por modelo; `LLM (sin neutras, referencia)` es fila extra descriptiva). |
| `modelos/tabla_comparativa_detalle.csv` | Generado | Detalle largo: conjunto, referencia, modelo, n, accuracy, neutras, estado y nota. |
| `modelos/metricas_notebook.json`, `modelos/metricas_transformer.json` | Generados | Accuracy de TF-IDF 0,8587 y MLP 0,8837 en test de 3000; transformer 0,82 en muestra de 100 del test (matriz y reporte por clase). |
| `modelos/predicciones_test_100.csv`, `modelos/predicciones_muestra_clasicos.csv`, `modelos/predicciones_set_oro_clasicos.csv` | Generados | Predicciones por reseña de TF-IDF, MLP y transformer. |
| `notebooks/comparativa_modelos.png` | Generado | Barras de accuracy por modelo y conjunto (solo resultados medidos). |
| `datos/test_ids.csv` | Generado | 3 000 `reseña_id` del test oficial (mismo `train_test_split` 75/25, `stratify`, `random_state=42` que TF-IDF/MLP). |
| `notebooks/03_roi_llm.ipynb` | Ejecutado sin errores | ROI con costos de Persona A y supuestos de ejemplo editables; gráfico `notebooks/roi_llm.png`. |
| `datos/roi_llm.csv`, `datos/roi_llm_sensibilidad.csv` | Generados | Tabla ROI (4 filas) y sensibilidad (64 filas). |
| `notebooks/04_validacion_llm.ipynb` | Ejecutado sin errores | Validación de Persona A a partir de sus salidas agregadas; correlación y diferencia media recalculadas y coincidentes (0,54 y 14,2). Celdas condicionales para recalcular en vivo cuando existan los CSV por reseña. |
| `modelos/resumen_llm_notebook.json` | Generado | Extracción estructurada de las salidas ejecutadas de `03_analista_llm.ipynb` (perfil de 40 juegos, comparación de 38, validación, 8 desacuerdos visibles, costos). |
| `modelos/validacion_llm_resumen.json`, `modelos/perfil_juegos_llm.csv`, `modelos/comparacion_llm_por_juego.csv`, `modelos/desacuerdos_llm_ejemplos.csv`, `notebooks/validacion_llm_por_juego.png` | Generados | Evidencia de validación del LLM. |
| `notebooks/colab_completar_llm.ipynb` | Sin ejecutar (para Colab) | Celdas para pegar al final de `03_analista_llm.ipynb` en Colab: diagnostica y completa los 25 textos faltantes con ~1 llamada de lote, reconstruye `reseñas_analizadas.csv` (320 filas), `predicciones_llm.csv` (360 filas), `desacuerdos_llm.csv` (todos) y arma un ZIP. |
| `src/set_oro_util.py`, `src/pruebas_set_oro.py` | Probados (3 tests OK) | Apoyo al etiquetado manual de `etiqueta_B` y cálculo de mayoría de A, B y C; no toca `etiqueta_A` ni `etiqueta_C`; empate 1-1-1 queda vacío para que el equipo acuerde desempate. |
| `notebooks/05_set_oro_revision.ipynb` | Ejecutado sin errores | Muestra las 30 reseñas del set de oro y el estado de las columnas (sin predicciones ni `sentimiento` original, para no sesgar el etiquetado manual). |
| `notebooks/parrafo_informe_b.md` | Redactado | Párrafo B7 con cifras reales y anexo B6 de ROI. |

**No se inventó** ningún dato ni predicción: `datos/reseñas_analizadas.csv`, `datos/predicciones_llm.csv`, `datos/desacuerdos_llm.csv`, `datos/trampas.csv`, `datos/cache_llm.json` y las etiquetas del set de oro siguen sin existir/completarse en esta copia local.

## 2. Pendientes y qué archivo falta

### a) Archivos de Persona A (están en Google Drive, no se copiaron a la PC)
Copiar desde `/content/drive/MyDrive/proyecto-videojuegos/datos/` a `proyecto-videojuegos/datos/`:
- `reseñas_analizadas.csv`
- `predicciones_llm.csv`
- `desacuerdos_llm.csv`
- (opcional respaldo) `cache_llm.json` desde `/content/drive/MyDrive/proyecto-videojuegos/cache_llm.json`, y `costos.csv`, `experimento_temperatura.csv`, `pruebas_seguridad.csv` si existen.

**Importante:** `reseñas_analizadas.csv` tiene 295 de 320 filas y `predicciones_llm.csv` tiene 25 predicciones nulas en la muestra (j_019: 2, j_020: 8, j_021: 8, j_022: 7). Para completarlas sin gastar cuota de más:
1. En Colab, abrir `03_analista_llm.ipynb` con el kernel de la ejecución (o re-ejecutar solo configuración/caché y la celda 15 de carga de datos reales, **sin** las celdas 16–20).
2. Pegar al final las 8 celdas de `notebooks/colab_completar_llm.ipynb` y ejecutarlas en orden. La celda de análisis no llama a la API si no hay pendientes; con 25 pendientes usa ~1 lote de 25 (más reintentos si la cuota falla). Requiere `GEMINI_API_KEY` en Secretos de Colab.
3. Descargar `resultados_llm.zip` (lo genera la última celda) y copiar los CSV a `datos/`.
4. Re-ejecutar `notebooks/04_validacion_llm.ipynb` y `notebooks/02_linea_base.ipynb` para recalcular en vivo la accuracy del LLM, el set de oro y las trampas.

Nota sobre la muestra: la muestra que analizó A son 8 reseñas por juego (`random_state=42`) sacadas de las 12 000 reseñas porque faltaba `datos/test_ids.csv`. El notebook `colab_completar_llm.ipynb` completa **esa misma muestra** (no filtra por `test_ids.csv`; si se filtrara saldrían otras 320 reseñas y ~15 llamadas nuevas). Si el equipo quiere además la muestra desde el test oficial de 3000, ya existe `datos/test_ids.csv` (cópialo a `datos/` en Drive), pero es un experimento nuevo que consume ~15 lotes adicionales y debe decidirse aparte.

### b) Archivos de Persona C
- `datos/trampas.csv` (10 filas, columnas `reseña_id, texto, sentimiento_real, por_que_es_trampa`): cuando esté en `datos/`, `02_linea_base.ipynb` calcula TF-IDF, MLP y transformer sobre trampas; el LLM se calcula si además existe `predicciones_llm.csv` con `fuente=trampas`.
- `datos/casos_prueba.csv`: no lo usa Persona B.

### c) Set de oro (etiquetado humano)
- `etiqueta_A`, `etiqueta_B`, `etiqueta_C` y `etiqueta_final` están vacías en `datos/set_oro.csv` (no se deben inventar).
- Andy debe etiquetar a mano solo `etiqueta_B` (ver `notebooks/05_set_oro_revision.ipynb` y `src/set_oro_util.py`).
- Cuando A, B y C terminen, ejecutar `python -m src.set_oro_util mayoria` y, si no hay empates sin resolver, `python -m src.set_oro_util mayoria --escribir`. El desempate 1-1-1 no está definido por el equipo: no se inventa.
- Luego re-ejecutar `02_linea_base.ipynb` para la accuracy contra `etiqueta_final`.

### d) Supuestos de ROI
- `notebooks/03_roi_llm.ipynb` usa `SEGUNDOS_POR_RESENA = 60` y `COSTO_HORA_BS = 20.0` como **supuestos de ejemplo** marcados para reemplazar. No son costos reales. Cambiarlos por los valores que el equipo valide y re-ejecutar.

## 3. Cambios en el worktree de Persona A (`proyecto-videojuegos-a-llm`, rama local `b-llm-review`)

Hechos localmente, **sin push** (no hay credenciales de GitHub en esta PC):
- `9680542` — se reemplazó `cuadernos/03_analista_llm.ipynb` por la copia ejecutada en Colab (20 celdas) y se corrigió la celda `CONTRATO` (incluye `estrellas`, `por_que_es_trampa` y `etiqueta_*`; `test_ids.csv` queda opcional).
- `23111de` — se portaron a `src/perfiles.py` y `src/recomendador.py` los arreglos que ya estaban en el notebook de A: géneros separados por `;` en `perfil_usuario`; plataforma PC = `Windows/Mac/Linux`; presupuesto en US$ y conversión desde Bs con `TIPO_CAMBIO = 6.96`; `edad_minima = 0` tratado como "sin clasificación" en las reglas y fichas; `edad_del_jugador` en el mensaje al modelo.
- `src/analista.py` tiene un cambio previo sin confirmar (quita `gemini-2.5-flash` de `MODELOS`): **no se tocó ni se incluyó en los commits**; revisar antes de integrar.
- Los CSV de `datos/` y `cache_llm.json` no se versionaron; los `datos/*.csv` del worktree (incluido `test_ids.csv` copiado para probar) son copias locales sin trackear.
- Pruebas offline ejecutadas con stubs de `google-genai` (no instalado en el venv local): filtros y candidatos de `recomendador.py` y separación de géneros en `perfiles.py` pasaron. No se llamó a ninguna API.

Para subir estos cambios a la rama de A hace falta `git push` con credenciales y abrir/actualizar el Pull Request; no se hizo por falta de acceso.

## 4. Pruebas ejecutadas

- `notebooks/01_datos_eda.ipynb`: ya estaba ejecutado (sin cambios).
- `notebooks/02_linea_base.ipynb`: ejecutado completo con el kernel local (`HF_HUB_OFFLINE=1`, modelo transformer en caché), 0 errores; regenera artefactos `modelos/tfidf_vectorizador.joblib`, `logistic_regression.joblib`, `mlp_classifier.joblib` y métricas.
- `notebooks/03_roi_llm.ipynb`, `04_validacion_llm.ipynb`, `05_set_oro_revision.ipynb`: ejecutados completos, 0 errores.
- `python -m unittest src.pruebas_set_oro -v`: 3 pruebas OK (mayoría, empate, incompletas, solo `etiqueta_B`).
- `python -m unittest src.pruebas_clasicos -v`: 3 pruebas OK (texto vacío, artefactos faltantes, texto normal con contrato y etiquetas permitidas).
- `notebooks/colab_completar_llm.ipynb`: validado con `nbformat.validate` y `ast.parse`; sin ejecutar (requiere Colab y `GEMINI_API_KEY`).

## 5. Dependencias observadas para que Persona C las integre en `requirements.txt`

Instaladas y usadas en el venv local (versiones observadas):
- Persona B / notebooks: `pandas==3.1.2`, `numpy==2.5.5`, `scikit-learn==1.10.0`, `joblib==1.6.0`, `matplotlib==3.11.2`, `transformers==5.27.1`, `torch==2.15.0`, `sentencepiece==0.2.3`, `tqdm==4.70.1`.
- Solo para ejecutar notebooks: `nbformat==5.11.1`, `nbconvert==7.18.0`, `ipykernel==7.4.0`.
- `src/preparar_datos.py`: `duckdb==2.0.1`, `requests` y `lingua-language-detector` (declaradas en el docstring del script).
- Persona A: `google-genai` (no instalado en el venv local; A lo instala en Colab con `pip install -U google-genai`).
- No se editó `requirements.txt` (pertenece a Persona C).

## 6. Limitaciones que deben quedar en la tabla central

- La clase `neutra` no existe en las etiquetas de referencia; las predicciones `neutra` cuentan como error en la accuracy oficial. La accuracy sin neutras y la fila `LLM (sin neutras, referencia)` son solo descriptivas.
- El LLM tiene 295/320 reseñas analizadas en la muestra estratificada; TF-IDF, MLP y transformer se evaluaron sobre 320. La comparación directa con el LLM se vuelve exacta al completar las 25 pendientes.
- Transformer se evaluó sobre 100 reseñas del test (`accuracy = 0,82`), no sobre las 3000; TF-IDF y MLP se reportan tanto en las 3000 como en esas mismas 100 (`0,87` y `0,88`).
- Set de oro: 30 filas; por ahora solo hay accuracy contra `sentimiento` original; contra `etiqueta_final` está pendiente. Trampas: pendiente `datos/trampas.csv` y las predicciones del LLM.
- La muestra estratificada de 8 por juego se extrajo de las 12 000 reseñas (no del test), tal como ocurrió en la ejecución real de A; se documenta para no comparar como si fuera el test.

## 7. Borrador de Pull Request `b-datos` → `main`

**Título:** `b-datos: línea base, tabla comparativa de 4 modelos, ROI y validación LLM`

**Resumen:** ejecuta y guarda `02_linea_base.ipynb` (TF-IDF 0,8587 y MLP 0,8837 en test de 3000; transformer 0,82 en muestra de 100 del test; 0,9125 / 0,9500 / 0,8156 en muestra estratificada de 320); agrega tabla comparativa central y detalle, validación de las salidas LLM de Persona A (89,2 % en 295/320, correlación 0,54, diferencia media 14,2 puntos), ROI con costos de A y supuestos de ejemplo, y utilidades de apoyo al set de oro. Incluye celdas condicionales para recalcular LLM, set de oro y trampas cuando se copien los archivos pendientes.

**Pruebas:** notebooks 02, 03, 04 y 05 ejecutados sin errores; `unittest` de `src.pruebas_clasicos` (3 OK) y `src.pruebas_set_oro` (3 OK).

**Limitaciones:** muestra LLM con 295/320 (faltan 25); set de oro sin etiquetas humanas; `datos/trampas.csv`, `datos/predicciones_llm.csv`, `datos/reseñas_analizadas.csv` y `datos/cache_llm.json` pendientes de copiar desde Drive / rama `c-app`; supuestos de ROI son ejemplos editables; sin credenciales de GitHub no se hizo push ni se abrió el PR.
