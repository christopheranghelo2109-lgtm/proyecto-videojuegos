#!/usr/bin/env python
"""Entrena y persiste los modelos clásicos de Persona B.

El script usa una única división estratificada para comparar LogisticRegression
con MLPClassifier sobre el mismo conjunto de prueba. El vectorizador se ajusta
únicamente con entrenamiento para evitar fuga de información.
"""

from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
MODELOS = RAIZ / "modelos"
RANDOM_STATE = 42
ETIQUETAS = ["negativa", "neutra", "positiva"]


def main() -> None:
    """Entrena los dos modelos y guarda artefactos y métricas reproducibles."""
    MODELOS.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATOS / "reseñas.csv", encoding="utf-8")
    requeridas = {"reseña_id", "texto", "sentimiento"}
    if not requeridas <= set(df.columns):
        raise ValueError("Faltan columnas de entrenamiento")
    if df[list(requeridas)].isna().any().any() or df["reseña_id"].duplicated().any():
        raise ValueError("Hay reseñas incompletas o identificadores duplicados")
    if not df["sentimiento"].isin(["positiva", "negativa", "neutra"]).all():
        raise ValueError("Hay etiquetas de sentimiento desconocidas")
    textos = df["texto"].astype(str)
    etiquetas = df["sentimiento"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        textos,
        etiquetas,
        test_size=0.25,
        stratify=etiquetas,
        random_state=RANDOM_STATE,
    )
    # El split por ID puede compartir textos entre entrenamiento y prueba.
    normalizar = lambda s: re.sub(r"\s+", " ", s.strip().lower())
    textos_train = set(X_train.map(normalizar))
    compartidos = int(X_test.map(normalizar).isin(textos_train).sum())
    if compartidos:
        warnings.warn(f"{compartidos} textos de prueba también aparecen en entrenamiento. "
                      "Las métricas no son independientes por texto.", UserWarning)

    vectorizador = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        min_df=2,
        max_features=20_000,
        sublinear_tf=True,
    )
    X_train_tfidf = vectorizador.fit_transform(X_train)
    X_test_tfidf = vectorizador.transform(X_test)

    logreg = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=RANDOM_STATE,
        solver="lbfgs",
    )
    logreg.fit(X_train_tfidf, y_train)

    mlp = MLPClassifier(
        hidden_layer_sizes=(64,),
        activation="relu",
        solver="adam",
        alpha=1e-4,
        batch_size=64,
        learning_rate_init=1e-3,
        max_iter=60,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=8,
        random_state=RANDOM_STATE,
        verbose=False,
    )
    mlp.fit(X_train_tfidf, y_train)

    joblib.dump(vectorizador, MODELOS / "tfidf_vectorizador.joblib", compress=3)
    joblib.dump(logreg, MODELOS / "logistic_regression.joblib", compress=3)
    joblib.dump(mlp, MODELOS / "mlp_classifier.joblib", compress=3)

    metricas = {
        "random_state": RANDOM_STATE,
        "test_size": 0.25,
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "textos_test_presentes_en_train": compartidos,
        "vectorizador": {
            "ngram_range": [1, 2],
            "min_df": 2,
            "max_features": 20_000,
            "n_features_efectivas": int(len(vectorizador.vocabulary_)),
        },
        "logistic_regression": {
            "parametros": {
                "class_weight": "balanced",
                "max_iter": 1000,
                "solver": "lbfgs",
            },
            "accuracy": float(accuracy_score(y_test, logreg.predict(X_test_tfidf))),
            "classification_report": classification_report(
                y_test, logreg.predict(X_test_tfidf), labels=ETIQUETAS, output_dict=True, zero_division=0
            ),
            "confusion_matrix": confusion_matrix(y_test, logreg.predict(X_test_tfidf), labels=ETIQUETAS).tolist(),
            "clases": ETIQUETAS,
        },
        "mlp": {
            "parametros": {
                "hidden_layer_sizes": [64],
                "max_iter": 60,
                "early_stopping": True,
                "validation_fraction": 0.1,
                "n_iter_no_change": 8,
                "random_state": RANDOM_STATE,
            },
            "n_iter_": int(mlp.n_iter_),
            "parada_antes_del_maximo": bool(mlp.n_iter_ < mlp.max_iter),
            "accuracy": float(accuracy_score(y_test, mlp.predict(X_test_tfidf))),
            "classification_report": classification_report(
                y_test, mlp.predict(X_test_tfidf), labels=ETIQUETAS, output_dict=True, zero_division=0
            ),
            "confusion_matrix": confusion_matrix(y_test, mlp.predict(X_test_tfidf), labels=ETIQUETAS).tolist(),
            "clases": ETIQUETAS,
        },
    }
    (MODELOS / "metricas_clasicos.json").write_text(
        json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v.get("accuracy") for k, v in metricas.items() if isinstance(v, dict)}, ensure_ascii=False))
    print(f"Artefactos guardados en {MODELOS}")


if __name__ == "__main__":
    main()

