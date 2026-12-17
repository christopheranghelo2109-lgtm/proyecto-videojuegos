"""Carga pequeña y simulación de caché. No realiza peticiones externas."""
import json
import sys
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src import asesor_validado as asesor


def main():
    tracemalloc.start()
    catalogo = asesor.cargar_catalogo()
    f = asesor.interpretar("aventura para PC, sin multijugador")
    t = time.perf_counter()
    for _ in range(100):
        asesor.filtrar(catalogo * 125, f)
    segundos = time.perf_counter() - t
    t = time.perf_counter()
    try:
        asesor.interpretar("juego " * 20000)
    except ValueError:
        largo = "rechazado antes de procesar"
    duracion_largo = time.perf_counter() - t
    llamadas = []
    def generar(**kw):
        llamadas.append(1)
        return SimpleNamespace(text='{"ids":["j_001"]}')
    cliente = lambda: SimpleNamespace(models=SimpleNamespace(generate_content=generar))
    with patch.object(asesor, "_cache_ids", asesor.OrderedDict()):
        with ThreadPoolExecutor(max_workers=4) as pool:
            resultados = list(pool.map(lambda _: asesor._seleccionar("simulado", "mismo", None, cliente, ["j_001"]), range(20)))
    datos = dict(filtrado_filas=len(catalogo)*125, repeticiones=100, filtrado_s=segundos,
                 entrada_larga=largo, entrada_larga_s=duracion_largo, solicitudes_simuladas=20,
                 llamadas_simuladas=len(llamadas), resultados_consistentes=all(r == ["j_001"] for r in resultados),
                 pico_python_MiB=tracemalloc.get_traced_memory()[1]/1024**2)
    tracemalloc.stop()
    print(json.dumps(datos, ensure_ascii=False, indent=2))
    destino = RAIZ / "respaldo/rendimiento_qa.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
