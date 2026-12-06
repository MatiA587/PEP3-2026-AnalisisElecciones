import unittest
import pandas as pd

from src.auditoria.outliers import alertas_outliers_partido
from src.auditoria.alertas import COLUMNAS_ALERTA

PARTIDOS = ["CC", "FPV", "MTS", "UCS", "MAS - IPSP",
            "21F", "PDC", "MNR", "PAN-BOL"]


def crear_df(cantidad=20, municipio="M1", eleccion="Presidente"):
    filas = []
    for i in range(cantidad):
        fila = {
            "Código Mesa": 1000 + i,
            "Elección": eleccion,
            "Municipio": municipio,
            "Inscritos": 300,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        }
        fila.update({p: 0 for p in PARTIDOS})
        fila["CC"] = 40 + (i % 3)
        fila["MAS - IPSP"] = 60 - (i % 3)
        filas.append(fila)
    return pd.DataFrame(filas)


class TestAlertasOutliers(unittest.TestCase):

    def test_sin_atipicos_no_hay_alertas(self):
        alertas = alertas_outliers_partido(crear_df())
        self.assertTrue(alertas.empty)
        self.assertEqual(list(alertas.columns), COLUMNAS_ALERTA)

    def test_detecta_acta_con_porcentaje_atipico(self):
        df = crear_df()
        df.at[5, "CC"] = 5
        df.at[5, "MAS - IPSP"] = 95
        alertas = alertas_outliers_partido(df)
        self.assertEqual(set(alertas["Fila"]), {5})
        self.assertEqual(set(alertas["Regla"]), {"Outlier estadístico"})

    def test_compara_solo_dentro_de_municipio_y_eleccion(self):
        a = crear_df(20, "M1")
        b = crear_df(20, "M2")
        b["CC"] = 10
        b["MAS - IPSP"] = 90
        df = pd.concat([a, b], ignore_index=True)
        self.assertTrue(alertas_outliers_partido(df).empty)

    def test_omite_grupos_pequenos(self):
        df = crear_df(4)
        df.at[1, "CC"] = 5
        df.at[1, "MAS - IPSP"] = 95
        self.assertTrue(alertas_outliers_partido(df).empty)

    def test_omite_actas_sin_votos_validos(self):
        df = crear_df()
        for p in PARTIDOS:
            df.at[2, p] = 0
        df.at[2, "Votos Válidos"] = 0
        self.assertTrue(alertas_outliers_partido(df).empty)

    def test_grupo_sin_variacion_no_divide_por_cero(self):
        df = crear_df()
        df["CC"] = 40
        df["MAS - IPSP"] = 60
        self.assertTrue(alertas_outliers_partido(df).empty)

    def test_umbral_configurable(self):
        df = crear_df()
        df.at[5, "CC"] = 30
        df.at[5, "MAS - IPSP"] = 70
        estricto = alertas_outliers_partido(df, umbral=2.0)
        laxo = alertas_outliers_partido(df, umbral=50.0)
        self.assertGreater(len(estricto), 0)
        self.assertTrue(laxo.empty)

    def test_una_alerta_por_acta_y_partido_con_detalle(self):
        df = crear_df()
        df.at[5, "CC"] = 5
        df.at[5, "MAS - IPSP"] = 95
        alertas = alertas_outliers_partido(df)
        self.assertEqual(len(alertas), 2)
        self.assertTrue(alertas["Detalle"].str.contains("CC").any())
        self.assertTrue(alertas["Detalle"].str.contains("MAS").any())

    def test_no_modifica_el_dataframe_original(self):
        df = crear_df()
        df.at[5, "CC"] = 5
        copia = df.copy()
        alertas_outliers_partido(df)
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()