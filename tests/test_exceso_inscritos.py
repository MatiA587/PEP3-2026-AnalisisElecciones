import unittest

import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.generar_anomalias import (
    inyectar_exceso_inscritos,
    COLUMNAS_REGISTRO,
)


def crear_df(cantidad=5):
    filas = []
    for i in range(cantidad):
        filas.append({
            "Código Mesa": 9000 + i,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 120,
            "CC": 40, "FPV": 0, "MTS": 0, "UCS": 0, "MAS - IPSP": 60,
            "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        })
    return pd.DataFrame(filas)


class TestInyectarExcesoInscritos(unittest.TestCase):

    def test_suma_k_al_partido_mayor_y_a_votos_validos(self):
        df = crear_df()
        nuevo, _ = inyectar_exceso_inscritos(df, pd.Series({1: 30}))
        self.assertEqual(nuevo.at[1, "MAS - IPSP"], 90)
        self.assertEqual(nuevo.at[1, "Votos Válidos"], 130)
        self.assertEqual(nuevo.at[1, "CC"], 40)
        self.assertEqual(nuevo.at[0, "Votos Válidos"], 100)

    def test_la_suma_sigue_cuadrando_y_alerta_solo_por_exceso(self):
        df = crear_df()
        nuevo, _ = inyectar_exceso_inscritos(df, pd.Series({1: 30, 3: 16}))
        alertas = generar_alertas(nuevo)
        self.assertEqual(set(alertas["Fila"]), {1, 3})
        self.assertEqual(set(alertas["Regla"]),
                         {"Votos superiores a inscritos"})

    def test_niveles_alto_y_moderado(self):
        df = crear_df()
        # Fila 1: 100+30+5=135 > 120 sin blancos -> Alto
        # Fila 3: 100+16+5=121 > 120 sin blancos -> Alto
        # Fila 2: k=11 -> 100+11+5=116 sin blancos; con blancos 121 -> Moderado
        nuevo, _ = inyectar_exceso_inscritos(df, pd.Series({1: 30, 2: 11}))
        alertas = generar_alertas(nuevo).set_index("Fila")
        self.assertEqual(alertas.at[1, "Nivel"], "Alto")
        self.assertEqual(alertas.at[2, "Nivel"], "Moderado")

    def test_registro_dos_filas_por_acta(self):
        df = crear_df()
        _, registro = inyectar_exceso_inscritos(df, pd.Series({1: 30}))
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)
        self.assertEqual(len(registro), 2)
        partido = registro.iloc[0]
        self.assertEqual(partido["Columna"], "MAS - IPSP")
        self.assertEqual(partido["Valor original"], 60)
        self.assertEqual(partido["Valor nuevo"], 90)
        self.assertEqual(partido["Tipo de anomalía"], "Exceso sobre inscritos")
        self.assertEqual(partido["Regla esperada"],
                         "Votos superiores a inscritos")
        validos = registro.iloc[1]
        self.assertEqual(validos["Columna"], "Votos Válidos")
        self.assertEqual(validos["Valor original"], 100)
        self.assertEqual(validos["Valor nuevo"], 130)

    def test_rechaza_k_no_positivo(self):
        for k in (0, -5):
            with self.subTest(k=k):
                with self.assertRaises(ValueError):
                    inyectar_exceso_inscritos(crear_df(), pd.Series({1: k}))

    def test_rechaza_fila_inexistente(self):
        with self.assertRaises(ValueError):
            inyectar_exceso_inscritos(crear_df(), pd.Series({99: 30}))

    def test_rechaza_si_no_excederia_los_inscritos(self):
        # 100+10+5+5 = 120 = inscritos: no excede
        with self.assertRaises(ValueError):
            inyectar_exceso_inscritos(crear_df(), pd.Series({1: 10}))

    def test_valida_todo_antes_de_modificar(self):
        df = crear_df()
        copia = df.copy()
        with self.assertRaises(ValueError):
            inyectar_exceso_inscritos(df, pd.Series({0: 30, 1: 10}))
        pd.testing.assert_frame_equal(df, copia)

    def test_serie_vacia_devuelve_copia_y_registro_vacio(self):
        df = crear_df(3)
        nuevo, registro = inyectar_exceso_inscritos(
            df, pd.Series(dtype="int64"))
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)
        self.assertEqual(list(registro.columns), COLUMNAS_REGISTRO)

    def test_no_modifica_el_dataframe_original(self):
        df = crear_df()
        copia = df.copy()
        inyectar_exceso_inscritos(df, pd.Series({1: 30}))
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()