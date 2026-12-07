import unittest

import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.generar_anomalias import (
    inyectar_cero_validos,
    COLUMNAS_REGISTRO,
)


def crear_df(cantidad=5):
    filas = []
    for i in range(cantidad):
        filas.append({
            "Código Mesa": 9000 + i,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 1000,
            "CC": 40, "FPV": 0, "MTS": 0, "UCS": 0, "MAS - IPSP": 60,
            "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        })
    return pd.DataFrame(filas)


class TestInyectarCeroValidos(unittest.TestCase):

    def test_pone_votos_validos_en_cero_solo_en_las_filas_indicadas(self):
        df = crear_df()
        nuevo, _ = inyectar_cero_validos(df, [1, 3])
        self.assertEqual(list(nuevo["Votos Válidos"]), [100, 0, 100, 0, 100])
        pd.testing.assert_frame_equal(
            nuevo.drop(columns="Votos Válidos"),
            df.drop(columns="Votos Válidos"),
        )

    def test_registro_una_fila_por_acta(self):
        df = crear_df()
        _, registro = inyectar_cero_validos(df, [3, 1])
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)
        self.assertEqual(list(registro["Fila"]), [3, 1])
        primera = registro.iloc[0]
        self.assertEqual(primera["Columna"], "Votos Válidos")
        self.assertEqual(primera["Valor original"], 100)
        self.assertEqual(primera["Valor nuevo"], 0)
        self.assertEqual(primera["Tipo de anomalía"], "Cero votos válidos")
        self.assertEqual(primera["Regla esperada"], "Cero votos válidos")

    def test_las_alertas_marcan_las_filas_inyectadas(self):
        df = crear_df()
        nuevo, _ = inyectar_cero_validos(df, [0, 2])
        alertas = generar_alertas(nuevo)
        self.assertEqual(set(alertas["Fila"]), {0, 2})
        self.assertEqual(
            set(alertas["Regla"]),
            {"Cero votos válidos", "Diferencia de suma"},
        )
        cero = alertas[alertas["Regla"] == "Cero votos válidos"]
        self.assertEqual(set(cero["Nivel"]), {"Alto"})

    def test_rechaza_actas_sin_votos_de_partidos(self):
        df = crear_df()
        for p in ["CC", "MAS - IPSP"]:
            df.at[1, p] = 0
        with self.assertRaises(ValueError):
            inyectar_cero_validos(df, [1])

    def test_rechaza_actas_que_ya_tienen_cero_validos(self):
        df = crear_df()
        df.at[1, "Votos Válidos"] = 0
        with self.assertRaises(ValueError):
            inyectar_cero_validos(df, [1])

    def test_rechaza_fila_inexistente(self):
        with self.assertRaises(ValueError):
            inyectar_cero_validos(crear_df(), [99])

    def test_valida_todo_antes_de_modificar(self):
        df = crear_df()
        copia = df.copy()
        with self.assertRaises(ValueError):
            inyectar_cero_validos(df, [0, 99])
        pd.testing.assert_frame_equal(df, copia)

    def test_lista_vacia_devuelve_copia_y_registro_vacio(self):
        df = crear_df(3)
        nuevo, registro = inyectar_cero_validos(df, [])
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)

    def test_no_modifica_el_dataframe_original(self):
        df = crear_df()
        copia = df.copy()
        inyectar_cero_validos(df, [0, 1])
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()