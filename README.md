# Proyecto final: Tienda IA de Videojuegos

Proyecto académico de Ciencia de Datos II (UPB, Bolivia). Simula una tienda de videojuegos que analiza reseñas, construye perfiles y recomienda títulos del catálogo. Las recomendaciones son demostrativas y no reemplazan una decisión de compra.

## Funciones

- **Asesor:** recibe lo que busca una persona y un `usuario_id` opcional. Muestra hasta tres juegos devueltos por el recomendador, junto con la razón y la ficha del juego.
- **Laboratorio:** compara el sentimiento asignado a una reseña por TF-IDF, MLP, transformer y LLM. Los desacuerdos quedan visibles.
- **Panel de gerencia:** muestra total de reseñas, porcentaje negativas, urgentes, juegos con más negatividad y quejas frecuentes desde `datos/reseñas_analizadas.csv`.

## Estructura

```text
app.py                         # Interfaz Gradio (Persona C)
datos/
  CONTRATO_DATOS.md            # Contrato compartido
  trampas.csv                  # Reseñas con jerga e ironía para evaluación
  casos_prueba.csv             # Casos de QA del asesor
src/                            # Módulos integrados de A y B
modelos/                       # Modelos entrenados por B
```

## Instalación local

En PowerShell, desde la raíz del repositorio:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

La aplicación muestra una URL local y, al ejecutarse con `share=True`, una URL temporal de Gradio. No subas `.venv`, cachés, archivos crudos ni claves al repositorio.

## Ejecución en Google Colab

1. Sube o clona el repositorio en el entorno de Colab.
2. Instala dependencias con `!pip install -r requirements.txt`.
3. Ejecuta `!python app.py` o importa las funciones desde una celda.
4. Configura los secretos antes de usar proveedores externos.

## Secretos y modelos

Gemini y Claude se usan mediante los módulos de `src/` integrados por Persona A. Las claves van únicamente en variables de entorno o Colab Secrets, por ejemplo `GOOGLE_API_KEY` y `ANTHROPIC_API_KEY`; nunca se escriben en código, notebooks, CSV, README ni GitHub.

Persona B aporta TF-IDF, MLP y transformer mediante `src/clasicos.py`. Persona A aporta `analizar`, perfiles y `recomendar`. Mientras esos módulos o las respuestas de caché no estén integrados, la app informa que el servicio no está disponible y no inventa resultados.

## Limitaciones conocidas

- La calidad del asesor depende de que el catálogo y las reseñas integrados estén completos.
- La jerga gamer, la ironía y el sarcasmo se evalúan con `datos/trampas.csv`; no se debe concluir superioridad de un modelo sin medirla.
- El Panel de gerencia requiere `datos/reseñas_analizadas.csv`; si no existe, muestra un aviso en lugar de fallar.
