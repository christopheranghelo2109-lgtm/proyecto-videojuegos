import json
import time
import requests

APPIDS = {
    730: "Counter-Strike 2",
    570: "Dota 2",
    1091500: "Cyberpunk 2077",
    1245620: "Elden Ring",
    292030: "The Witcher 3",
    413150: "Stardew Valley",
    1086940: "Baldur's Gate 3",
    271590: "GTA V",
    1174180: "Red Dead Redemption 2",
    489830: "Skyrim SE",
}

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})

for appid, name in APPIDS.items():
    row = {"appid": appid, "name": name}
    for lang in ("spanish", "latam"):
        url = "https://store.steampowered.com/appreviews/%s" % appid
        params = {
            "json": 1,
            "language": lang,
            "filter": "all",
            "num_per_page": 1,
            "purchase_type": "all",
        }
        try:
            r = S.get(url, params=params, timeout=30)
            data = r.json()
            qs = data.get("query_summary", {})
            row[lang] = qs.get("total_reviews")
            row[lang + "_status"] = r.status_code
        except Exception as e:
            row[lang] = None
            row[lang + "_status"] = str(e)
        time.sleep(0.4)
    print(json.dumps(row, ensure_ascii=False))
