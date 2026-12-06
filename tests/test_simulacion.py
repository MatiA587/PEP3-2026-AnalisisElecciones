import unittest
import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.generar_anomalias import (
    seleccionar_actas_limpias,
    inyectar_diferencia_suma,
    filas_aptas_diferencia_suma,
)


class TestSeleccionarActasLimpias(unittest.TestCase):

    def crear_fila(self, **cambios):
        """
        Acta normal por defecto: no genera ninguna alerta.
        """
        fila = {
            "Código Mesa": 9000,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 200,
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

    def test_devuelve_todas_si_no_hay_alertas(self):
        df = pd.DataFrame([
            self.crear_fila(), self.crear_fila(), self.crear_fila()
        ])
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(list(resultado), [0, 1, 2])

    def test_excluye_actas_con_diferencia_de_suma(self):
        df = pd.DataFrame([
            self.crear_fila(),
            self.crear_fila(**{"Votos Válidos": 150}),
            self.crear_fila(),
        ])
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(list(resultado), [0, 2])

    def test_excluye_actas_con_cero_votos_validos(self):
        df = pd.DataFrame([
            self.crear_fila(),
            self.crear_fila(**{"MAS - IPSP": 0, "Votos Válidos": 0,
                               "Blancos": 0, "Nulos": 0}),
        ])
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(list(resultado), [0])

    def test_excluye_actas_con_exceso_sobre_inscritos(self):
        df = pd.DataFrame([
            self.crear_fila(),
            self.crear_fila(**{"Inscritos": 100, "MAS - IPSP": 90,
                               "Votos Válidos": 90, "Blancos": 20,
                               "Nulos": 10}),
        ])
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(list(resultado), [0])

    def test_devuelve_vacio_si_todas_tienen_alertas(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 150}),
            self.crear_fila(**{"Votos Válidos": 120}),
        ])
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(len(resultado), 0)

    def test_conserva_las_etiquetas_del_indice(self):
        df = pd.DataFrame(
            [
                self.crear_fila(),
                self.crear_fila(**{"Votos Válidos": 150}),
                self.crear_fila(),
            ],
            index=[10, 20, 30]
        )
        resultado = seleccionar_actas_limpias(df)
        self.assertEqual(list(resultado), [10, 30])

    def test_no_modifica_el_dataframe_original(self):
        df = pd.DataFrame([
            self.crear_fila(),
            self.crear_fila(**{"Votos Válidos": 150}),
        ])
        copia = df.copy()
        seleccionar_actas_limpias(df)
        pd.testing.assert_frame_equal(df, copia)

class TestInyectarDiferenciaSuma(unittest.TestCase):

    COLUMNAS_REGISTRO = [
        "Fila", "Columna", "Valor original", "Valor nuevo",
        "Tipo de anomalía", "Regla esperada"
    ]

    def crear_fila(self):
        """
        Acta normal: no genera ninguna alerta.
        """
        return {
            "Código Mesa": 9000,
            "Elección": "Presidente y Vicepresidente",
            "Inscritos": 200,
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

    def crear_df(self, cantidad=4):
        return pd.DataFrame([self.crear_fila() for _ in range(cantidad)])

    def test_modifica_solo_votos_validos_de_las_filas_indicadas(self):
        df = self.crear_df(4)
        nuevo, _ = inyectar_diferencia_suma(df, [1, 3], 7)
        self.assertEqual(
            list(nuevo["Votos Válidos"]), [100, 107, 100, 107]
        )
        pd.testing.assert_frame_equal(
            nuevo.drop(columns="Votos Válidos"),
            df.drop(columns="Votos Válidos")
        )

    def test_acepta_diferencia_negativa(self):
        df = self.crear_df(2)
        nuevo, _ = inyectar_diferencia_suma(df, [0], -30)
        self.assertEqual(list(nuevo["Votos Válidos"]), [70, 100])

    def test_registro_tiene_una_fila_por_acta_modificada(self):
        df = self.crear_df(4)
        _, registro = inyectar_diferencia_suma(df, [1, 3], 7)
        self.assertEqual(list(registro.columns), self.COLUMNAS_REGISTRO)
        self.assertEqual(len(registro), 2)
        primera = registro.iloc[0]
        self.assertEqual(primera["Fila"], 1)
        self.assertEqual(primera["Columna"], "Votos Válidos")
        self.assertEqual(primera["Valor original"], 100)
        self.assertEqual(primera["Valor nuevo"], 107)
        self.assertEqual(primera["Tipo de anomalía"], "Diferencia de suma")
        self.assertEqual(primera["Regla esperada"], "Diferencia de suma")

    def test_sin_filas_devuelve_copia_y_registro_vacio(self):
        df = self.crear_df(3)
        nuevo, registro = inyectar_diferencia_suma(df, [], 7)
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)
        self.assertEqual(list(registro.columns), self.COLUMNAS_REGISTRO)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df(3)
        copia = df.copy()
        inyectar_diferencia_suma(df, [0, 1], 7)
        pd.testing.assert_frame_equal(df, copia)

    def test_rechaza_diferencia_cero(self):
        df = self.crear_df(2)
        with self.assertRaises(ValueError):
            inyectar_diferencia_suma(df, [0], 0)

    def test_rechaza_dejar_votos_validos_en_cero_o_negativos(self):
        df = self.crear_df(2)
        for diferencia in (-100, -101):
            with self.subTest(diferencia=diferencia):
                with self.assertRaises(ValueError):
                    inyectar_diferencia_suma(df, [0], diferencia)

    def test_las_alertas_detectan_la_anomalia_inyectada(self):
        df = self.crear_df(4)
        nuevo, _ = inyectar_diferencia_suma(df, [0, 2], 5)
        alertas = generar_alertas(nuevo)
        self.assertEqual(set(alertas["Fila"]), {0, 2})
        self.assertEqual(set(alertas["Regla"]), {"Diferencia de suma"})

class TestFilasAptasDiferenciaSuma(unittest.TestCase):

    def crear_df(self, inscritos):
        """
        Una acta normal por cada valor de inscritos.
        Votos Válidos 100, blancos 5, nulos 5: total 110.
        """
        filas = []
        for valor in inscritos:
            filas.append({
                "Código Mesa": 9000,
                "Elección": "Presidente y Vicepresidente",
                "Inscritos": valor,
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
            })
        return pd.DataFrame(filas)

    def test_incluye_filas_con_margen_suficiente(self):
        df = self.crear_df([200, 300])
        resultado = filas_aptas_diferencia_suma(df, [0, 1], 25)
        self.assertEqual(list(resultado), [0, 1])

    def test_borde_total_igual_a_inscritos_es_apto(self):
        # total 110 + 25 = 135
        df = self.crear_df([135, 134])
        resultado = filas_aptas_diferencia_suma(df, [0, 1], 25)
        self.assertEqual(list(resultado), [0])

    def test_diferencia_negativa_no_se_excluye_por_inscritos(self):
        df = self.crear_df([110, 200])
        resultado = filas_aptas_diferencia_suma(df, [0, 1], -30)
        self.assertEqual(list(resultado), [0, 1])

    def test_excluye_si_votos_validos_quedan_en_cero_o_negativos(self):
        df = self.crear_df([200, 200, 200])
        casos = [(-99, [0, 1, 2]), (-100, []), (-101, [])]
        for diferencia, esperado in casos:
            with self.subTest(diferencia=diferencia):
                resultado = filas_aptas_diferencia_suma(
                    df, [0, 1, 2], diferencia
                )
                self.assertEqual(list(resultado), esperado)

    def test_respeta_el_orden_y_las_etiquetas_recibidas(self):
        df = pd.DataFrame(
            self.crear_df([200, 134, 200, 300]).values,
            columns=self.crear_df([1]).columns,
            index=[10, 20, 30, 40]
        )
        resultado = filas_aptas_diferencia_suma(df, [40, 20, 10, 30], 25)
        self.assertEqual(list(resultado), [40, 10, 30])

    def test_sin_filas_devuelve_vacio(self):
        df = self.crear_df([200])
        resultado = filas_aptas_diferencia_suma(df, [], 25)
        self.assertEqual(len(resultado), 0)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df([200, 134])
        copia = df.copy()
        filas_aptas_diferencia_suma(df, [0, 1], 25)
        pd.testing.assert_frame_equal(df, copia)

    def test_inyectar_en_filas_aptas_no_activa_otras_reglas(self):
        df = self.crear_df([200, 134, 135, 300])
        aptas = list(filas_aptas_diferencia_suma(df, [0, 1, 2, 3], 25))
        self.assertEqual(aptas, [0, 2, 3])
        nuevo, _ = inyectar_diferencia_suma(df, aptas, 25)
        alertas = generar_alertas(nuevo)
        self.assertEqual(set(alertas["Fila"]), {0, 2, 3})
        self.assertEqual(set(alertas["Regla"]), {"Diferencia de suma"})

if __name__ == "__main__":
    unittest.main()