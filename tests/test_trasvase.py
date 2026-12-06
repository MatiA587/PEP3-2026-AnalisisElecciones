import unittest
import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.generar_anomalias import (
    inyectar_trasvases,
    COLUMNAS_REGISTRO,
)

PARTIDOS = ["CC", "FPV", "MTS", "UCS", "MAS - IPSP",
            "21F", "PDC", "MNR", "PAN-BOL"]


def crear_df(cantidad=5):
    filas = []
    for _ in range(cantidad):
        fila = {
            "Código Mesa": 9000,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 1000,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        }
        fila.update({p: 0 for p in PARTIDOS})
        fila["CC"] = 40
        fila["MAS - IPSP"] = 60
        filas.append(fila)
    return pd.DataFrame(filas)


class TestInyectarTrasvases(unittest.TestCase):

    def test_mueve_votos_de_un_partido_a_otro(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 25}]
        )
        nuevo, _ = inyectar_trasvases(df, trasvases)
        self.assertEqual(nuevo.at[1, "CC"], 15)
        self.assertEqual(nuevo.at[1, "MAS - IPSP"], 85)
        self.assertEqual(nuevo.at[0, "CC"], 40)

    def test_conserva_la_suma_de_partidos_y_no_genera_alertas(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 25},
             {"Fila": 3, "Origen": "MAS - IPSP", "Destino": "FPV",
              "Votos": 10}]
        )
        nuevo, _ = inyectar_trasvases(df, trasvases)
        self.assertTrue(
            (nuevo[PARTIDOS].sum(axis=1) == df[PARTIDOS].sum(axis=1)).all()
        )
        self.assertTrue(generar_alertas(nuevo).empty)

    def test_registro_una_fila_por_trasvase(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 25}]
        )
        _, registro = inyectar_trasvases(df, trasvases)
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)
        self.assertEqual(len(registro), 2)
        origen = registro.iloc[0]
        self.assertEqual(origen["Columna"], "CC")
        self.assertEqual(origen["Valor original"], 40)
        self.assertEqual(origen["Valor nuevo"], 15)
        self.assertEqual(origen["Tipo de anomalía"], "Trasvase de votos")
        self.assertEqual(origen["Regla esperada"], "Outlier estadístico")
        destino = registro.iloc[1]
        self.assertEqual(destino["Columna"], "MAS - IPSP")
        self.assertEqual(destino["Valor original"], 60)
        self.assertEqual(destino["Valor nuevo"], 85)

    def test_rechaza_votos_mayores_al_origen(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 41}]
        )
        with self.assertRaises(ValueError):
            inyectar_trasvases(df, trasvases)

    def test_rechaza_votos_no_positivos(self):
        df = crear_df()
        for votos in (0, -5):
            with self.subTest(votos=votos):
                trasvases = pd.DataFrame(
                    [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
                      "Votos": votos}]
                )
                with self.assertRaises(ValueError):
                    inyectar_trasvases(df, trasvases)

    def test_rechaza_origen_igual_a_destino(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "CC", "Votos": 5}]
        )
        with self.assertRaises(ValueError):
            inyectar_trasvases(df, trasvases)

    def test_rechaza_partido_inexistente(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "XX", "Destino": "CC", "Votos": 5}]
        )
        with self.assertRaises(ValueError):
            inyectar_trasvases(df, trasvases)

    def test_rechaza_dos_trasvases_en_la_misma_acta(self):
        df = crear_df()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 5},
             {"Fila": 1, "Origen": "MAS - IPSP", "Destino": "FPV",
              "Votos": 5}]
        )
        with self.assertRaises(ValueError):
            inyectar_trasvases(df, trasvases)

    def test_tabla_vacia_devuelve_copia_y_registro_vacio(self):
        df = crear_df(3)
        vacio = pd.DataFrame(columns=["Fila", "Origen", "Destino", "Votos"])
        nuevo, registro = inyectar_trasvases(df, vacio)
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)

    def test_no_modifica_el_dataframe_original(self):
        df = crear_df()
        copia = df.copy()
        trasvases = pd.DataFrame(
            [{"Fila": 1, "Origen": "CC", "Destino": "MAS - IPSP",
              "Votos": 25}]
        )
        inyectar_trasvases(df, trasvases)
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()