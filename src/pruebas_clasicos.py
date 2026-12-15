"""Pruebas básicas del contrato de src.clasicos.

Se ejecutan desde la raíz con:
    .venv/Scripts/python.exe -m unittest src/pruebas_clasicos.py -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import src.clasicos as clasicos


class PruebasClasicos(unittest.TestCase):
    def test_texto_vacio_falla_con_mensaje_claro(self):
        with self.assertRaisesRegex(ValueError, "cadena no vacía"):
            clasicos.predecir_clasicos("")

    def test_faltan_artefactos_falla_con_rutas(self):
        with tempfile.TemporaryDirectory() as temporal:
            with patch.object(clasicos, "MODELOS", Path(temporal)):
                clasicos._vectorizador = None
                with self.assertRaisesRegex(RuntimeError, "Faltan artefactos"):
                    clasicos._cargar_clasicos()
        clasicos._vectorizador = None
        clasicos._logreg = None
        clasicos._mlp = None

    @unittest.skipUnless(
        all(
            (clasicos.MODELOS / nombre).is_file()
            for nombre in (
                "tfidf_vectorizador.joblib",
                "logistic_regression.joblib",
                "mlp_classifier.joblib",
            )
        ),
        "requiere artefactos entrenados",
    )
    def test_texto_normal_devuelve_contrato(self):
        resultado = clasicos.predecir_clasicos("Este juego es muy divertido y recomendable")
        self.assertEqual(set(resultado), {"tfidf", "mlp", "transformer"})
        self.assertTrue(set(resultado.values()) <= {"positiva", "negativa", "neutra"})


if __name__ == "__main__":
    unittest.main()
