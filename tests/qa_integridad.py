"""Pruebas aisladas de la interfaz y de datos. No consume cuota de Gemini."""
import csv
import json
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import app


class Integridad(unittest.TestCase):
    def test_panel_datos_reales(self):
        resumen, juegos, urgentes = app.cargar_panel()
        self.assertIn("320", resumen)
        self.assertEqual(len(juegos), 40)
        self.assertEqual(len(urgentes), 15)

    def test_panel_archivos_invalidos(self):
        cab = "reseña_id,juego_id,sentimiento,urgente,quejas,resumen\n"
        casos = ["", "otra,columna\n1,2\n", cab,
                 cab+"r1,j1,negativa,true,precio,resumen\nr1,j1,positiva,false,,otro\n",
                 cab+"r1,j1,negativa\n", cab+"r1,j1,negativa,no,,resumen\n",
                 cab+'r1,j1,negativa,true,,"sin cierre\n']
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "prueba.csv"
            for contenido in casos:
                with self.subTest(contenido=contenido):
                    ruta.write_text(contenido, encoding="utf-8")
                    with patch.object(app, "RUTA_RESEÑAS_ANALIZADAS", ruta):
                        resumen, juegos, urgentes = app.cargar_panel()
                    self.assertIn("validar", resumen)
                    self.assertEqual((juegos, urgentes), ([], []))

    def test_panel_unicode_y_espacios(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "prueba.csv"
            ruta.write_text("reseña_id,juego_id,sentimiento,urgente,quejas,resumen\n"
                            "r1,j_001,negativa, True ,precio,¡Falló!\n", encoding="utf-8-sig")
            with patch.object(app, "RUTA_RESEÑAS_ANALIZADAS", ruta):
                resumen, _, urgentes = app.cargar_panel()
            self.assertEqual(len(urgentes), 1)

    def test_panel_concurrente(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            salidas = list(pool.map(lambda _: app.cargar_panel()[0], range(12)))
        self.assertEqual(len(set(salidas)), 1)

    def test_entradas_laboratorio(self):
        self.assertEqual(app.ejecutar_laboratorio("  ")[0][0], "Entrada")
        self.assertEqual(app.ejecutar_laboratorio("x"*10001)[0][0], "Entrada")

    def test_catalogo_corrupto(self):
        from src.asesor_validado import cargar_catalogo
        cab = "juego_id,titulo,genero,plataforma,precio,edad_minima,multijugador\n"
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "juegos.csv"
            for fila in ["j1,Juego,Rol,Windows,,0,true\n",
                         "j1,Juego,Rol,Windows,NaN,0,true\n",
                         "j1,Juego,Rol,Windows,1,-1,true\n",
                         "j1,Juego,Rol,Windows,1,0,quizá\n",
                         "j1,Juego,Rol,Windows,1,0,true\nj1,Otro,Rol,Windows,2,0,false\n"]:
                with self.subTest(fila=fila):
                    ruta.write_text(cab+fila, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        cargar_catalogo(ruta)

    def test_modelo_ids_no_confiables(self):
        from src import analista
        fake_types = SimpleNamespace(GenerateContentConfig=lambda **kw: kw)
        for respuesta in ['{"ids":["inexistente"]}', "no es json", '{"ids":null}', '{"ids":["j_001","j_001"]}']:
            with self.subTest(respuesta=respuesta):
                modelo = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: SimpleNamespace(text=respuesta)))
                with patch.object(analista, "types", fake_types), patch.object(analista, "cliente", return_value=modelo):
                    salida = app.recomendar("algo gratis en PC")
                self.assertTrue(all(r["juego_id"] != "inexistente" for r in salida))
                self.assertTrue(all(r["juego_id"] != "j_001" for r in salida))

    def test_titulos_y_negaciones_vecinas(self):
        from src.asesor_validado import interpretar, cargar_catalogo, filtrar
        cat = cargar_catalogo()
        for pedido, prohibido in [("no quiero acción, para PC", "Acción"),
                                  ("no quiero terror, para PC", "Terror")]:
            f = interpretar(pedido, cat)
            self.assertIn(prohibido, f["excl_gen"])
            self.assertTrue(all(prohibido not in j["genero"].split(";") for j in filtrar(cat, f)))
        f = interpretar("juego llamado Portal 2 para PC", cat)
        self.assertEqual([j["titulo"] for j in filtrar(cat, f)], ["Portal 2"])

    def test_negacion_compuesta(self):
        from src.asesor_validado import interpretar, cargar_catalogo
        cat = cargar_catalogo()
        for pedido in ["no quiero juegos de acción con multijugador", "sin terror con cooperativo"]:
            with self.assertRaises(ValueError):
                interpretar(pedido, cat)
        f = interpretar("sin terror y con multijugador", cat)
        self.assertEqual(f["excl_gen"], {"Terror"})
        self.assertTrue(f["multi"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
