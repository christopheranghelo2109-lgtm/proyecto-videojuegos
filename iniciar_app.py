"""Inicia la aplicación sin guardar la clave de Gemini en disco."""
import getpass
import os
import runpy
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
if not os.environ.get("GEMINI_API_KEY"):
    try:
        clave = getpass.getpass("Clave Gemini (Enter para continuar sin clave): ")
    except (EOFError, KeyboardInterrupt):
        clave = ""
    if clave.strip():
        os.environ["GEMINI_API_KEY"] = clave.strip()
    del clave
runpy.run_path("app.py", run_name="__main__")
