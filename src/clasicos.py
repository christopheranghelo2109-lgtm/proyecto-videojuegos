"""Wrapper estable para las predicciones de los modelos de Persona B."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Any

import joblib

RAIZ = Path(__file__).resolve().parents[1]
MODELOS = RAIZ / "modelos"
MODELO_TRANSFORMER = "nlptown/bert-base-multilingual-uncased-sentiment"
_ETIQUETAS = {"positiva", "negativa", "neutra"}
_vectorizador: Any = None
_logreg: Any = None
_mlp: Any = None
_transformer: Any = None
_lock = Lock()


def _cargar_clasicos() -> None:
    """Carga los artefactos clásicos una sola vez y valida su existencia."""
    global _vectorizador, _logreg, _mlp
    if _vectorizador is not None:
        return
    rutas = {
        "vectorizador": MODELOS / "tfidf_vectorizador.joblib",
        "logreg": MODELOS / "logistic_regression.joblib",
        "mlp": MODELOS / "mlp_classifier.joblib",
    }
    faltantes = [str(ruta) for ruta in rutas.values() if not ruta.is_file()]
    if faltantes:
        raise RuntimeError(
            "Faltan artefactos de modelos clásicos: " + ", ".join(faltantes)
            + ". Ejecuta src/entrenar_modelos.py."
        )
    try:
        _vectorizador = joblib.load(rutas["vectorizador"])
        _logreg = joblib.load(rutas["logreg"])
        _mlp = joblib.load(rutas["mlp"])
    except Exception as exc:
        _vectorizador = _logreg = _mlp = None
        raise RuntimeError(f"No se pudieron cargar los artefactos clásicos: {exc}") from exc


def _cargar_transformer():
    """Carga perezosamente el pipeline multilingüe requerido por el contrato."""
    global _transformer
    if _transformer is not None:
        return _transformer
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Falta transformers/torch para el modelo transformer. "
            "Instala las dependencias y vuelve a intentarlo."
        ) from exc
    try:
        _transformer = pipeline("sentiment-analysis", model=MODELO_TRANSFORMER)
    except Exception as exc:
        raise RuntimeError(
            f"No se pudo cargar {MODELO_TRANSFORMER}; comprueba conexión y caché local: {exc}"
        ) from exc
    return _transformer


def _estrella_a_sentimiento(estrella: int) -> str:
    """Convierte estrellas 1-5 a las tres etiquetas del proyecto."""
    if estrella <= 2:
        return "negativa"
    if estrella == 3:
        return "neutra"
    return "positiva"


def predecir_clasicos(texto: str) -> dict:
    """Devuelve las predicciones de TF-IDF, MLP y transformer."""
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("El texto debe ser una cadena no vacía.")
    with _lock:
        _cargar_clasicos()
        X = _vectorizador.transform([texto])
        tfidf = str(_logreg.predict(X)[0])
        mlp = str(_mlp.predict(X)[0])
        try:
            resultado_transformer = _cargar_transformer()(texto, truncation=True)[0]
            etiqueta = resultado_transformer.get("label", "")
            estrellas = int(str(etiqueta).split()[0])
            if not 1 <= estrellas <= 5:
                raise ValueError("Número de estrellas inválido")
            transformer = _estrella_a_sentimiento(estrellas)
        except (RuntimeError, ValueError, IndexError, OSError):
            transformer = "no disponible"
        salida = {
            "tfidf": tfidf,
            "mlp": mlp,
            "transformer": transformer,
        }
    if not set(salida.values()) <= (_ETIQUETAS | {"no disponible"}):
        raise RuntimeError(f"Predicción inválida: {salida}")
    return salida

