import unittest
import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA
from src.evaluacion.metricas import evaluar_deteccion


def crear_alertas(filas):
    """
    Tabla de alertas mínima: una alerta por cada fila indicada
    (una fila repetida genera varias alertas de la misma acta).
    """
    registros = [
        {
            "Fila": fila,
            "Código Mesa": 9000,
            "Elección": "Presidente y Vicepresidente",
            "Regla": "Diferencia de suma",
            "Nivel": "Informativo",
            "Detalle": "prueba",
        }
        for fila in filas
    ]
    return pd.DataFrame(registros, columns=COLUMNAS_ALERTA)


def crear_registro(filas):
    return pd.DataFrame({"Fila": list(filas)})


class TestEvaluarDeteccion(unittest.TestCase):

    def test_deteccion_perfecta(self):
        r = evaluar_deteccion(
            crear_alertas([0, 1]),
            crear_alertas([0, 1, 5, 6]),
            crear_registro([5, 6]),
            10,
        )
        self.assertEqual(r["Actas totales"], 10)
        self.assertEqual(r["Preexistentes excluidas"], 2)
        self.assertEqual(r["Actas evaluadas"], 8)
        self.assertEqual(r["Positivos"], 2)
        self.assertEqual(r["VP"], 2)
        self.assertEqual(r["FP"], 0)
        self.assertEqual(r["FN"], 0)
        self.assertEqual(r["VN"], 6)
        self.assertEqual(r["Precisión"], 1.0)
        self.assertEqual(r["Recall"], 1.0)

    def test_falso_negativo_baja_el_recall(self):
        r = evaluar_deteccion(
            crear_alertas([0, 1]),
            crear_alertas([0, 1, 5]),
            crear_registro([5, 6]),
            10,
        )
        self.assertEqual(r["VP"], 1)
        self.assertEqual(r["FN"], 1)
        self.assertEqual(r["FP"], 0)
        self.assertEqual(r["VN"], 6)
        self.assertEqual(r["Recall"], 0.5)
        self.assertEqual(r["Precisión"], 1.0)

    def test_falso_positivo_baja_la_precision(self):
        r = evaluar_deteccion(
            crear_alertas([0, 1]),
            crear_alertas([0, 1, 5, 6, 7]),
            crear_registro([5, 6]),
            10,
        )
        self.assertEqual(r["VP"], 2)
        self.assertEqual(r["FP"], 1)
        self.assertEqual(r["FN"], 0)
        self.assertEqual(r["VN"], 5)
        self.assertAlmostEqual(r["Precisión"], 2 / 3)
        self.assertEqual(r["Recall"], 1.0)

    def test_varias_alertas_de_una_acta_cuentan_una_vez(self):
        r = evaluar_deteccion(
            crear_alertas([]),
            crear_alertas([5, 5, 5, 7, 7]),
            crear_registro([5]),
            10,
        )
        self.assertEqual(r["VP"], 1)
        self.assertEqual(r["FP"], 1)
        self.assertEqual(r["FN"], 0)
        self.assertEqual(r["VN"], 8)

    def test_rechaza_acta_plantada_que_ya_tenia_alerta(self):
        with self.assertRaises(ValueError):
            evaluar_deteccion(
                crear_alertas([5]),
                crear_alertas([5]),
                crear_registro([5]),
                10,
            )

    def test_sin_plantadas_recall_no_esta_definido(self):
        r = evaluar_deteccion(
            crear_alertas([0]),
            crear_alertas([0]),
            crear_registro([]),
            10,
        )
        self.assertEqual(r["Positivos"], 0)
        self.assertIsNone(r["Recall"])
        self.assertIsNone(r["Precisión"])
        self.assertEqual(r["VN"], 9)

    def test_todo_vacio(self):
        r = evaluar_deteccion(
            crear_alertas([]),
            crear_alertas([]),
            crear_registro([]),
            10,
        )
        self.assertEqual(r["Actas evaluadas"], 10)
        self.assertEqual(r["VP"], 0)
        self.assertEqual(r["FP"], 0)
        self.assertEqual(r["FN"], 0)
        self.assertEqual(r["VN"], 10)

    def test_la_matriz_suma_las_actas_evaluadas(self):
        r = evaluar_deteccion(
            crear_alertas([0, 1, 2]),
            crear_alertas([0, 1, 2, 4, 5, 8]),
            crear_registro([4, 5, 6]),
            12,
        )
        self.assertEqual(
            r["VP"] + r["FP"] + r["FN"] + r["VN"], r["Actas evaluadas"]
        )
        self.assertEqual(r["Actas evaluadas"], 9)

    def test_no_modifica_las_entradas(self):
        originales = crear_alertas([0, 1])
        sinteticas = crear_alertas([0, 1, 5])
        registro = crear_registro([5, 6])
        copias = [originales.copy(), sinteticas.copy(), registro.copy()]
        evaluar_deteccion(originales, sinteticas, registro, 10)
        pd.testing.assert_frame_equal(originales, copias[0])
        pd.testing.assert_frame_equal(sinteticas, copias[1])
        pd.testing.assert_frame_equal(registro, copias[2])


if __name__ == "__main__":
    unittest.main()