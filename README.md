# Tienda IA de Videojuegos · Analista de reseñas y asesor de compras

Proyecto final de **Ciencia de Datos II (UPB, Bolivia)** · Equipo: Persona A (AI Engineer), Persona B (Data Scientist), Persona C (Producto y QA).

Empresa ficticia boliviana: una tienda online de videojuegos para PC que vende 40 títulos de Steam y recibe miles de reseñas de clientes que nadie tiene tiempo de leer.

---

## 1. Problema y pregunta de negocio

**Situación actual:** para saber qué opinan los clientes, alguien del equipo tendría que leer reseña por reseña (≈ 1 minuto cada una). Con 1.500 reseñas al mes son 25 horas de trabajo, así que en la práctica las quejas urgentes (juegos que no abren, cobros sin recibir el juego) se pierden entre las demás.

**Preguntas de negocio (concretas y medibles):**

1. **¿Qué reseñas son quejas y cuáles son urgentes?** → La usa la **jefa de atención al cliente** para decidir **qué casos atender primero** cada semana.
2. **¿De qué se quejan más los clientes?** → La usa el **gerente comercial** para decidir **qué problema atacar** (rendimiento, precio, contenido) y qué juegos destacar o revisar.
3. **¿Qué juego le conviene a este cliente?** → La usa el **cliente** en la web: un asesor que recomienda hasta 3 juegos del catálogo según lo que pide (plataforma, presupuesto, edad, modo de juego).

**Qué decisión cambia con la predicción:** en lugar de leer 12.000 reseñas, la gerencia ve en un clic el % de quejas, la queja más frecuente y la lista de casos urgentes, y el cliente recibe una recomendación respaldada por reseñas reales.

---

## 2. Datos

| | |
|---|---|
| **Origen** | *Steam Reviews Dataset 2021* (Kaggle, `najzeko`, licencia GPL 2), descargado desde su espejo en Hugging Face. Metadatos de los juegos (género, precio, edad mínima, multijugador, descripción) desde la API pública de la tienda de Steam. Detalle completo en `notebooks/00_procedencia_datos.md`. |
| **Tamaño original** | 21,7 millones de reseñas → 882.659 en español/latam → 627.186 después de limpiar |
| **Muestra del proyecto** | **12.000 reseñas** de **40 juegos** (300 por juego), **11.666 usuarios** (`datos/reseñas.csv`, `juegos.csv`, `usuarios.csv`) |
| **Etiqueta** | `sentimiento` derivado de la recomendación del autor en Steam (`recommended`): positiva / negativa. **No existe la clase neutra** en la fuente |
| **Datos simulados** | Ninguno. Las 10 reseñas trampa (`datos/trampas.csv`) las escribió el equipo a propósito y se declaran como tales |

**Limpieza (lo más difícil):** se eliminaron 314 textos vacíos, 246.612 textos de menos de 20 caracteres, 1.084 textos sin letras, 7.457 duplicados por id y 6 duplicados por usuario + juego + texto. El campo de idioma de Steam no es perfecto: en un control con 300 reseñas, el 93,3% estaba realmente en español.

**Desbalance:** en Steam el 93% de las reseñas son positivas. La muestra sobremuestrea las negativas a propósito (hasta 100 por juego) para que los modelos aprendan a reconocerlas: queda **70,7% positivas / 29,3% negativas**. Esta proporción **no** representa la realidad de Steam.

**Revisión de fuga de datos:**
- La etiqueta sale de `recommended` y el modelo solo usa el **texto** de la reseña, que se escribe antes de que exista la etiqueta. No usamos columnas que se conozcan después (votos de utilidad, respuestas del desarrollador, etc.).
- El vectorizador TF-IDF se ajustó **solo con train** (`random_state=42`, 75/25 estratificado).
- Detectamos una fuga propia: la muestra de 320 reseñas que analizó el LLM incluye reseñas del train de TF-IDF y MLP, lo que **infla** sus resultados (91% y 95%). Por eso la comparación válida es el **test justo**: solo las 77 reseñas de esa muestra que ningún modelo vio al entrenar.

**Calidad de datos que corregimos:** `edad_minima = 0` en Steam significa "sin clasificación", **no** "apto para todos". *Doki Doki Literature Club* (terror psicológico) tenía edad 0 y podía recomendarse a un niño: lo corregimos a 18 y agregamos la regla en el recomendador. Datos personales: el `steamid` de cada autor se reemplazó por un id anónimo (`u_0001`, …).

---

## 3. Modelo y evaluación

**Métrica elegida:** como las clases están desbalanceadas (71% / 29%), la *accuracy* engaña: un modelo que siempre diga "positiva" ya acierta el 71%. Para el negocio, el error más caro es **perder una queja** (un cliente que no puede jugar y no recibe respuesta pide reembolso y no vuelve), así que la métrica principal es el **recall de negativas** ("de cada 10 quejas reales, ¿cuántas detecta?"), acompañado de la **precisión de negativas** ("de cada 10 alertas, ¿cuántas son quejas de verdad?").

**Línea base:** predecir siempre la clase más común (positiva).

### Resultados en datos que el modelo no vio

| Modelo | Evaluado en | Accuracy | Recall negativas | Precisión negativas |
|---|---|---|---|---|
| Línea base (siempre "positiva") | test, 3.000 reseñas | 70,7% | **0%** | — |
| TF-IDF + regresión logística | test, 3.000 reseñas | 85,9% | **85,9%** | 71,6% |
| Red MLP (sobre TF-IDF) | test, 3.000 reseñas | 88,4% | 75,5% | 83,3% |
| Transformer preentrenado (BERT multilingüe) | muestra del test, 100 | 82,0% | 80,0% | 82,8% |
| **LLM (Gemini, sin entrenamiento)** | muestra estratificada, 320 | 89,4% | **82,0%** | **97,6%** |

El LLM no se entrena con nuestros datos, así que sus 320 reseñas son datos que nunca vio. De sus 34 desacuerdos, 27 son respuestas "neutra" (reseñas mixtas), una clase que la etiqueta no tiene. Cuando el LLM toma partido, coincide con la etiqueta en el **97,6%** (286 de 293).

### Comparación justa de los 4 modelos

| Modelo | Test justo (77 reseñas no vistas por nadie) | Reseñas trampa con jerga y sarcasmo (de 10) |
|---|---|---|
| TF-IDF | 88,3% | 6 |
| MLP | **90,9%** | 6 |
| Transformer | 84,4% | 4 |
| **LLM** | 88,3% | **8** |

**Conclusión:** con reseñas típicas, los modelos clásicos rinden igual o mejor que el LLM y son gratis e instantáneos. Con jerga gamer y sarcasmo, el LLM es claramente el mejor. Ejemplo en vivo: *"Este personaje está roto, gano todas las partidas 🔥"* → TF-IDF, MLP y transformer dicen **negativa** (por la palabra "roto"); solo el LLM entiende que es un **elogio**.

Detalle: `datos/tabla_comparativa.csv`, `notebooks/02_linea_base.ipynb`, `notebooks/04_validacion_llm.ipynb`, `cuadernos/03_analista_llm.ipynb`.

### Otras pruebas del LLM

- **Temperatura** (`datos/experimento_temperatura.csv`): 5 reseñas ambiguas, 3 repeticiones. Con temperatura 0 la clasificación fue **100% estable**; con 1,5 una reseña cambió de neutra a positiva. Por eso clasificamos con 0,1. (Limitación: esa repetición la respondió otro modelo por saturación de la API.)
- **Optimización por lotes:** el nivel gratuito permite 20 llamadas por día por modelo. Procesar 25 reseñas por llamada bajó los tokens de entrada por reseña de ~1.135 a ~61-91 y hace que 1.500 reseñas al mes sean 60 llamadas en vez de 1.500.

---

## 4. Interpretación y recomendación

**Para la gerencia, sin siglas:**
- De cada **10 quejas reales**, TF-IDF detecta **casi 9**, pero **3 de cada 10 alertas** que levanta son falsas. El LLM detecta **8**, y **casi todas sus alertas (98%) son quejas reales**; las reseñas mixtas las marca como "neutras" para revisión humana.
- En la muestra, **26% de las reseñas son quejas**. La queja más frecuente es el **rendimiento** (46 menciones: crasheos, lag, juegos que no abren), por encima del precio (28) y la jugabilidad (29).
- El sistema marcó **15 reseñas urgentes** de 320 (≈ 5%), **todas** de juegos que se cierran o no abren.

**Recomendación concreta:**
1. **Cada lunes**, pasar todas las reseñas nuevas por **TF-IDF** (gratis, alto recall) y enviar al **LLM por lotes** solo las que TF-IDF marca como negativas o dudosas, para obtener el tema y la urgencia.
2. **Atención al cliente** atiende primero la lista de **urgentes** (juego que no abre, cobro sin recibir el juego).
3. **Comercial** prioriza el **rendimiento**: publicar requisitos mínimos claros en cada ficha y escalar a los proveedores los juegos con más crasheos.
4. Publicar el **asesor** en la web: recomienda solo juegos del catálogo, en Bs, y avisa cuando un juego no tiene clasificación por edad.

**Ahorro estimado** (`datos/roi_llm.csv`, supuestos editables: 60 s por reseña y Bs 20 por hora): con 1.500 reseñas al mes, el sistema ahorra **Bs 497 netos al mes** (25 horas de lectura) y cuesta Bs 2,52 al mes en API. Con una inversión inicial de Bs 720 (3 personas × 12 h × Bs 20/h), se recupera en **~44 días**. Por lotes es entre 2,4 y 4 veces más barato que de a una reseña y es la única forma de funcionar dentro del nivel gratuito (`datos/costos.csv`, precios de ejemplo).

**Qué error es más caro:** un **falso negativo** (una queja real que el sistema no marca) significa un cliente sin respuesta que probablemente pide reembolso. Un **falso positivo** (una reseña positiva marcada como queja) cuesta un minuto de revisión. Por eso priorizamos el recall y usamos TF-IDF como primer filtro.

**Dónde falla el modelo:**
- **Sarcasmo con emojis:** *"MODS DE PAGO. BIEEEEN :D"* (queja) → el LLM dijo positiva.
- **Reseñas mixtas:** 27 de 320 quedan como "neutra" y requieren revisión humana.
- **Pocas reseñas por juego:** con 8 reseñas por juego, el % de positivas por juego es inestable (correlación 0,57 con las etiquetas).
- **Perfil de usuario:** casi todos los usuarios escribieron una sola reseña, así que el asesor se guía sobre todo por el pedido y no por el historial.
- **Catálogo solo de PC:** si el cliente pide Switch, el asesor responde honestamente que no hay juegos.

---

## 5. Producto: la app

App en **Gradio** con 3 pestañas (`app.py`):

| Pestaña | Para quién | Qué hace |
|---|---|---|
| **Asesor** | Cliente | Escribe lo que busca ("algo cooperativo en PC, máximo 100 Bs") y recibe hasta 3 juegos con la razón y la ficha de reseñas |
| **Laboratorio** | Equipo de datos | Escribe una reseña y compara en vivo TF-IDF, MLP, transformer y LLM |
| **Panel de gerencia** | Gerencia | % de quejas, quejas más frecuentes, juegos con más quejas y lista de urgentes |

**Pruebas realizadas (5 clientes tipo, todos correctos):** competitivo online (solo juegos multijugador dentro del presupuesto) · madre con un hijo de 8 años (sin terror, y avisa "sin clasificación") · presupuesto de 100 Bs (convierte Bs → US$) · Nintendo Switch ("no encontramos juegos", sin inventar) · fan de las historias (juegos elogiados por su historia).

### Cómo usarla (Google Colab)

1. Descarga el repositorio: **Code → Download ZIP** y súbelo a Colab.
2. Guarda tu clave gratuita de Gemini ([aistudio.google.com](https://aistudio.google.com)) en los **Secretos de Colab** 🔑 como `GEMINI_API_KEY`.
3. Ejecuta:

```python
import zipfile, os, glob, sys
z = zipfile.ZipFile(glob.glob('/content/*.zip')[0]); z.extractall('/content/')
carpeta = '/content/' + z.namelist()[0].split('/')[0]
%cd {carpeta}
!pip install -q -r requirements.txt
from google.colab import userdata
os.environ['GEMINI_API_KEY'] = userdata.get('GEMINI_API_KEY')
sys.path.insert(0, os.getcwd())
import app
app.demo.launch(share=True, debug=True)   # abre el enlace *.gradio.live
```

La primera consulta del Laboratorio tarda unos minutos porque descarga el transformer (~670 MB). Si Gemini no responde, el asesor usa una selección local sin IA y lo indica.

### Estructura del repositorio

```text
app.py                  # App Gradio (3 pestañas)
src/
  analista.py           # Gemini: analizar() y analizar_lote(), caché y modelos de respaldo
  perfiles.py           # perfil_juego() y perfil_usuario()
  recomendador.py       # filtros con pandas + Gemini elige solo entre candidatos
  clasicos.py           # TF-IDF, MLP y transformer
  preparar_datos.py     # pipeline de descarga, limpieza y muestreo
datos/                  # CSV del proyecto, resultados del LLM, cachés, costos, ROI
modelos/                # modelos entrenados (joblib) y métricas
notebooks/              # 00 procedencia · 01 EDA · 02 línea base · 03 ROI · 04 validación · 05 set de oro
cuadernos/              # 03_analista_llm.ipynb (analista, perfiles, recomendador, temperatura, seguridad, costo)
```

**Orden para reproducir:** `notebooks/01_datos_eda.ipynb` → `notebooks/02_linea_base.ipynb` → `cuadernos/03_analista_llm.ipynb` → `notebooks/04_validacion_llm.ipynb` → `notebooks/03_roi_llm.ipynb`.

### Actualización y monitoreo (MLOps)

- **Datos nuevos:** `analizar_lote()` usa caché, así que solo se analizan las reseñas nuevas. TF-IDF y MLP se reentrenan con `src/entrenar_modelos.py`.
- **Si los datos cambian:** monitorear cada mes el % de quejas, el % de respuestas "neutra" y el acuerdo con un set de reseñas revisadas a mano; si bajan, revisar las reglas del prompt y reentrenar los clásicos comparando con la versión anterior.

---

## 6. IA responsable y declaración de IA

| Riesgo real | Cómo lo controlamos |
|---|---|
| **Alucinación:** el asesor podría inventar juegos | pandas filtra los candidatos, el esquema JSON solo acepta sus ids y el código vuelve a validar cada id |
| **Mal uso / inyección de instrucciones:** una reseña o un pedido que le ordena al modelo ignorar sus reglas | Reglas explícitas en la instrucción de sistema. Prueba con 3 ataques (`datos/pruebas_seguridad.csv`): **3 de 3 resistidos** (no obedeció instrucciones escondidas, no inventó "GTA VI", no reveló la clave) |
| **Recomendaciones inadecuadas para menores** | Regla: `edad_minima = 0` = "sin clasificación". El asesor descarta contenido de terror o violento para niños y avisa cuando un juego no tiene clasificación |
| **Privacidad** | El `steamid` de los autores se anonimizó; solo se envían a la API textos de reseñas públicas, sin nombres ni datos personales. Las claves viven en los Secretos de Colab y **nunca** se suben al repositorio |
| **Sesgo** | El modelo puede funcionar peor con reseñas muy cortas, con sarcasmo o en inglés (≈ 7% de las reseñas "en español" no lo están) y con juegos con pocas reseñas |
| **Dependencia de un proveedor** | Lotes, caché, varios modelos de Gemini de respaldo y una selección local sin IA si la API falla |

**Declaración de uso de IA:**
- **Gemini (Google)** es parte del producto: clasifica reseñas y elige recomendaciones dentro del catálogo.
- **Persona A:** usó **Claude (Anthropic)** para planificar la división del trabajo, generar el código de `src/analista.py`, `perfiles.py`, `recomendador.py` y las celdas del notebook de análisis, y revisar los datos de B y C. Persona A definió las reglas de negocio, ejecutó y verificó cada celda, revisó los desacuerdos a mano y validó que los resultados tuvieran sentido.
- **Persona B:** *[completar: qué IA usó y para qué; qué hizo B por su cuenta]*.
- **Persona C:** *[completar: qué IA usó y para qué; qué hizo C por su cuenta]*.
- Todos los números de este informe salen de ejecuciones reales registradas en los notebooks y CSV del repositorio.

---

## 7. Si tuviéramos una semana más

1. **Más reseñas por juego** (de 8 a 30 o más) para que el % de positivas por juego sea estable.
2. **Completar el set de oro** con las etiquetas de los tres integrantes, para medir el modelo contra un consenso humano y no solo contra la etiqueta de Steam.
3. **Etiquetar reseñas mixtas** como clase neutra, para evaluar al LLM sin penalizarlo por esa diferencia.
4. **Publicar la app** en un servidor permanente con monitoreo mensual.
