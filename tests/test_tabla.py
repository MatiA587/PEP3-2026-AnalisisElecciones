import unittest

import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA
from src.interfaz.tabla import unir_alertas


def crear_alertas(datos):
    """datos: lista de (fila, regla, nivel)"""
    return pd.DataFrame(
        [
            {"Fila": f, "Código Mesa": 9000, "Elección": "Presidente",
             "Regla": r, "Nivel": n, "Detalle": "prueba"}
            for f, r, n in datos
        ],
        columns=COLUMNAS_ALERTA,
    )


class TestUnirAlertas(unittest.TestCase):

    def test_une_ambas_tablas(self):
        a = crear_alertas([(1, "Diferencia de suma", "Alto")])
        o = crear_alertas([(2, "Outlier estadístico", "Informativo")])
        r = unir_alertas(a, o)
        self.assertEqual(len(r), 2)
        self.assertEqual(list(r.columns), COLUMNAS_ALERTA)

    def test_ordena_por_gravedad_y_luego_por_fila(self):
        a = crear_alertas([
            (5, "Diferencia de suma", "Moderado"),
            (1, "Diferencia de suma", "Alto"),
        ])
        o = crear_alertas([
            (3, "Outlier estadístico", "Informativo"),
            (2, "Outlier estadístico", "Alto"),
        ])
        r = unir_alertas(a, o)
        self.assertEqual(list(r["Fila"]), [1, 2, 5, 3])

    def test_reinicia_el_indice(self):
        a = crear_alertas([(7, "Diferencia de suma", "Alto")])
        o = crear_alertas([(3, "Outlier estadístico", "Informativo")])
        r = unir_alertas(a, o)
        self.assertEqual(list(r.index), [0, 1])

    def test_una_vacia(self):
        a = crear_alertas([(1, "Diferencia de suma", "Alto")])
        o = crear_alertas([])
        r = unir_alertas(a, o)
        self.assertEqual(list(r["Fila"]), [1])
        r2 = unir_alertas(o, a)
        self.assertEqual(list(r2["Fila"]), [1])

    def test_ambas_vacias(self):
        r = unir_alertas(crear_alertas([]), crear_alertas([]))
        self.assertTrue(r.empty)
        self.assertEqual(list(r.columns), COLUMNAS_ALERTA)

    def test_una_acta_con_ambas_reglas_aparece_dos_veces(self):
        a = crear_alertas([(4, "Diferencia de suma", "Alto")])
        o = crear_alertas([(4, "Outlier estadístico", "Informativo")])
        r = unir_alertas(a, o)
        self.assertEqual(list(r["Fila"]), [4, 4])

    def test_no_modifica_las_entradas(self):
        a = crear_alertas([(1, "Diferencia de suma", "Alto")])
        o = crear_alertas([(2, "Outlier estadístico", "Informativo")])
        ca, co = a.copy(), o.copy()
        unir_alertas(a, o)
        pd.testing.assert_frame_equal(a, ca)
        pd.testing.assert_frame_equal(o, co)

    def test_une_tres_tablas(self):
        a = crear_alertas([(1, "Diferencia de suma", "Alto")])
        o = crear_alertas([(2, "Outlier estadístico", "Informativo")])
        c = crear_alertas([(3, "Valor negativo", "Alto")])
        r = unir_alertas(a, o, c)
        self.assertEqual(list(r["Fila"]), [1, 3, 2])
        self.assertEqual(list(r.columns), COLUMNAS_ALERTA)

    def test_una_sola_tabla(self):
        a = crear_alertas([
            (5, "Diferencia de suma", "Moderado"),
            (1, "Diferencia de suma", "Alto"),
        ])
        r = unir_alertas(a)
        self.assertEqual(list(r["Fila"]), [1, 5])

    def test_sin_tablas(self):
        r = unir_alertas()
        self.assertTrue(r.empty)
        self.assertEqual(list(r.columns), COLUMNAS_ALERTA)

    def test_tres_tablas_con_una_vacia(self):
        a = crear_alertas([(1, "Diferencia de suma", "Alto")])
        v = crear_alertas([])
        c = crear_alertas([(3, "Valor negativo", "Alto")])
        r = unir_alertas(a, v, c)
        self.assertEqual(list(r["Fila"]), [1, 3])


if __name__ == "__main__":
    unittest.main()