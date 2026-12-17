"""QA local de los cinco casos. No llama a servicios externos."""
import csv
import re
import sys
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import app
from src.asesor_validado import cargar_catalogo, recomendar

def ejecutar():
    catalogo = {j["juego_id"]: j for j in cargar_catalogo()}
    alias = {"PC": {"Windows", "Mac", "Linux"}, "Nintendo Switch": {"Switch"}, "PlayStation 5": {"PS5"}}
    with (RAIZ / "datos/casos_prueba.csv").open(encoding="utf-8-sig", newline="") as f:
        casos = list(csv.DictReader(f))
    resultados = []
    for c in casos:
        captura = []
        def local(pedido, usuario=None):
            r = recomendar(pedido, usuario, usar_llm=False)
            captura.extend(r)
            return r
        with patch.object(app, "recomendar", local):
            original = app.ejecutar_asesor(c["pedido"], "")
        ids_original = ";".join(r["juego_id"] for r in captura)
        captura.clear()
        edad = re.search(r"(\d+)\s*años", c["pedido"])
        nombre_plataforma = {"PlayStation 5": "PS5"}.get(c["plataforma"], c["plataforma"])
        consulta = f'{nombre_plataforma} hasta {c["presupuesto_max"]} USD'
        if edad:
            consulta += f" para {edad.group(1)} años"
        if c["cliente_id"] == "c_competitivo":
            consulta += " multijugador"
        with patch.object(app, "recomendar", local):
            complementaria = app.ejecutar_asesor(consulta, "")
        juegos = [catalogo[r["juego_id"]] for r in captura]
        plataforma_ok = all(set(j["plataforma"].split(";")) & alias[c["plataforma"]] for j in juegos) if juegos else "no aplica"
        precio_ok = all(j["precio"] <= float(c["presupuesto_max"]) for j in juegos) if juegos else "no aplica"
        edad_ok = all(0 < j["edad_minima"] <= int(edad.group(1)) for j in juegos) if edad and juegos else "no aplica"
        if not juegos:
            estado = "abstención en prueba estructurada" if "No encontramos" in complementaria else "revisar"
        else:
            estado = "filtros verificados; pertinencia pendiente"
        resultados.append({
            "cliente_id": c["cliente_id"], "pedido": c["pedido"], "plataforma": c["plataforma"],
            "presupuesto_max_usd": c["presupuesto_max"], "resultado_original": original,
            "ids_original": ids_original, "consulta_complementaria": consulta,
            "recomendaciones_complementarias": ";".join(j["titulo"] for j in juegos),
            "plataforma_ok": plataforma_ok, "presupuesto_ok": precio_ok, "edad_ok": edad_ok,
            "estado": estado, "observaciones": "Modo local sin Gemini. La consulta complementaria omite preferencias no verificables; revisar pertinencia y contexto."
        })
    with (RAIZ / "respaldo/qa_resultados.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(resultados[0]))
        w.writeheader()
        w.writerows(resultados)
    return resultados

if __name__ == "__main__":
    for r in ejecutar():
        print(r["cliente_id"], r["estado"])
