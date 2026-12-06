import unittest
import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.crear_dataset_sintetico import (
    construir_dataset_sintetico,
)

RANGOS = [(1, 2, 42), (3, 20, 43), (21, 60, 44)]


class TestConstruirDatasetSintetico(unittest.TestCase):

    def crear_fila(self, **cambios):
        """
        Acta normal: no genera ninguna alerta.
        """
        fila = {
            "Código Mesa": 9000,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 1000,
            "CC": 0,
            "FPV": 0,
            "MTS": 0,
            "UCS": 0,
            "MAS - IPSP": 100,
            "21F": 0,
            "PDC": 0,
            "MNR": 0,
            "PAN-BOL": 0,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        }
        fila.update(cambios)
        return fila

    def crear_df(self, total=200, con_alerta=10):
        """
        `total` actas. Las primeras `con_alerta` ya traen una
        diferencia de suma (Votos Válidos 150 frente a partidos 100).
        """
        filas = []
        for i in range(total):
            if i < con_alerta:
                filas.append(self.crear_fila(**{"Votos Válidos": 150}))
            else:
                filas.append(self.crear_fila())
        return pd.DataFrame(filas)

    def test_registro_tiene_la_cantidad_total_de_actas_distintas(self):
        df = self.crear_df()
        _, registro = construir_dataset_sintetico(df, RANGOS, 10)
        self.assertEqual(len(registro), 30)
        self.assertEqual(registro["Fila"].nunique(), 30)

    def test_no_usa_actas_que_ya_tenian_alertas(self):
        df = self.crear_df(total=200, con_alerta=10)
        _, registro = construir_dataset_sintetico(df, RANGOS, 10)
        con_alerta = set(range(10))
        self.assertTrue(set(registro["Fila"]).isdisjoint(con_alerta))

    def test_las_alertas_nuevas_son_solo_las_plantadas(self):
        df = self.crear_df()
        alertas_originales = generar_alertas(df)
        sintetico, registro = construir_dataset_sintetico(df, RANGOS, 10)
        alertas = generar_alertas(sintetico)
        self.assertEqual(
            len(alertas), len(alertas_originales) + len(registro)
        )
        self.assertEqual(
            set(alertas["Fila"]),
            set(alertas_originales["Fila"]) | set(registro["Fila"])
        )
        nuevas = alertas[alertas["Fila"].isin(registro["Fila"])]
        self.assertEqual(set(nuevas["Regla"]), {"Diferencia de suma"})

    def test_cada_rango_produce_su_nivel_de_alerta(self):
        df = self.crear_df()
        sintetico, registro = construir_dataset_sintetico(df, RANGOS, 10)
        alertas = generar_alertas(sintetico)
        nuevas = alertas[alertas["Fila"].isin(registro["Fila"])]
        conteo = nuevas["Nivel"].value_counts().to_dict()
        self.assertEqual(
            conteo, {"Informativo": 10, "Moderado": 10, "Alto": 10}
        )

    def test_registro_coincide_con_los_cambios_reales(self):
        df = self.crear_df()
        sintetico, registro = construir_dataset_sintetico(df, RANGOS, 10)
        for _, cambio in registro.iterrows():
            fila = cambio["Fila"]
            self.assertEqual(
                df.at[fila, "Votos Válidos"], cambio["Valor original"]
            )
            self.assertEqual(
                sintetico.at[fila, "Votos Válidos"], cambio["Valor nuevo"]
            )
        pd.testing.assert_frame_equal(
            sintetico.drop(columns="Votos Válidos"),
            df.drop(columns="Votos Válidos")
        )
        cambiadas = (sintetico["Votos Válidos"] != df["Votos Válidos"])
        self.assertEqual(int(cambiadas.sum()), len(registro))

    def test_es_reproducible(self):
        df = self.crear_df()
        sintetico_1, registro_1 = construir_dataset_sintetico(df, RANGOS, 10)
        sintetico_2, registro_2 = construir_dataset_sintetico(df, RANGOS, 10)
        pd.testing.assert_frame_equal(sintetico_1, sintetico_2)
        pd.testing.assert_frame_equal(registro_1, registro_2)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df()
        copia = df.copy()
        construir_dataset_sintetico(df, RANGOS, 10)
        pd.testing.assert_frame_equal(df, copia)

    def test_rechaza_si_no_hay_actas_limpias_suficientes(self):
        df = self.crear_df(total=5, con_alerta=0)
        with self.assertRaises(ValueError):
            construir_dataset_sintetico(df, RANGOS, 10)

    def test_cantidad_cero_devuelve_copia_y_registro_vacio(self):
        df = self.crear_df()
        sintetico, registro = construir_dataset_sintetico(df, RANGOS, 0)
        pd.testing.assert_frame_equal(sintetico, df)
        self.assertTrue(registro.empty)
        self.assertEqual(
            list(registro.columns),
            ["Fila", "Columna", "Valor original", "Valor nuevo",
             "Tipo de anomalía", "Regla esperada"]
        )


if __name__ == "__main__":
    unittest.main()