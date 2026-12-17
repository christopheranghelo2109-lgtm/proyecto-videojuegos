"""Regresión de correcciones de A y B, sin llamadas externas."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import analista, perfiles, clasicos


def ficha():
    return dict(sentimiento="negativa", aspectos=[], quejas=["rendimiento"],
                tipo_jugador="no_claro", urgente=False, resumen="El juego no abre")


class CorreccionesAB(unittest.TestCase):
    def test_booleano_y_contrato(self):
        self.assertFalse(analista.validar(ficha())["urgente"])
        for valor in ["false", "true", 0, None]:
            with self.assertRaises(ValueError):
                analista.validar(dict(ficha(), urgente=valor))
        with self.assertRaises(ValueError):
            analista.validar(dict(ficha(), quejas="rendimiento"))

    def test_cache_corrupta_conservada(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "cache.json"
            ruta.write_text("{", encoding="utf8")
            with patch.object(analista, "RUTA_CACHE", str(ruta)), patch.object(analista, "cache", {"x": ficha()}):
                self.assertEqual(analista._cargar_cache(), {})
                analista.guardar_cache()
            self.assertEqual(json.loads(ruta.read_text(encoding="utf8"))["x"], ficha())
            self.assertEqual(len(list(Path(d).glob("cache.json.corrupt-*"))), 1)

    def test_lotes_orden_limite_y_vacios(self):
        llamadas = []
        def bloque(xs):
            llamadas.append(len(xs))
            for x in xs:
                if x:
                    analista.cache[x] = ficha()
        with patch.object(analista, "cache", {}), patch.object(analista, "_analizar_bloque", side_effect=bloque):
            salida = analista.analizar_lote(iter([str(i) for i in range(51)] + ["", None, "0"]))
        self.assertEqual(llamadas, [25, 25, 4])
        self.assertEqual(salida[0], salida[-1])
        self.assertIsNone(salida[-2])
        self.assertIsNone(salida[-3])

    def test_cache_invalida_no_es_resultado(self):
        with (patch.object(analista, "cache", {"x": {"urgente": "false"}}),
              patch.object(analista, "_analizar_bloque")):
            self.assertIsNone(analista.analizar_lote(["x"])[0])

    def test_precio_desconocido_y_perfiles(self):
        juegos = pd.DataFrame([dict(juego_id="j", precio=None, edad_minima=0, multijugador="false")])
        reseñas = pd.DataFrame([dict(juego_id="j", usuario_id="u")])
        with patch.object(perfiles, "juegos", None), patch.object(perfiles, "analizadas", None):
            perfiles.cargar(juegos, reseñas)
            self.assertTrue(pd.isna(perfiles.juegos.iloc[0]["precio"]))
            self.assertFalse(perfiles.juegos.iloc[0]["multijugador"])
        self.assertEqual(perfiles._top(pd.Series([" precio ; precio", "otro; historia"])), ["precio", "historia"])

    def test_estrellas(self):
        self.assertEqual([clasicos._estrella_a_sentimiento(i) for i in range(1, 6)],
                         ["negativa", "negativa", "neutra", "positiva", "positiva"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
