"""Descarga en paralelo el resto del ZIP usando peticiones HTTP Range."""

from __future__ import annotations

import hashlib
import shutil
import threading
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "datos" / "crudo"
ZIP = CRUDO / "steam_reviews_2021.zip"
PARTES = CRUDO / "partes_zip"
FINAL = CRUDO / "steam_reviews_2021_full.zip"

URL = (
    "https://huggingface.co/datasets/GianLucaSpagnolo/Steam_Reviews_Dataset_2021/"
    "resolve/main/Steam_Reviews_Dataset_2021.zip?download=true"
)
TOTAL = 3_193_406_910
SHA_ESPERADO = "9733048d4fe53861a2a819b96b072a15bfc326cfd96d8e1e5c680908c68adc96"
N_HILOS = 8
BLOQUE = 1024 * 1024

lock = threading.Lock()


def log(msg: str) -> None:
    with lock:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def descargar_rango(indice: int, inicio: int, fin: int) -> Path:
    """Descarga el rango [inicio, fin] y devuelve la ruta de la parte."""
    PARTES.mkdir(parents=True, exist_ok=True)
    ruta = PARTES / f"parte_{indice:02d}.bin"
    esperado = fin - inicio + 1
    if ruta.exists() and ruta.stat().st_size == esperado:
        log(f"parte {indice}: ya completa ({esperado:,} bytes)")
        return ruta

    sesion = requests.Session()
    sesion.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Encoding": "identity",
        }
    )

    for intento in range(1, 7):
        escrito = ruta.stat().st_size if ruta.exists() else 0
        desde = inicio + escrito
        if desde > fin:
            break
        cabeceras = {"Range": f"bytes={desde}-{fin}"}
        try:
            with sesion.get(URL, headers=cabeceras, stream=True, timeout=(30, 120)) as r:
                if r.status_code != 206:
                    raise RuntimeError(
                        f"HTTP {r.status_code}; se esperaba 206. "
                        f"Content-Range={r.headers.get('Content-Range')}"
                    )
                content_range = r.headers.get("Content-Range", "")
                if not content_range.startswith(f"bytes {desde}-"):
                    raise RuntimeError(f"Content-Range inesperado: {content_range!r}")
                modo = "ab" if escrito else "wb"
                with ruta.open(modo) as f:
                    ultimo_aviso = escrito
                    for bloque in r.iter_content(BLOQUE):
                        if not bloque:
                            continue
                        f.write(bloque)
                        escrito += len(bloque)
                        if escrito - ultimo_aviso >= 64 * 1024 * 1024:
                            log(
                                f"parte {indice}: {escrito / 1024 / 1024:.0f}/"
                                f"{esperado / 1024 / 1024:.0f} MB"
                            )
                            ultimo_aviso = escrito
        except Exception as exc:  # noqa: BLE001
            log(f"parte {indice}: intento {intento} falló: {exc}")
            time.sleep(3 * intento)
            continue
        if ruta.exists() and ruta.stat().st_size == esperado:
            log(f"parte {indice}: completa ({esperado:,} bytes)")
            return ruta
        log(
            f"parte {indice}: tamaño {ruta.stat().st_size if ruta.exists() else 0:,} "
            f"de {esperado:,}; se reintenta"
        )
        time.sleep(2)

    raise RuntimeError(f"parte {indice}: no se pudo completar")


def main() -> None:
    if not ZIP.exists():
        raise FileNotFoundError(ZIP)
    parcial = ZIP.stat().st_size
    log(f"Archivo parcial: {parcial:,} bytes de {TOTAL:,}")
    if parcial >= TOTAL:
        log("El archivo ya está completo; no se descarga nada.")
        return

    restante = TOTAL - parcial
    tam_parte = (restante + N_HILOS - 1) // N_HILOS
    rangos = []
    for i in range(N_HILOS):
        inicio = parcial + i * tam_parte
        fin = min(inicio + tam_parte - 1, TOTAL - 1)
        if inicio <= fin:
            rangos.append((i, inicio, fin))
    log(f"Rangos: {[(i, a, b) for i, a, b in rangos]}")

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=N_HILOS) as pool:
        futuros = [pool.submit(descargar_rango, i, a, b) for i, a, b in rangos]
        for futuro in concurrent.futures.as_completed(futuros):
            futuro.result()

    log("Uniendo archivo parcial y partes ...")
    with FINAL.open("wb") as salida:
        with ZIP.open("rb") as origen:
            shutil.copyfileobj(origen, salida, length=8 * 1024 * 1024)
        for i, _, _ in rangos:
            parte = PARTES / f"parte_{i:02d}.bin"
            with parte.open("rb") as origen:
                shutil.copyfileobj(origen, salida, length=8 * 1024 * 1024)

    tam_final = FINAL.stat().st_size
    log(f"Archivo unido: {tam_final:,} bytes (esperado {TOTAL:,})")
    if tam_final != TOTAL:
        raise RuntimeError("El tamaño final no coincide con el esperado.")

    log("Calculando SHA-256 ...")
    h = hashlib.sha256()
    with FINAL.open("rb") as f:
        while True:
            datos = f.read(8 * 1024 * 1024)
            if not datos:
                break
            h.update(datos)
    sha = h.hexdigest()
    log(f"SHA-256: {sha}")
    if sha != SHA_ESPERADO:
        raise RuntimeError(
            f"El SHA-256 no coincide. Esperado {SHA_ESPERADO}, obtenido {sha}. "
            "Se conservan las partes para inspección."
        )

    ZIP.unlink()
    FINAL.replace(ZIP)
    log(f"ZIP completo y verificado: {ZIP} ({ZIP.stat().st_size:,} bytes)")
    log("Se pueden borrar las partes para liberar espacio.")


if __name__ == "__main__":
    main()
