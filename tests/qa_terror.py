"""Regresión local de etiquetas de terror y restricciones. Sin llamadas a Gemini."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.asesor_validado import cargar_catalogo, interpretar, filtrar


class PruebasTerror(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = cargar_catalogo()

    def resultados(self, pedido):
        return filtrar(self.catalogo, interpretar(pedido, self.catalogo))

    def test_terror_tiene_coincidencias(self):
        titulos = {j['titulo'] for j in self.resultados('Juegos de terror')}
        self.assertIn('Dead by Daylight', titulos)
        self.assertIn('Doki Doki Literature Club', titulos)
        self.assertNotIn('Euro Truck Simulator 2', titulos)

    def test_alias_ingles(self):
        titulos = lambda q: {j['titulo'] for j in self.resultados(q)}
        self.assertTrue(titulos('terror'))
        self.assertEqual(titulos('horror'), titulos('terror'))

    def test_restricciones_combinadas(self):
        juegos = self.resultados('terror en PC para 8 años')
        self.assertEqual(juegos, [])  # edad desconocida no implica aptitud
        juegos = self.resultados('terror en PC')
        self.assertTrue(juegos)
        for j in juegos:
            self.assertTrue(set(j['plataforma'].split(';')) & {'Windows', 'Mac', 'Linux'})

    def test_otros_generos_y_negacion(self):
        juegos = self.resultados('aventura en PC')
        self.assertTrue(juegos)
        self.assertTrue(all('Aventura' in j['genero'].split(';') for j in juegos))
        juegos = self.resultados('PC sin terror')
        self.assertTrue(juegos)
        self.assertTrue(all('Terror' not in j['genero'].split(';') for j in juegos))


if __name__ == '__main__':
    unittest.main()
