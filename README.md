# Tienda IA de Videojuegos

Proyecto académico de Ciencia de Datos II, UPB. La app compara sentimientos y recomienda títulos del catálogo.

## Ejecutar en Windows

1. Instala Python 3.12 de 64 bits y extrae el proyecto.
2. Ejecuta `instalar_windows.bat` con conexión a Internet.
3. Ejecuta `iniciar_windows.bat`. Introduce tu clave de Gemini cuando se solicite, o pulsa Enter para usar el modo local.
4. Abre la dirección local mostrada en la terminal y mantenla abierta durante la sesión.

Los detalles y comandos de PowerShell están en `LEEME_EJECUTAR.md`. La primera consulta del Laboratorio puede descargar un transformer grande. No guardes claves en el repositorio. Sin clave algunas funciones de Gemini estarán disponibles solo como estado informativo o selección local.

## Estructura

| Ruta | Contenido |
|---|---|
| `app.py` | Interfaz con Asesor, Laboratorio y Panel |
| `src/` | Analista, perfiles, asesor, modelos y validaciones |
| `datos/` | Catálogo, reseñas, métricas y casos |
| `modelos/` | Modelos clásicos y resultados registrados |
| `notebooks/` y `cuadernos/` | Exploración, modelos, análisis y ROI |
| `tests/` | Pruebas locales y scripts de auditoría |
| `respaldo/` | Resultados de QA y registro de correcciones |
| `informe.md` | Informe final con fuentes y limitaciones |
| `presentacion.pptx` | Doce diapositivas para exponer |

## Comprobación previa a la presentación

Prueba «algo gratis en PC», «juego para mi hijo de 8 años» y «algo en Switch». El asesor puede pedir aclaración si no verifica una condición. Prueba tres textos de `datos/trampas.csv` en Laboratorio y pulsa Actualizar indicadores en Panel. La clasificación por edad 0 significa sin clasificación.

Los cinco casos originales y las consultas complementarias están documentados en `respaldo/qa_resultados.csv`. Para repetir la prueba local ejecuta `python tests/qa_casos_entrega.py` desde la raíz con el entorno virtual activo. No usa Gemini ni rellena su caché. Verifica en vivo la conexión antes de presentar.

## Google Colab

Sube y extrae el proyecto, entra en su carpeta e instala con `!pip install -r requirements_pc.txt`. Configura `GEMINI_API_KEY` en Secretos de Colab y léelo con `userdata.get("GEMINI_API_KEY")` para asignarlo a `os.environ`. Ejecuta `import app; app.demo.launch(share=True)` para obtener un enlace temporal. No publiques la clave.

## Uso de IA y responsabilidad

Gemini se usa en el producto. A declaró haber utilizado Claude para planificación, código y revisión. ChatGPT apoyó la preparación de QA, informe y diapositivas de esta entrega. Las declaraciones individuales de B y C deben completarse con la información real de cada integrante antes de entregar. El equipo revisa los resultados y asume la responsabilidad final.

## Límites

La muestra de 320 incluye ejemplos de entrenamiento. El test común tiene 77 IDs y un texto repetido en entrenamiento. El set de oro aún carece de consenso humano. Las métricas de trampas proceden de diez casos. Los precios, el ROI y las cuotas de API son escenarios de referencia. Consulta `informe.md` y `respaldo/auditoria_qa.md` para el alcance completo.
