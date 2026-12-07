import unittest

import pandas as pd

from src.auditoria.comparar import CLAVE_MESA, comparar_por_clave

COLUMNAS_DIFERENCIAS = CLAVE_MESA + ["Columna", "Valor A", "Valor B"]


def tabla(filas):
    return pd.DataFrame(
        filas,
        columns=["Código Mesa", "Elección", "Votos Válidos", "Nulos"],
    )


class TestCompararPorClave(unittest.TestCase):

    def test_iguales_devuelve_tres_tablas_vacias_con_columnas(self):
        a = tabla([[1, "P", 100, 5], [2, "P", 90, 3]])
        b = a.copy()

        diferencias, solo_a, solo_b = comparar_por_clave(a, b)

        self.assertTrue(diferencias.empty)
        self.assertTrue(solo_a.empty)
        self.assertTrue(solo_b.empty)
        self.assertEqual(list(diferencias.columns), COLUMNAS_DIFERENCIAS)
        self.assertEqual(list(solo_a.columns), CLAVE_MESA)
        self.assertEqual(list(solo_b.columns), CLAVE_MESA)

    def test_detecta_diferencias_aunque_cambie_el_orden(self):
        a = tabla([[1, "P", 100, 5], [2, "P", 90, 3], [3, "P", 80, 1]])
        b = a.iloc[::-1].reset_index(drop=True)
        b.loc[b["Código Mesa"] == 2, "Votos Válidos"] = 95

        diferencias, solo_a, solo_b = comparar_por_clave(a, b)

        self.assertEqual(len(diferencias), 1)
        fila = diferencias.iloc[0]
        self.assertEqual(fila["Código Mesa"], 2)
        self.assertEqual(fila["Elección"], "P")
        self.assertEqual(fila["Columna"], "Votos Válidos")
        self.assertEqual(fila["Valor A"], 90)
        self.assertEqual(fila["Valor B"], 95)
        self.assertTrue(solo_a.empty)
        self.assertTrue(solo_b.empty)

    def test_mesas_solo_en_un_conjunto(self):
        a = tabla([[1, "P", 100, 5], [2, "P", 90, 3]])
        b = tabla([[2, "P", 90, 3], [2, "D", 70, 2]])

        diferencias, solo_a, solo_b = comparar_por_clave(a, b)

        self.assertTrue(diferencias.empty)
        self.assertEqual(solo_a.values.tolist(), [[1, "P"]])
        self.assertEqual(solo_b.values.tolist(), [[2, "D"]])
        self.assertEqual(list(solo_a.columns), CLAVE_MESA)
        self.assertEqual(list(solo_b.columns), CLAVE_MESA)

    def test_clave_duplicada_en_a_falla(self):
        a = tabla([[1, "P", 100, 5], [1, "P", 101, 5]])
        b = tabla([[1, "P", 100, 5]])

        with self.assertRaises(ValueError):
            comparar_por_clave(a, b)

    def test_clave_duplicada_en_b_falla(self):
        a = tabla([[1, "P", 100, 5]])
        b = tabla([[1, "P", 100, 5], [1, "P", 101, 5]])

        with self.assertRaises(ValueError):
            comparar_por_clave(a, b)

    def test_falta_columna_clave_falla(self):
        a = tabla([[1, "P", 100, 5]])
        b = tabla([[1, "P", 100, 5]])

        with self.assertRaises(ValueError):
            comparar_por_clave(a.drop(columns="Elección"), b)

        with self.assertRaises(ValueError):
            comparar_por_clave(a, b.drop(columns="Código Mesa"))

    def test_dos_nan_son_iguales(self):
        a = tabla([[1, "P", None, 5], [2, "P", None, 3]])
        b = tabla([[1, "P", None, 5], [2, "P", 7, 3]])

        diferencias, _, _ = comparar_por_clave(a, b)

        self.assertEqual(len(diferencias), 1)
        fila = diferencias.iloc[0]
        self.assertEqual(fila["Código Mesa"], 2)
        self.assertEqual(fila["Columna"], "Votos Válidos")
        self.assertTrue(pd.isna(fila["Valor A"]))
        self.assertEqual(fila["Valor B"], 7)

    def test_ignora_columnas_que_no_estan_en_ambos(self):
        a = tabla([[1, "P", 100, 5]])
        a["Extra"] = 1
        b = tabla([[1, "P", 100, 6]])
        b["Otra"] = 2

        diferencias, _, _ = comparar_por_clave(a, b)

        self.assertEqual(diferencias["Columna"].tolist(), ["Nulos"])
        self.assertEqual(diferencias.iloc[0]["Valor A"], 5)
        self.assertEqual(diferencias.iloc[0]["Valor B"], 6)

    def test_no_modifica_las_entradas(self):
        a = tabla([[1, "P", 100, 5], [2, "P", 90, 3]])
        b = tabla([[2, "P", 91, 3], [3, "P", 80, 1]])
        a_antes = a.copy()
        b_antes = b.copy()

        comparar_por_clave(a, b)

        pd.testing.assert_frame_equal(a, a_antes)
        pd.testing.assert_frame_equal(b, b_antes)


if __name__ == "__main__":
    unittest.main()