import unittest

import numpy as np
import pandas as pd

from src.datos.limpiar import limpiar_actas, COLUMNAS_NUMERICAS


def crear_df():
    return pd.DataFrame([
        {"Código Mesa": 1, "Elección": " Presidente ", "Municipio": "M1 ",
         "Inscritos": "300", "CC": 40, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 60, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": "100", "Blancos": 5, "Nulos": "abc"},
        {"Código Mesa": 2, "Elección": "Presidente", "Municipio": " M2",
         "Inscritos": 250, "CC": 30, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 50, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": 80, "Blancos": 2, "Nulos": 3},
    ])


class TestLimpiarActas(unittest.TestCase):

    def test_quita_espacios_en_textos(self):
        r = limpiar_actas(crear_df())
        self.assertEqual(list(r["Elección"]), ["Presidente", "Presidente"])
        self.assertEqual(list(r["Municipio"]), ["M1", "M2"])

    def test_convierte_numeros_guardados_como_texto(self):
        r = limpiar_actas(crear_df())
        self.assertEqual(r.at[0, "Inscritos"], 300)
        self.assertEqual(r.at[0, "Votos Válidos"], 100)
        self.assertTrue(pd.api.types.is_numeric_dtype(r["Inscritos"]))

    def test_valor_no_numerico_pasa_a_nan(self):
        r = limpiar_actas(crear_df())
        self.assertTrue(np.isnan(r.at[0, "Nulos"]))
        self.assertEqual(r.at[1, "Nulos"], 3)

    def test_no_elimina_ni_reordena_filas_ni_columnas(self):
        df = crear_df()
        r = limpiar_actas(df)
        self.assertEqual(len(r), len(df))
        self.assertEqual(list(r.columns), list(df.columns))
        self.assertEqual(list(r["Código Mesa"]), [1, 2])

    def test_no_rellena_vacios(self):
        df = crear_df()
        df["Circunscripción"] = np.nan
        r = limpiar_actas(df)
        self.assertTrue(r["Circunscripción"].isna().all())

    def test_ignora_columnas_ausentes(self):
        df = crear_df().drop(columns=["Municipio", "Blancos"])
        r = limpiar_actas(df)
        self.assertNotIn("Municipio", r.columns)

    def test_no_modifica_el_dataframe_original(self):
        df = crear_df()
        copia = df.copy()
        limpiar_actas(df)
        pd.testing.assert_frame_equal(df, copia)

    def test_expone_columnas_numericas(self):
        self.assertIn("Votos Válidos", COLUMNAS_NUMERICAS)
        self.assertEqual(len(COLUMNAS_NUMERICAS), 13)


if __name__ == "__main__":
    unittest.main()