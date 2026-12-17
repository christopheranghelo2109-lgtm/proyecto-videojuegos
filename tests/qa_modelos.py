"""Evalúa modelos clásicos sin reentrenar y sin conexión. Usa test_ids.csv."""
import argparse
import json
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from src import clasicos

CLASES = ["negativa", "neutra", "positiva"]


def medidas(y, pred):
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=CLASES, zero_division=0)
    m = confusion_matrix(y, pred, labels=CLASES)
    return dict(n=len(y), accuracy=float(accuracy_score(y, pred)), clases=CLASES,
                matriz=m.tolist(), precision=p.tolist(), recall=r.tolist(), f1=f.tolist(),
                soporte=n.tolist(), negativa_binaria=dict(tp=int(m[0,0]), fp=int(m[1:,0].sum()),
                fn=int(m[0,1:].sum()), tn=int(m[1:,1:].sum())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="respaldo/metricas_qa.json")
    ap.add_argument("--datos", default=str(RAIZ / "datos/reseñas.csv"))
    ap.add_argument("--orden", help="Solo para ejecución local con un extracto del test y el orden de etiquetas original")
    args = ap.parse_args()
    datos = pd.read_csv(args.datos, encoding="utf-8-sig")
    orden = pd.read_csv(args.orden, encoding="utf-8-sig") if args.orden else datos
    ids = pd.read_csv(RAIZ / "datos/test_ids.csv", encoding="utf-8-sig")["reseña_id"].tolist()
    _, test = train_test_split(orden, test_size=.25, stratify=orden["sentimiento"], random_state=42)
    if list(test["reseña_id"]) != ids:
        raise ValueError("Los IDs de test no coinciden con la división del entrenamiento.")
    if datos["reseña_id"].duplicated().any():
        raise ValueError("Hay IDs de reseña duplicados.")
    test = datos.set_index("reseña_id").loc[ids].reset_index()
    juegos = pd.read_csv(RAIZ / "datos/juegos.csv").set_index("juego_id")
    tracemalloc.start()
    t = time.perf_counter()
    clasicos._cargar_clasicos()
    X = clasicos._vectorizador.transform(test["texto"].astype(str))
    preparacion = time.perf_counter() - t
    grupos = {
        "longitud": test["texto"].astype(str).str.len().map(lambda n: "hasta 50" if n <= 50 else "51-200" if n <= 200 else "más de 200"),
        "plataforma_catalogo": test["juego_id"].map(juegos["plataforma"]).fillna("desconocida"),
    }
    # Cada género incluye juegos multigénero, por lo que los grupos pueden solaparse.
    generos = sorted({g for s in juegos["genero"].dropna() for g in s.split(";")})
    genero_juego = test["juego_id"].map(juegos["genero"]).fillna("")
    resultado = {"referencia": "recommended de Steam, división estratificada seed=42; no es etiqueta humana de sentimiento",
                 "division_verificada": True, "preparacion_s": preparacion, "modelos": {}}
    for nombre, modelo in [("TF-IDF", clasicos._logreg), ("MLP", clasicos._mlp)]:
        t = time.perf_counter()
        pred = modelo.predict(X)
        segundos = time.perf_counter() - t
        y = test["sentimiento"]
        info = medidas(y, pred)
        probabilidades = modelo.predict_proba(X)
        confianza = probabilidades.max(axis=1)
        incorrectas = pred != y.to_numpy()
        info["confianza"] = {"errores": int(incorrectas.sum()),
            "errores_confianza_ge_0_9": int(((confianza >= .9) & incorrectas).sum()),
            "nota": "Probabilidades del modelo sin calibración independiente."}
        info["prediccion_s"] = segundos
        info["grupos"] = {}
        mascaras = [(tipo + ": " + str(valor), serie.eq(valor).to_numpy())
                   for tipo, serie in grupos.items() for valor in serie.unique()]
        mascaras += [("género: " + g, genero_juego.str.split(";").map(lambda x: g in x).to_numpy()) for g in generos]
        for grupo, mascara in mascaras:
            yy, pp = y.to_numpy()[mascara], pred[mascara]
            conteo = Counter(yy)
            info["grupos"][grupo] = medidas(yy, pp) if len(yy) >= 50 and min(conteo.get(c, 0) for c in ("negativa","positiva")) >= 10 else {"n":len(yy), "estado":"muestra insuficiente"}
        resultado["modelos"][nombre] = info
    resultado["pico_python_MiB"] = tracemalloc.get_traced_memory()[1] / 1024**2
    tracemalloc.stop()
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Guardado:", args.salida)


if __name__ == "__main__":
    main()
