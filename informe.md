# Tienda IA de Videojuegos
## Informe final de Ciencia de Datos II · UPB

**Equipo** · A, ingeniería de IA · B, ciencia de datos · C, producto y QA  
**Caso** · Tienda ficticia boliviana de videojuegos para PC

## 1. Problema y empresa

La tienda recibe reseñas que atención al cliente y gerencia necesitan revisar. Una lectura manual de 1.500 reseñas mensuales, a un minuto por reseña, demandaría 25 horas. El prototipo organiza comentarios por sentimiento y tema, destaca posibles urgencias y orienta a compradores con recomendaciones del catálogo.

Las decisiones propuestas son priorizar consultas de soporte, identificar problemas frecuentes por juego y ofrecer opciones que respeten restricciones de plataforma, presupuesto y edad. Los datos del catálogo son una referencia académica y no una oferta comercial actualizada.

## 2. Datos y exploración

La muestra contiene 12.000 reseñas de 40 juegos de Steam, con 300 reseñas por juego y 11.666 usuarios anonimizados. La procedencia y limpieza se describen en `notebooks/00_procedencia_datos.md` y `src/preparar_datos.py`. Las etiquetas positivas y negativas proceden de la recomendación de Steam. No son anotaciones humanas independientes de sentimiento.

La muestra incluye 8.482 positivas y 3.518 negativas. Se aumentó deliberadamente la presencia de negativas por juego. Las proporciones observadas no representan la distribución original de Steam. El notebook `notebooks/01_datos_eda.ipynb` documenta el análisis exploratorio.

La división estratificada usó 9.000 reseñas de entrenamiento y 3.000 de prueba, con semilla 42. El vectorizador se ajustó sobre entrenamiento. La auditoría identificó 19 textos de prueba que también aparecen en entrenamiento, aun con IDs distintos. La separación por ID no elimina por completo la repetición textual.

## 3. Línea base y modelos clásicos

Predecir siempre positiva obtiene aproximadamente 70,7 % de aciertos en la muestra completa y no detecta negativas. Por ello se examinan también precisión y recall de la clase negativa.

| Modelo | Conjunto | Accuracy | Precisión negativa | Recall negativo |
|---|---|---:|---:|---:|
| TF-IDF + regresión logística | 3.000 de prueba | 85,87 % | 71,59 % | 85,91 % |
| MLP sobre TF-IDF | 3.000 de prueba | 88,37 % | 83,31 % | 75,45 % |
| Transformer multilingüe | 100 de prueba | 82,00 % | 82,76 % | 80,00 % |

TF-IDF recupera más negativas y genera más alertas falsas que MLP en esta división. El transformer de BERT convierte estrellas 1–2 en negativa, 3 en neutra y 4–5 en positiva. Las referencias de Steam son binarias, de modo que una predicción neutra cuenta como desacuerdo en accuracy. Las cifras de la tabla usan tamaños distintos y no permiten una comparación directa del transformer con los modelos clásicos.

Fuentes · `notebooks/02_linea_base.ipynb`, `modelos/metricas_clasicos.json`, `modelos/metricas_transformer.json`.

## 4. Analista LLM y recomendador

Gemini clasifica cada reseña en un JSON con sentimiento, aspectos, quejas, tipo de jugador, urgencia y resumen. El módulo de A valida la respuesta y permite procesar hasta 25 reseñas por llamada. La caché evita repetir análisis cuando hay resultados válidos y se contemplan modelos de respaldo. Los campos de urgencia deben revisarse antes de tomar decisiones de soporte.

El asesor filtra los datos disponibles y limita la selección a identificadores del catálogo. La versión integrada de QA añade validación de filtros y una selección local cuando Gemini no está disponible. Un precio o una clasificación desconocidos requieren cautela. El valor 0 en edad mínima indica falta de clasificación y no acredita idoneidad infantil. En el catálogo de la copia revisada, Doki Doki Literature Club figura con 18 años.

Las tres pruebas de seguridad registradas por A resistieron los ataques ensayados. Son evidencia limitada a esos ejemplos y no garantizan resistencia general a inyección de instrucciones.

Fuentes · `cuadernos/03_analista_llm.ipynb`, `src/analista.py`, `src/asesor_validado.py`, `datos/pruebas_seguridad.csv`.

## 5. Evaluación conjunta

Gemini coincidió con la etiqueta original en 286 de 320 reseñas, equivalentes a 89,38 %. Emitió 27 respuestas neutras. Entre las 293 respuestas no neutras, 286 coincidieron, o 97,61 %. Esta última cifra excluye casos difíciles y no sustituye la accuracy general.

La correlación entre proporciones de positivas por juego fue 0,5668 para 40 juegos. Con ocho reseñas por juego, las estimaciones individuales tienen alta incertidumbre.

| Modelo | Muestra 320 | Test justo 77 | Trampas 10 |
|---|---:|---:|---:|
| TF-IDF | 91,25 % | 88,31 % | 6/10 |
| MLP | 95,00 % | 90,91 % | 6/10 |
| Transformer | 81,56 % | 84,42 % | 4/10 |
| Gemini | 89,38 % | 88,31 % | 8/10 |

La muestra de 320 incluye 243 IDs del entrenamiento clásico. Para comparar en condiciones más próximas se usa la intersección de 77 IDs con el test. Uno de esos textos también aparece en entrenamiento. El nombre «test justo» identifica esa intersección y no garantiza ausencia absoluta de fuga. Las diez trampas son ejemplos diseñados por el equipo y no bastan para demostrar superioridad general.

En el experimento de temperatura, cinco reseñas ambiguas se repitieron tres veces. A temperatura 0 las etiquetas registradas fueron estables. A 1,5 una cambió de neutra a positiva. Una repetición utilizó otro modelo debido a saturación, por lo que el efecto no puede atribuirse solo a temperatura.

Fuentes · `datos/tabla_comparativa.csv`, `modelos/tabla_comparativa_detalle.csv`, `notebooks/04_validacion_llm.ipynb`, `datos/experimento_temperatura.csv`.

## 6. Costos y retorno

El procesamiento por lotes reduce las llamadas de 1.500 a 60 para 1.500 reseñas. En los escenarios de costo registrados, el ahorro de API por lote fue de aproximadamente 2,4 a 4 veces frente al procesamiento individual. Las cuotas y los precios del proveedor pueden cambiar.

El escenario financiero de B usa 60 segundos por reseña, Bs 20 por hora, una inversión inicial de Bs 720 y un costo mensual por lotes de Bs 2,52. El ahorro bruto es Bs 500 y el neto estimado Bs 497,48 al mes. Con esos supuestos la recuperación simple es de unos 43,4 días y el retorno anual neto sobre la inversión inicial ronda 729 %. Se trata de una simulación que excluye alojamiento, mantenimiento y revisión humana. El CSV de costos contiene otro escenario de precios, de Bs 1,44 por lotes, por lo que aquí se conserva la hipótesis específica del archivo de ROI para no mezclar escenarios.

Fuentes · `datos/roi_llm.csv`, `datos/roi_llm_sensibilidad.csv`, `datos/costos.csv`, `notebooks/03_roi_llm.ipynb`.

## 7. Producto y pruebas

La aplicación Gradio contiene Asesor, Laboratorio y Panel de gerencia. El panel agrega 320 reseñas analizadas. En la ejecución local revisada mostró 26,2 % negativas y 15 urgentes.

Se ejecutaron los cinco pedidos de `datos/casos_prueba.csv` en modo local. Los textos originales solicitaron aclaraciones por condiciones no verificables. Se hicieron consultas complementarias con plataforma y presupuesto explícitos. Para PC competitivo y PC económico se obtuvieron candidatos dentro de los filtros comprobados. Para Switch, Switch con edad 8 y PS5 no hubo coincidencias. El catálogo disponible contiene solo plataformas de PC. Las preferencias de competitividad, relajación y narrativa requieren evaluación semántica adicional. Los resultados completos están en `respaldo/qa_resultados.csv`.

La auditoría anterior registra 23 casos y 900 combinaciones de filtros. Los casos de desarrollo no son un test independiente. En la revisión de entrega se comprobaron funciones locales del panel, asesor y modelos clásicos. No se ejecutaron Gemini, el transformer ni la interfaz Gradio en vivo en este entorno. Antes de presentar se debe instalar el entorno completo, verificar cuota y abrir las tres pestañas. Sin una llamada real no se afirma que la caché de Gemini esté precargada.

## 8. Limitaciones y trabajo pendiente

- El conjunto de oro contiene 30 ejemplos, con etiquetas de B y sin consenso humano final. La tabla no se utiliza como evidencia de consenso.
- La fuente es binaria y su etiqueta refleja recomendación en Steam. El sarcasmo y las opiniones mixtas pueden provocar desacuerdos legítimos.
- El catálogo cubre PC y contiene edades desconocidas. No sirve para recomendar consolas ni acreditar edades sin clasificación.
- El intérprete de consultas es conservador y puede pedir aclaración ante expresiones válidas poco habituales.
- El test justo conserva un texto repetido y las muestras pequeñas no sustentan conclusiones generales sobre sesgos.
- La disponibilidad, cuota y versiones de modelos externos deben comprobarse en el equipo de presentación. Los modelos clásicos serializados requieren compatibilidad de scikit-learn.

## 9. Conclusiones

El prototipo permite organizar reseñas y filtrar recomendaciones con trazabilidad al catálogo. MLP obtuvo el mayor accuracy en el test común de 77 casos, mientras TF-IDF ofreció mayor recall de negativas en el test de 3.000 frente a MLP. Gemini aportó análisis estructurado y respondió mejor en estas diez trampas, con el alcance limitado de la muestra.

Se propone usar revisión humana para casos urgentes, neutros o dudosos y medir desempeño sobre reseñas nuevas antes de desplegar el sistema. El ahorro estimado es una hipótesis de negocio que requiere validar tiempos y costos reales.

## 10. Declaración de uso de IA

Gemini forma parte del producto para análisis y selección. Según la declaración del README original, A utilizó Claude para planificación, código y revisión, y verificó las salidas. Se utilizó ChatGPT para apoyar las pruebas de entrega, organizar el informe y preparar las diapositivas. Las declaraciones personales de B y C sobre su propio uso de herramientas deben confirmarse por cada integrante antes de entregar. El equipo es responsable de revisar las cifras, las fuentes y la presentación final.

## Anexo. Aportes del equipo

### Persona A · Síntesis basada en los resultados registrados

El analista utiliza Gemini para convertir reseñas en sentimiento, aspectos, quejas, tipo de jugador, urgencia y resumen. El procesamiento por lotes permite analizar hasta 25 reseñas por llamada. El asesor selecciona juegos del catálogo tras validar restricciones. En 320 reseñas, Gemini coincidió con la etiqueta original en 286 casos. Las 27 predicciones neutras se incluyen como desacuerdos en la accuracy general. Las pruebas registradas de temperatura y seguridad tienen un alcance limitado.

### Persona B · Párrafo de notebooks/parrafo_informe_b.md

— Métricas de Persona B

Para la línea base se trabajó con 12 000 reseñas de 40 juegos (8 482 positivas y 3 518 negativas) provenientes del *Steam Reviews Dataset 2021* (Kaggle) y filtradas con el pipeline reproducible `src/preparar_datos.py`; la muestra final sobremuestrea a propósito las reseñas negativas (hasta 100 por juego) y no representa la proporción original de Steam. Se usó una división 75/25 estratificada con `random_state=42` (9 000 de entrenamiento y 3 000 de prueba) y el vectorizador TF-IDF se ajustó únicamente con entrenamiento. En el test de 3 000 reseñas, TF-IDF + Regresión Logística obtuvo una accuracy de 0,8587 y el MLPClassifier obtuvo 0,8837. El transformer `nlptown/bert-base-multilingual-uncased-sentiment`, convertido de estrellas a las clases del proyecto (1–2 = negativa, 3 = neutra, 4–5 = positiva), se evaluó sobre una muestra reproducible de 100 reseñas del test y obtuvo una accuracy de 0,82. En la muestra estratificada de 8 reseñas por juego (320 reseñas, `random_state=42`), TF-IDF obtuvo 0,9125, MLP 0,9500 y el transformer 0,8156 (con 35 predicciones `neutra`, clase que no existe en las etiquetas de referencia y que cuenta como error). Gemini obtuvo 89,38 % (286/320) frente a la etiqueta original, con 27 predicciones neutras y 97,61 % de coincidencia entre las 293 no neutras. En el test justo de 77 reseñas, TF-IDF, MLP, transformer y LLM alcanzaron 88,31 %, 90,91 %, 84,42 % y 88,31 %, respectivamente. En las 10 trampas acertaron 6, 6, 4 y 8 casos. En el set de oro original, TF-IDF y MLP obtuvieron 0,9333, transformer 0,70 y LLM 0,90; la evaluación contra el consenso humano queda pendiente de A y C.
