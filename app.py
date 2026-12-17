"""Aplicación Gradio para la demostración del proyecto de videojuegos."""

# Importa csv para separar listas de quejas sin depender de formatos no seguros.
import csv
# Importa Path para construir rutas que funcionen desde la raíz del repositorio.
from pathlib import Path
# Importa tipos para documentar los contratos compartidos.
from typing import Any
# Importa os y sys para que los módulos de src/ encuentren la carpeta datos/.
import os
import sys

# Importa Gradio para construir la interfaz web de la demostración.
try:
    import gradio as gr
except ImportError:
    gr = None

# Define la ruta de la raíz del repositorio a partir de este archivo.
RAIZ = Path(__file__).resolve().parent
# Define la ruta esperada para los resultados del análisis LLM.
RUTA_RESEÑAS_ANALIZADAS = RAIZ / "datos" / "reseñas_analizadas.csv"
# Indica a src/ dónde están los datos y permite importar el paquete src desde cualquier carpeta.
os.environ.setdefault("RUTA_DATOS", str(RAIZ / "datos"))
sys.path.insert(0, str(RAIZ))
# La clave GEMINI_API_KEY se define fuera del código (Secretos de Colab o variable de entorno).

# Títulos de los juegos para mostrar nombres en vez de ids en el panel.
def _titulos() -> dict[str, str]:
    ruta = RAIZ / "datos" / "juegos.csv"
    if not ruta.exists():
        return {}
    with ruta.open("r", encoding="utf-8", newline="") as archivo:
        return {fila["juego_id"]: fila["titulo"] for fila in csv.DictReader(archivo)}


# Usa una implementación temporal cuando los módulos de A aún no están integrados.
def analizar(texto: str) -> dict[str, Any]:
    """Analiza una reseña con Gemini cuando esté disponible; si no, usa un mock seguro."""
    # Intenta importar la función real sin romper la demo si todavía no existe.
    try:
        from src.analista import analizar as analizar_real
        return analizar_real(texto)
    # Captura errores de importación o disponibilidad de servicio sin exponer detalles internos.
    except Exception as error:
        print("analizar falló:", type(error).__name__)
        # Devuelve una respuesta explícitamente marcada como temporal y válida para el contrato.
        return {
            "sentimiento": "no disponible",
            "aspectos": [],
            "quejas": [],
            "tipo_jugador": "no disponible",
            "urgente": False,
            "resumen": "El análisis LLM no está disponible todavía; se muestra una respuesta temporal.",
            "fuente": "mock",
        }


# Conserva la firma compartida para la ficha de un juego.
def perfil_juego(juego_id: str) -> dict[str, Any]:
    """Obtiene la ficha de un juego desde el módulo de A o devuelve un estado temporal."""
    try:
        from src.perfiles import perfil_juego as perfil_juego_real
        return perfil_juego_real(juego_id) or {"mensaje": "Juego no encontrado en el catálogo."}
    except Exception as error:
        print("perfil_juego falló:", error)
        return {"juego_id": juego_id, "mensaje": "Ficha no disponible hasta integrar perfiles."}


# Conserva la firma compartida para el perfil de un usuario.
def perfil_usuario(usuario_id: str) -> dict[str, Any]:
    """Obtiene el perfil de usuario si el módulo integrado ya está disponible."""
    try:
        from src.perfiles import perfil_usuario as perfil_usuario_real
        return perfil_usuario_real(usuario_id)
    except Exception as error:
        print("perfil_usuario falló:", error)
        return {"usuario_id": usuario_id, "mensaje": "Perfil no disponible hasta integrar datos."}


# Conserva la firma compartida para el asesor de recomendaciones.
def recomendar(pedido, usuario_id=None):
    from src.asesor_validado import recomendar as recomendar_validado
    return recomendar_validado(pedido, usuario_id)



# Conserva la firma compartida para los tres modelos de B.
def predecir_clasicos(texto: str) -> dict[str, str]:
    """Devuelve predicciones clásicas reales o valores temporales claramente identificados."""
    try:
        from src.clasicos import predecir_clasicos as predecir_real
        return predecir_real(texto)
    except Exception as error:
        print("predecir_clasicos falló:", error)
        return {"tfidf": "no disponible", "mlp": "no disponible", "transformer": "no disponible"}


def ejecutar_asesor(pedido: str, usuario_id: str) -> str:
    """Convierte las recomendaciones en una tabla Markdown legible para la primera pestaña."""
    # Valida que la persona haya escrito una necesidad antes de llamar al recomendador.
    if not pedido or not pedido.strip():
        return "Escribe qué juego buscas para recibir recomendaciones."
    # Convierte el campo opcional vacío en None para respetar la firma compartida.
    identificador = (usuario_id or "").strip() or None
    # Solicita la lista de recomendaciones sin inventar juegos cuando el servicio falle.
    try:
        recomendaciones = recomendar(pedido.strip(), identificador)
    except ValueError as exc:
        return str(exc)
    except Exception as exc:
        print("Asesor no disponible:", type(exc).__name__)
        return "El asesor no está disponible. Revisa el catálogo e intenta de nuevo."
    # Distingue un error del servicio (None) de un pedido sin coincidencias ([]).
    if recomendaciones is None:
        return "El asesor no está disponible en este momento. Intenta de nuevo en unos segundos."
    if not recomendaciones:
        return "No encontramos juegos que cumplan tu pedido (plataforma, precio o edad). Prueba con otros filtros."
    # Prepara el encabezado de la tabla de resultados.
    lineas = ["| Juego | ID | Razón | Ficha |", "|---|---|---|---|"]
    # Recorre como máximo tres recomendaciones, tal como pide el producto.
    for recomendacion in recomendaciones[:3]:
        # Lee claves comunes sin fallar si la respuesta aún evoluciona dentro del contrato.
        juego_id = str(recomendacion.get("juego_id", "sin ID"))
        titulo = str(recomendacion.get("titulo", juego_id))
        razon = str(recomendacion.get("razon", "Razón no disponible.")).replace("|", "/")
        ficha = perfil_juego(juego_id)
        ficha_texto = str(ficha.get("resumen", ficha.get("mensaje", "Ficha no disponible."))).replace("|", "/")
        # Agrega una fila escapando saltos de línea para conservar el formato de Markdown.
        lineas.append(f"| {titulo} | {juego_id} | {razon} | {ficha_texto} |")
    # Une todas las filas para que Gradio las renderice como Markdown.
    return "\n".join(lineas)


def ejecutar_laboratorio(texto: str) -> list[list[str]]:
    """Muestra las cuatro salidas sin ocultar desacuerdos entre modelos."""
    # Solicita las predicciones de los modelos clásicos.
    if not isinstance(texto, str) or not texto.strip():
        return [["Entrada", "Escribe una reseña."]]
    if len(texto) > 10000:
        return [["Entrada", "La reseña supera 10 000 caracteres. Acórtala para comparar."]]
    clasicos = predecir_clasicos(texto)
    # Solicita el análisis LLM bajo la misma entrada.
    llm = analizar(texto)
    # Devuelve una tabla de dos columnas, una fila por modelo.
    return [
        ["TF-IDF", str(clasicos.get("tfidf", "no disponible"))],
        ["MLP", str(clasicos.get("mlp", "no disponible"))],
        ["Transformer", str(clasicos.get("transformer", "no disponible"))],
        ["LLM", str(llm.get("sentimiento", "no disponible"))],
    ]


def cargar_panel() -> tuple[str, list[list[str]], list[list[str]]]:
    """Carga indicadores del CSV integrado o muestra un estado informativo sin romper la app."""
    # Evita que la pestaña falle mientras A todavía no entregó el archivo compartido.
    if not RUTA_RESEÑAS_ANALIZADAS.exists():
        aviso = "Aún no existe datos/reseñas_analizadas.csv. El panel se habilitará al integrar el análisis de A."
        return aviso, [], []
    # Abre el CSV con UTF-8 y DictReader para usar nombres de columna explícitos.
    from src.validacion_panel import leer_panel
    try:
        filas = leer_panel(RUTA_RESEÑAS_ANALIZADAS)
    except (OSError, UnicodeError, csv.Error, ValueError):
        return "No se pudieron validar los indicadores. Revisa el CSV de reseñas.", [], []
    # Calcula los tres indicadores solicitados a partir de las filas disponibles.
    total = len(filas)
    negativas = sum(fila.get("sentimiento") == "negativa" for fila in filas)
    urgentes = [fila for fila in filas if fila.get("urgente", "").lower() == "true"]
    porcentaje = (negativas / total * 100) if total else 0
    # Cuenta reseñas negativas por juego para identificar los mayores porcentajes cuando hay datos base.
    por_juego: dict[str, list[int]] = {}
    for fila in filas:
        juego_id = fila.get("juego_id", "sin juego")
        conteo = por_juego.setdefault(juego_id, [0, 0])
        conteo[0] += 1
        conteo[1] += int(fila.get("sentimiento") == "negativa")
    titulos = _titulos()
    ordenados = sorted(por_juego.items(), key=lambda item: item[1][1] / item[1][0] if item[1][0] else 0, reverse=True)
    juegos_negativos = [[titulos.get(juego, juego), f"{neg / cantidad * 100:.1f}%"] for juego, (cantidad, neg) in ordenados if cantidad]
    # Separa las quejas por punto y coma para respetar el contrato de datos.
    quejas: dict[str, int] = {}
    for fila in filas:
        for queja in fila.get("quejas", "").split(";"):
            texto = queja.strip()
            if texto:
                quejas[texto] = quejas.get(texto, 0) + 1
    # Crea un resumen visible y las dos tablas que necesita la pestaña.
    resumen = f"### Indicadores\n- Total de reseñas: **{total}**\n- Reseñas negativas: **{porcentaje:.1f}%**\n- Reseñas urgentes: **{len(urgentes)}**\n\n### Quejas frecuentes\n" + "\n".join(f"- {queja}: {cantidad}" for queja, cantidad in sorted(quejas.items(), key=lambda item: item[1], reverse=True)[:10])
    urgentes_tabla = [[fila.get("reseña_id", ""), fila.get("juego_id", ""), fila.get("resumen", "")] for fila in urgentes]
    return resumen, juegos_negativos, urgentes_tabla


# Construye la interfaz en pestañas para la demostración presencial.
demo = None
if gr is not None:
    with gr.Blocks(title="Tienda IA de Videojuegos") as demo:
        # Muestra un título y el alcance demostrativo de la aplicación.
        gr.Markdown("# Tienda IA de Videojuegos\nDemostración académica: recomendaciones y análisis de reseñas.")
        with gr.Tab("Asesor"):
            pedido = gr.Textbox(label="¿Qué buscas?", placeholder="Ej.: Quiero un RPG cooperativo para PC por menos de 40 dólares.")
            usuario = gr.Textbox(label="Usuario ID (opcional)", placeholder="Opcional, por ejemplo u_6099")
            boton_asesor = gr.Button("Buscar recomendaciones")
            resultado_asesor = gr.Markdown("Escribe una necesidad y pulsa el botón.")
            boton_asesor.click(ejecutar_asesor, inputs=[pedido, usuario], outputs=resultado_asesor)
        with gr.Tab("Laboratorio"):
            reseña = gr.Textbox(label="Reseña para evaluar", lines=4, placeholder="Ej.: Genial, otro parche que rompe todo.")
            boton_laboratorio = gr.Button("Comparar modelos")
            tabla_modelos = gr.Dataframe(headers=["Modelo", "Sentimiento"], datatype=["str", "str"], interactive=False)
            boton_laboratorio.click(ejecutar_laboratorio, inputs=reseña, outputs=tabla_modelos)
        with gr.Tab("Panel de gerencia"):
            boton_panel = gr.Button("Actualizar indicadores")
            resumen_panel = gr.Markdown("Pulsa actualizar para cargar datos integrados.")
            tabla_juegos = gr.Dataframe(headers=["Juego", "% negativas"], datatype=["str", "str"], interactive=False)
            tabla_urgentes = gr.Dataframe(headers=["Reseña", "Juego", "Resumen"], datatype=["str", "str", "str"], interactive=False)
            boton_panel.click(cargar_panel, outputs=[resumen_panel, tabla_juegos, tabla_urgentes])


    # Inicia la demo con enlace compartible cuando se ejecuta directamente.
if __name__ == "__main__":
    if demo is not None:
        demo.launch(share=False, server_name="127.0.0.1")
    else:
        from src.interfaz_local import iniciar
        iniciar(ejecutar_asesor, ejecutar_laboratorio, cargar_panel)

