# Ejecutar la tienda de videojuegos en otra PC

## Windows

1. Extrae todo el ZIP en una carpeta propia. No ejecutes archivos desde dentro del ZIP.
2. Instala Python 3.12 de 64 bits desde https://www.python.org/downloads/ e incluye el lanzador `py`. Activa la opción de agregar Python al PATH si aparece.
3. Abre la carpeta extraída y ejecuta `instalar_windows.bat`. Necesitas Internet para descargar las dependencias. La descarga de PyTorch puede ser grande.
4. Ejecuta `iniciar_windows.bat`. Si tienes una clave de Gemini, introdúcela cuando se solicite. No se muestra al escribirla ni se guarda en un archivo. Puedes pulsar Enter para continuar sin ella.
5. Abre en el navegador la dirección local que aparezca en la terminal, normalmente http://127.0.0.1:7860. Mantén abierta la terminal mientras uses la app.
6. Para cerrar, pulsa Ctrl+C en la terminal.

Si prefieres PowerShell, desde la carpeta del proyecto ejecuta

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements_pc.txt
.\.venv\Scripts\python.exe iniciar_app.py
```

## Gemini y modelos

La clave debe tener acceso y cuota de Gemini. También puedes definir `GEMINI_API_KEY` en la sesión antes de iniciar. Sin clave, las funciones que requieren Gemini pueden indicar que no están disponibles. No compartas la clave ni la subas al repositorio. Si una clave se expuso anteriormente, revócala y crea otra.

El laboratorio puede descargar el transformer en su primer uso. Esto requiere Internet y espacio en disco. Los modelos clásicos incluidos fueron serializados con scikit-learn 1.10.0 y `requirements_pc.txt` fija esa versión.

## Comprobación rápida

- Asesor: prueba una consulta de PC gratis y otra de una plataforma sin coincidencias. Revisa restricciones y fichas.
- Laboratorio: compara una reseña positiva, una negativa y una con ironía. Los modelos pueden discrepar.
- Panel de gerencia: pulsa Actualizar indicadores.

Para ejecutar pruebas desde PowerShell después de instalar:

```powershell
.\.venv\Scripts\python.exe tests/qa_ab.py
.\.venv\Scripts\python.exe tests/qa_integridad.py
.\.venv\Scripts\python.exe tests/qa_generalizacion.py
.\.venv\Scripts\python.exe tests/qa_avanzado.py
```

Los informes están en `respaldo/`. Algunas pruebas pueden regenerar informes locales. Revisa las opciones de cada script antes de ejecutar pruebas que usen servicios externos.

## Contenido y procedencia

Esta copia parte de la rama `c-qa-avanzado` del repositorio proyecto-videojuegos. `MANIFIESTO_QA.json` registra los identificadores de los archivos de origen. Se omitieron los dos cachés de respuestas de `datos/` para evitar distribuir contenido privado. Se pueden regenerar durante el uso. Los lanzadores, esta guía y `requirements_pc.txt` se añadieron para facilitar la ejecución.

## Si falla

- Si `py` no se reconoce, reinstala Python 3.12 con el lanzador y abre una terminal nueva.
- Si la instalación falla, revisa Internet, espacio libre y que Python sea de 64 bits.
- Si Gemini rechaza una solicitud, revisa la clave, la cuota y la conexión.
- Si el puerto está ocupado, cierra otra instancia de la aplicación y vuelve a iniciarla.
- La aplicación se abre solo en la PC local. No hace falta publicar un enlace de Gradio.
