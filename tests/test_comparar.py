import unittest

import numpy as np
import pandas as pd

from src.auditoria.comparar import comparar_datasets

COLUMNAS = ["Fila", "Columna", "Valor A", "Valor B"]


def crear_df():
    return pd.DataFrame({
        "Inscritos": [300, 250, 200],
        "Votos Válidos": [100, 80, 60],
        "Circunscripción": [np.nan, "C1", np.nan],
    })


class TestCompararDatasets(unittest.TestCase):

    def test_iguales_devuelve_tabla_vacia_con_columnas(self):
        r = comparar_datasets(crear_df(), crear_df())
        self.assertTrue(r.empty)
        self.assertEqual(list(r.columns), COLUMNAS)

    def test_detecta_celdas_distintas(self):
        a = crear_df()
        b = crear_df()
        b.at[1, "Votos Válidos"] = 85
        b.at[2, "Inscritos"] = 210
        r = comparar_datasets(a, b)
        self.assertEqual(len(r), 2)
        self.assertEqual(list(r["Fila"]), [1, 2])
        self.assertEqual(list(r["Columna"]), ["Votos Válidos", "Inscritos"])
        self.assertEqual(list(r["Valor A"]), [80, 200])
        self.assertEqual(list(r["Valor B"]), [85, 210])

    def test_dos_nan_son_iguales(self):
        r = comparar_datasets(crear_df(), crear_df())
        self.assertTrue(r.empty)

    def test_nan_contra_valor_es_diferencia(self):
        a = crear_df()
        b = crear_df()
        b.at[0, "Circunscripción"] = "C9"
        r = comparar_datasets(a, b)
        self.assertEqual(len(r), 1)
        self.assertEqual(r.iloc[0]["Columna"], "Circunscripción")

    def test_distinto_numero_de_filas_falla(self):
        with self.assertRaises(ValueError):
            comparar_datasets(crear_df(), crear_df().iloc[:2])

    def test_distintas_columnas_falla(self):
        with self.assertRaises(ValueError):
            comparar_datasets(crear_df(), crear_df().drop(columns="Inscritos"))

    def test_conserva_etiquetas_del_indice(self):
        a = crear_df()
        b = crear_df()
        a.index = b.index = [10, 20, 30]
        b.at[20, "Inscritos"] = 999
        r = comparar_datasets(a, b)
        self.assertEqual(list(r["Fila"]), [20])

    def test_no_modifica_las_entradas(self):
        a = crear_df()
        b = crear_df()
        b.at[1, "Votos Válidos"] = 85
        ca, cb = a.copy(), b.copy()
        comparar_datasets(a, b)
        pd.testing.assert_frame_equal(a, ca)
        pd.testing.assert_frame_equal(b, cb)


if __name__ == "__main__":
    unittest.main()