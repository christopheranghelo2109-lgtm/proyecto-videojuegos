"""Pruebas básicas de src.set_oro_util (sin modificar datos/set_oro.csv real).

Se ejecutan desde la raíz con:
    .venv/Scripts/python.exe -m unittest src/pruebas_set_oro.py -v
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src import set_oro_util as util


class PruebasSetOro(unittest.TestCase):
    def test_voto_mayoria(self):
        self.assertEqual(util.voto_mayoria("positiva", "positiva", "positiva"), ("positiva", "unanimidad"))
        self.assertEqual(util.voto_mayoria("positiva", "positiva", "negativa"), ("positiva", "mayoria"))
        self.assertEqual(util.voto_mayoria("positiva", "negativa", "neutra"), (None, "empate"))
        self.assertEqual(util.voto_mayoria("positiva", "", "positiva"), (None, "incompleto"))
        self.assertEqual(util.voto_mayoria(" Positiva ", "POSITIVA", "positiva"), ("positiva", "unanimidad"))
        with self.assertRaises(ValueError):
            util.voto_mayoria("excelente", "positiva", "positiva")

    def test_etiquetar_solo_cambia_etiqueta_B(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "set_oro.csv"
            shutil.copy(util.RUTA_SET_ORO, ruta)
            df = util.leer_set_oro(ruta)
            # En la copia temporal simulamos votos de A y C ya puestos para probar
            df.loc[0, "etiqueta_A"] = "positiva"
            df.loc[0, "etiqueta_C"] = "positiva"
            df.loc[1, "etiqueta_A"] = "negativa"
            df.loc[1, "etiqueta_C"] = "positiva"
            util._guardar_atomico(df, ruta)

            res = util.escribir_etiqueta_B(ruta, df.loc[0, "reseña_id"], "positiva")
            self.assertEqual(res["nueva"], "positiva")
            df2 = util.leer_set_oro(ruta)
            self.assertEqual(df2.loc[0, "etiqueta_A"], "positiva")
            self.assertEqual(df2.loc[0, "etiqueta_C"], "positiva")
            self.assertEqual(df2.loc[0, "etiqueta_B"], "positiva")
            self.assertEqual(df2.loc[0, "etiqueta_final"], "")
            self.assertEqual(df2.loc[2, "etiqueta_B"], "")  # las demás filas siguen vacías

            with self.assertRaises(ValueError):
                util.escribir_etiqueta_B(ruta, df.loc[0, "reseña_id"], "negativa")
            util.escribir_etiqueta_B(ruta, df.loc[0, "reseña_id"], "negativa", forzar=True)
            self.assertEqual(util.leer_set_oro(ruta).loc[0, "etiqueta_B"], "negativa")
            with self.assertRaises(ValueError):
                util.escribir_etiqueta_B(ruta, "r_inexistente", "positiva")

    def test_mayoria_escribe_solo_filas_con_mayoria(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "set_oro.csv"
            shutil.copy(util.RUTA_SET_ORO, ruta)
            df = util.leer_set_oro(ruta)
            # fila 0: unanimidad positiva; fila 1: mayoría negativa (A y C); fila 2: empate 1-1-1; fila 3: incompleta
            df.loc[0, ["etiqueta_A", "etiqueta_B", "etiqueta_C"]] = ["positiva", "positiva", "positiva"]
            df.loc[1, ["etiqueta_A", "etiqueta_B", "etiqueta_C"]] = ["negativa", "negativa", "positiva"]
            df.loc[2, ["etiqueta_A", "etiqueta_B", "etiqueta_C"]] = ["positiva", "negativa", "neutra"]
            df.loc[3, ["etiqueta_A", "etiqueta_B", "etiqueta_C"]] = ["positiva", "positiva", ""]
            util._guardar_atomico(df, ruta)

            res = util.calcular_mayoria(ruta, escribir=False)
            self.assertFalse(res["escrito"])
            self.assertEqual(util.leer_set_oro(ruta).loc[0, "etiqueta_final"], "")
            self.assertEqual(res["unanimidad_3_de_3"], 1)
            self.assertEqual(res["mayoria_2_de_3"], 1)
            self.assertEqual(res["empate_1_1_1"], 1)
            self.assertEqual(res["incompletas"], 27)  # 30 total - 1 unanimidad - 1 mayoría - 1 empate
            self.assertEqual(res["con_etiqueta_final"], 2)

            res = util.calcular_mayoria(ruta, escribir=True)
            df2 = util.leer_set_oro(ruta)
            self.assertEqual(df2.loc[0, "etiqueta_final"], "positiva")
            self.assertEqual(df2.loc[1, "etiqueta_final"], "negativa")
            self.assertEqual(df2.loc[2, "etiqueta_final"], "")
            self.assertEqual(df2.loc[3, "etiqueta_final"], "")
            self.assertEqual(df2.loc[2, "etiqueta_B"], "negativa")  # no toca votos individuales
            self.assertEqual(res["acuerdo_mayoria_pct"], round(100 * 2 / 30, 1))


if __name__ == "__main__":
    unittest.main()
