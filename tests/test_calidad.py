import unittest

import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA
from src.auditoria.calidad import (
    alertas_incompletos,
    alertas_negativos,
    alertas_no_numericos,
)


def crear_df():
    return pd.DataFrame([
        {"Código Mesa": 1, "Elección": "Presidente",
         "Inscritos": 300, "CC": 40, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 60, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": 100, "Blancos": 5, "Nulos": 5},
        {"Código Mesa": 2, "Elección": "Presidente",
         "Inscritos": 250, "CC": 30, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 50, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": 80, "Blancos": 2, "Nulos": 3},
    ])

def crear_df_float():
    df = crear_df()
    numericas = [c for c in df.columns if c not in ("Elección",)]
    df[numericas] = df[numericas].astype(float)
    return df

class TestAlertasNoNumericos(unittest.TestCase):

    def test_sin_no_numericos_devuelve_vacio_con_columnas(self):
        resultado = alertas_no_numericos(crear_df())
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), COLUMNAS_ALERTA)

    def test_una_alerta_por_acta_con_varias_celdas(self):
        df = crear_df().astype(object)
        df.loc[1, "CC"] = "abc"
        df.loc[1, "Nulos"] = "x"
        resultado = alertas_no_numericos(df)
        self.assertEqual(len(resultado), 1)
        detalle = resultado.iloc[0]["Detalle"]
        self.assertIn("CC", detalle)
        self.assertIn("Nulos", detalle)
        self.assertIn("abc", detalle)

    def test_campos_de_la_alerta(self):
        df = crear_df().astype(object)
        df.index = [10, 11]
        df.loc[10, "Inscritos"] = "??"
        resultado = alertas_no_numericos(df)
        fila = resultado.iloc[0]
        self.assertEqual(list(resultado.columns), COLUMNAS_ALERTA)
        self.assertEqual(fila["Fila"], 10)
        self.assertEqual(fila["Código Mesa"], 1)
        self.assertEqual(fila["Elección"], "Presidente")
        self.assertEqual(fila["Regla"], "Valor no numérico")
        self.assertEqual(fila["Nivel"], "Moderado")

    def test_no_reporta_celdas_vacias(self):
        df = crear_df_float()
        df.loc[0, "CC"] = float("nan")
        self.assertTrue(alertas_no_numericos(df).empty)


class TestAlertasNegativos(unittest.TestCase):

    def test_sin_negativos_devuelve_vacio_con_columnas(self):
        resultado = alertas_negativos(crear_df())
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), COLUMNAS_ALERTA)

    def test_detecta_negativo_con_nivel_y_detalle(self):
        df = crear_df()
        df.index = [10, 11]
        df.loc[10, "Nulos"] = -3
        resultado = alertas_negativos(df)
        fila = resultado.iloc[0]
        self.assertEqual(len(resultado), 1)
        self.assertEqual(fila["Fila"], 10)
        self.assertEqual(fila["Regla"], "Valor negativo")
        self.assertEqual(fila["Nivel"], "Alto")
        self.assertIn("Nulos", fila["Detalle"])
        self.assertIn("-3", fila["Detalle"])

    def test_una_alerta_por_acta_con_varias_columnas(self):
        df = crear_df()
        df.loc[1, "CC"] = -1
        df.loc[1, "Blancos"] = -2
        resultado = alertas_negativos(df)
        self.assertEqual(len(resultado), 1)
        self.assertIn("CC", resultado.iloc[0]["Detalle"])
        self.assertIn("Blancos", resultado.iloc[0]["Detalle"])

    def test_ignora_texto_sin_fallar(self):
        df = crear_df().astype(object)
        df.loc[0, "Nulos"] = "abc"
        self.assertTrue(alertas_negativos(df).empty)


class TestAlertasIncompletos(unittest.TestCase):

    def test_sin_incompletos_devuelve_vacio_con_columnas(self):
        resultado = alertas_incompletos(crear_df())
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), COLUMNAS_ALERTA)

    def test_detecta_partido_vacio(self):
        df = crear_df_float()
        df.index = [10, 11]
        df.loc[10, "PDC"] = float("nan")
        resultado = alertas_incompletos(df)
        fila = resultado.iloc[0]
        self.assertEqual(len(resultado), 1)
        self.assertEqual(fila["Fila"], 10)
        self.assertEqual(fila["Regla"], "Datos incompletos")
        self.assertEqual(fila["Nivel"], "Informativo")
        self.assertIn("PDC", fila["Detalle"])

    def test_votos_validos_vacio_cuenta(self):
        df = crear_df_float()
        df.loc[1, "Votos Válidos"] = float("nan")
        resultado = alertas_incompletos(df)
        self.assertEqual(len(resultado), 1)
        self.assertIn("Votos Válidos", resultado.iloc[0]["Detalle"])

    def test_inscritos_blancos_nulos_vacios_no_cuentan(self):
        df = crear_df_float()
        df.loc[0, "Inscritos"] = float("nan")
        df.loc[0, "Blancos"] = float("nan")
        df.loc[1, "Nulos"] = float("nan")
        self.assertTrue(alertas_incompletos(df).empty)

    def test_una_alerta_por_acta_con_varias_columnas(self):
        df = crear_df_float()
        df.loc[0, "CC"] = float("nan")
        df.loc[0, "MNR"] = float("nan")
        resultado = alertas_incompletos(df)
        self.assertEqual(len(resultado), 1)
        self.assertIn("CC", resultado.iloc[0]["Detalle"])
        self.assertIn("MNR", resultado.iloc[0]["Detalle"])


class TestNoModificaEntradas(unittest.TestCase):

    def test_ninguna_funcion_modifica_la_entrada(self):
        df = crear_df_float()
        df.loc[0, "CC"] = float("nan")
        df.loc[1, "Nulos"] = -1
        antes = df.copy()
        alertas_no_numericos(df)
        alertas_negativos(df)
        alertas_incompletos(df)
        pd.testing.assert_frame_equal(df, antes)


if __name__ == "__main__":
    unittest.main()