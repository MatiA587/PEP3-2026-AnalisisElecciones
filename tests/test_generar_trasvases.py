import unittest
import pandas as pd

from src.simulacion.generar_anomalias import (
    generar_trasvases,
    inyectar_trasvases,
    PARTIDOS,
)


def crear_df(cantidad=100, validos=100):
    filas = []
    for i in range(cantidad):
        fila = {p: 0 for p in PARTIDOS}
        fila["CC"] = validos * 4 // 10
        fila["MAS - IPSP"] = validos - fila["CC"]
        fila.update({
            "Código Mesa": 1000 + i,
            "Elección": "Presidente",
            "Municipio": "M1",
            "Inscritos": 1000,
            "Votos Válidos": validos,
            "Blancos": 5,
            "Nulos": 5,
        })
        filas.append(fila)
    return pd.DataFrame(filas)


class TestGenerarTrasvases(unittest.TestCase):

    def test_devuelve_la_cantidad_pedida_con_sus_columnas(self):
        t = generar_trasvases(crear_df(), list(range(100)), 10, 0.2, 0.5, 42)
        self.assertEqual(len(t), 10)
        self.assertEqual(list(t.columns),
                         ["Fila", "Origen", "Destino", "Votos"])
        self.assertEqual(t["Fila"].nunique(), 10)

    def test_origen_es_el_partido_con_mas_votos(self):
        t = generar_trasvases(crear_df(), list(range(100)), 10, 0.2, 0.5, 42)
        self.assertEqual(set(t["Origen"]), {"MAS - IPSP"})
        self.assertNotIn("MAS - IPSP", set(t["Destino"]))

    def test_votos_dentro_de_la_fraccion_y_al_menos_uno(self):
        t = generar_trasvases(crear_df(), list(range(100)), 50, 0.2, 0.5, 42)
        origen = 60
        self.assertTrue((t["Votos"] >= 1).all())
        self.assertTrue((t["Votos"] >= int(origen * 0.2)).all())
        self.assertTrue((t["Votos"] <= int(origen * 0.5) + 1).all())

    def test_es_aplicable_con_inyectar_trasvases(self):
        df = crear_df()
        t = generar_trasvases(df, list(range(100)), 20, 0.2, 0.5, 42)
        nuevo, registro = inyectar_trasvases(df, t)
        self.assertEqual(len(registro), 40)
        self.assertTrue(
            (nuevo[PARTIDOS].sum(axis=1) == df[PARTIDOS].sum(axis=1)).all()
        )

    def test_excluye_actas_con_pocos_votos_validos(self):
        df = crear_df(10, validos=10)
        with self.assertRaises(ValueError):
            generar_trasvases(df, list(range(10)), 1, 0.2, 0.5, 42)

    def test_rechaza_pedir_mas_de_las_elegibles(self):
        with self.assertRaises(ValueError):
            generar_trasvases(crear_df(5), list(range(5)), 6, 0.2, 0.5, 42)

    def test_rechaza_fracciones_invalidas(self):
        for fmin, fmax in [(0, 0.5), (0.6, 0.5), (0.2, 1.1)]:
            with self.subTest(fmin=fmin, fmax=fmax):
                with self.assertRaises(ValueError):
                    generar_trasvases(
                        crear_df(), list(range(100)), 5, fmin, fmax, 42
                    )

    def test_reproducible_y_semilla_distinta_cambia(self):
        df = crear_df()
        filas = list(range(100))
        a = generar_trasvases(df, filas, 10, 0.2, 0.5, 42)
        b = generar_trasvases(df, filas, 10, 0.2, 0.5, 42)
        c = generar_trasvases(df, filas, 10, 0.2, 0.5, 7)
        pd.testing.assert_frame_equal(a, b)
        self.assertFalse(a.equals(c))

    def test_cantidad_cero_y_no_modifica_df(self):
        df = crear_df()
        copia = df.copy()
        t = generar_trasvases(df, list(range(100)), 0, 0.2, 0.5, 42)
        self.assertTrue(t.empty)
        self.assertEqual(list(t.columns),
                         ["Fila", "Origen", "Destino", "Votos"])
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()