import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import preparar_datos as pd  # noqa: E402

APPIDS = [292030, 413150, 1091500, 1245620, 1086940, 570, 620, 440, 730, 10]

sesion = pd.requests.Session()
sesion.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    }
)

for app_id in APPIDS:
    try:
        payload = pd.cargar_cache_appdetails(app_id, sesion)
        meta = pd.parsear_metadata(app_id, "", payload)
        print(json.dumps({"app_id": app_id, "ok": bool(meta), "meta": meta}, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"app_id": app_id, "error": str(exc)}, ensure_ascii=False))
