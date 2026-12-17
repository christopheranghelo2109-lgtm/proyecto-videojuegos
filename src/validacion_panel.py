"""Lectura completa y validada antes de publicar indicadores."""
import csv


def leer_panel(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.DictReader(f, strict=True)
        obligatorias = {"reseña_id", "juego_id", "sentimiento", "urgente", "quejas", "resumen"}
        if not obligatorias <= set(lector.fieldnames or []):
            raise ValueError("Faltan columnas del panel.")
        filas = list(lector)
    ids = set()
    for fila in filas:
        if None in fila or any(fila.get(k) is None for k in obligatorias):
            raise ValueError("Hay filas incompletas.")
        identificador = fila["reseña_id"].strip()
        if not identificador or identificador in ids or not fila["juego_id"].strip():
            raise ValueError("Hay identificadores vacíos o repetidos.")
        ids.add(identificador)
        if fila["sentimiento"].strip().lower() not in {"positiva", "negativa", "neutra"}:
            raise ValueError("Hay sentimientos inválidos.")
        if fila["urgente"].strip().lower() not in {"true", "false"}:
            raise ValueError("Hay valores de urgencia inválidos.")
        fila["sentimiento"] = fila["sentimiento"].strip().lower()
        fila["urgente"] = fila["urgente"].strip().lower()
    if not filas:
        raise ValueError("El archivo no contiene reseñas.")
    return filas
