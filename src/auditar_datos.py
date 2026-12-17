"""Audita la separación y las referencias sin modificar etiquetas ni modelos."""
import json
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

RAIZ = Path(__file__).resolve().parents[1]


def normalizar_texto(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def auditar(datos):
    reseñas = pd.read_csv(datos / "reseñas.csv")
    ids = pd.read_csv(datos / "test_ids.csv")["reseña_id"].astype(str)
    pred = pd.read_csv(datos / "predicciones_llm.csv")
    oro = pd.read_csv(datos / "set_oro.csv")
    if reseñas["reseña_id"].duplicated().any() or ids.duplicated().any():
        raise ValueError("Hay identificadores duplicados")
    if reseñas[["texto", "sentimiento"]].isna().any().any():
        raise ValueError("Hay reseñas incompletas")
    if not set(ids) <= set(reseñas["reseña_id"]):
        raise ValueError("Hay IDs de prueba inexistentes")
    _, test = train_test_split(reseñas, test_size=.25, stratify=reseñas["sentimiento"], random_state=42)
    if set(test["reseña_id"]) != set(ids):
        raise ValueError("Los IDs no coinciden con la división de entrenamiento")
    en_test = reseñas["reseña_id"].isin(ids)
    textos_train = set(reseñas.loc[~en_test, "texto"].map(normalizar_texto))
    repetidas = reseñas.loc[en_test, "texto"].map(normalizar_texto).isin(textos_train)
    ids_repetidos = set(reseñas.loc[en_test].loc[repetidas, "reseña_id"])
    p = pred.loc[pred["fuente"].eq("test"), ["reseña_id", "sentimiento_llm"]]
    if p["reseña_id"].duplicated().any():
        raise ValueError("Hay predicciones duplicadas")
    m = p.merge(reseñas[["reseña_id", "sentimiento"]], on="reseña_id", validate="one_to_one")
    if len(m) != len(p):
        raise ValueError("Hay predicciones sin referencia")
    justo = m[m["reseña_id"].isin(ids)]
    valido = {"positiva", "negativa", "neutra"}
    return {
        "reseñas": len(reseñas), "test": len(ids),
        "textos_test_presentes_en_train": len(ids_repetidos),
        "muestra_llm": len(m), "aciertos_llm": int(m["sentimiento"].eq(m["sentimiento_llm"]).sum()),
        "neutras_llm": int(m["sentimiento_llm"].eq("neutra").sum()),
        "test_justo_n": len(justo),
        "test_justo_aciertos_llm": int(justo["sentimiento"].eq(justo["sentimiento_llm"]).sum()),
        "test_justo_textos_presentes_en_train": int(justo["reseña_id"].isin(ids_repetidos).sum()),
        "oro_n": len(oro),
        "oro_ids_en_test": int(oro["reseña_id"].isin(ids).sum()),
        "oro_etiquetas_validas": {c: int(oro[c].isin(valido).sum()) for c in
                                 ["etiqueta_A", "etiqueta_B", "etiqueta_C", "etiqueta_final"]},
        "nota": "Referencia Steam binaria. El test justo excluye IDs de entrenamiento; puede contener textos repetidos.",
    }


if __name__ == "__main__":
    resultado = auditar(RAIZ / "datos")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
