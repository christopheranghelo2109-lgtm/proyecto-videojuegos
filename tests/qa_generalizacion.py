"""Comparación exhaustiva de filtros con un oráculo independiente del analizador."""
import itertools
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.asesor_validado import cargar_catalogo, interpretar, filtrar


def main():
    catalogo = cargar_catalogo()
    n, fallos = 0, []
    inicio = time.perf_counter()
    for genero, plataforma, precio, multi, edad in itertools.product(
        ["Acción", "Aventura", "Casual", "Rol", "Estrategia"],
        ["Windows", "Linux", "Switch", "PS5", "Xbox"],
        [0, 10, 40], [False, True], [8, 13, 18]):
        modo = "con multijugador" if multi else "sin multijugador"
        partes = [f"juegos de {genero} para {plataforma}", modo,
                  f"hasta {precio} dólares", f"para alguien de {edad} años"]
        for pedido in [", ".join(partes), ", ".join(reversed(partes))]:
            esperado = {j["juego_id"] for j in catalogo if genero in j["genero"].split(";")
                        and plataforma in j["plataforma"].split(";") and j["precio"] <= precio
                        and j["multijugador"] == multi and 0 < j["edad_minima"] <= edad}
            try:
                obtenido = {j["juego_id"] for j in filtrar(catalogo, interpretar(pedido, catalogo))}
            except ValueError as exc:
                obtenido = set()
                if esperado:
                    fallos.append((pedido, str(exc)))
            if obtenido != esperado:
                fallos.append((pedido, sorted(esperado ^ obtenido)))
            n += 1
    print("Combinaciones:", n, "| discrepancias:", len(fallos),
          "| segundos:", round(time.perf_counter()-inicio, 3))
    for fallo in fallos[:10]:
        print(fallo)
    return bool(fallos)


if __name__ == "__main__":
    raise SystemExit(main())
