import unittest
import pandas as pd

from src.auditoria.alertas import (
    alertas_diferencias_suma,
    alertas_cero_votos_validos,
    alertas_votos_superiores_inscritos,
    generar_alertas,
)


class TestAlertasDiferenciasSuma(unittest.TestCase):

    COLUMNAS_ALERTA = [
        "Fila", "Código Mesa", "Elección", "Regla", "Nivel", "Detalle"
    ]

    def crear_df(self, votos_validos, suma_partidos=100):
        """
        Crea un DataFrame con una fila por cada valor de votos_validos.
        Toda la suma de partidos queda en la columna MAS - IPSP.
        """
        filas = []
        for i, valor in enumerate(votos_validos):
            filas.append({
                "Código Mesa": 1000 + i,
                "Elección": "Presidente y Vicepresidente",
                "CC": 0,
                "FPV": 0,
                "MTS": 0,
                "UCS": 0,
                "MAS - IPSP": suma_partidos,
                "21F": 0,
                "PDC": 0,
                "MNR": 0,
                "PAN-BOL": 0,
                "Votos Válidos": valor,
            })
        return pd.DataFrame(filas)

    def test_sin_diferencias_devuelve_tabla_vacia(self):
        df = self.crear_df([100, 100])
        resultado = alertas_diferencias_suma(df)
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), self.COLUMNAS_ALERTA)

    def test_niveles_segun_tamano_de_la_diferencia(self):
        casos = [
            (1, "Informativo"),
            (2, "Informativo"),
            (3, "Moderado"),
            (20, "Moderado"),
            (21, "Alto"),
            (150, "Alto"),
        ]
        for diferencia, nivel_esperado in casos:
            with self.subTest(diferencia=diferencia):
                df = self.crear_df([100 + diferencia])
                resultado = alertas_diferencias_suma(df)
                self.assertEqual(len(resultado), 1)
                self.assertEqual(resultado.iloc[0]["Nivel"], nivel_esperado)

    def test_diferencia_negativa_usa_el_mismo_criterio(self):
        casos = [
            (-1, "Informativo"),
            (-3, "Moderado"),
            (-21, "Alto"),
        ]
        for diferencia, nivel_esperado in casos:
            with self.subTest(diferencia=diferencia):
                df = self.crear_df([100 + diferencia])
                resultado = alertas_diferencias_suma(df)
                self.assertEqual(resultado.iloc[0]["Nivel"], nivel_esperado)

    def test_incluye_regla_fila_mesa_y_eleccion(self):
        df = self.crear_df([100, 105])
        resultado = alertas_diferencias_suma(df)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Fila"], 1)
        self.assertEqual(resultado.iloc[0]["Código Mesa"], 1001)
        self.assertEqual(
            resultado.iloc[0]["Elección"], "Presidente y Vicepresidente"
        )
        self.assertEqual(resultado.iloc[0]["Regla"], "Diferencia de suma")

    def test_detalle_menciona_la_diferencia(self):
        df = self.crear_df([105])
        resultado = alertas_diferencias_suma(df)
        self.assertIn("5", resultado.iloc[0]["Detalle"])

    def test_genera_una_alerta_por_acta_con_diferencia(self):
        df = self.crear_df([100, 101, 130, 100, 60])
        resultado = alertas_diferencias_suma(df)
        self.assertEqual(len(resultado), 3)
        self.assertEqual(set(resultado["Fila"]), {1, 2, 4})

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df([105, 100])
        copia = df.copy()
        alertas_diferencias_suma(df)
        pd.testing.assert_frame_equal(df, copia)

class TestAlertasCeroVotosValidos(unittest.TestCase):

    COLUMNAS_ALERTA = [
        "Fila", "Código Mesa", "Elección", "Regla", "Nivel", "Detalle"
    ]

    def crear_fila(self, **cambios):
        fila = {
            "Código Mesa": 5000,
            "Elección": "Diputados Especiales",
            "Inscritos": 200,
            "CC": 0,
            "FPV": 0,
            "MTS": 0,
            "UCS": 0,
            "MAS - IPSP": 0,
            "21F": 0,
            "PDC": 0,
            "MNR": 0,
            "PAN-BOL": 0,
            "Votos Válidos": 0,
            "Blancos": 0,
            "Nulos": 0,
        }
        fila.update(cambios)
        return fila

    def test_sin_actas_en_cero_devuelve_tabla_vacia(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 50, "MAS - IPSP": 50})
        ])
        resultado = alertas_cero_votos_validos(df)
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), self.COLUMNAS_ALERTA)

    def test_grupo_a_partidos_con_votos_es_alto(self):
        df = pd.DataFrame([self.crear_fila(**{"MAS - IPSP": 30})])
        resultado = alertas_cero_votos_validos(df)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Nivel"], "Alto")
        self.assertEqual(resultado.iloc[0]["Regla"], "Cero votos válidos")

    def test_grupo_b_acta_totalmente_vacia_es_moderado(self):
        df = pd.DataFrame([self.crear_fila()])
        resultado = alertas_cero_votos_validos(df)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Nivel"], "Moderado")

    def test_grupo_c_con_blancos_o_nulos_es_informativo(self):
        casos = [
            {"Blancos": 5},
            {"Nulos": 3},
            {"Blancos": 179},
        ]
        for cambios in casos:
            with self.subTest(cambios=cambios):
                df = pd.DataFrame([self.crear_fila(**cambios)])
                resultado = alertas_cero_votos_validos(df)
                self.assertEqual(len(resultado), 1)
                self.assertEqual(resultado.iloc[0]["Nivel"], "Informativo")

    def test_excluye_actas_con_datos_partidarios_incompletos(self):
        df = pd.DataFrame([self.crear_fila(**{"CC": None})])
        resultado = alertas_cero_votos_validos(df)
        self.assertTrue(resultado.empty)

    def test_una_alerta_por_acta_con_fila_mesa_y_eleccion(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Código Mesa": 1, "Votos Válidos": 10,
                               "MAS - IPSP": 10}),
            self.crear_fila(**{"Código Mesa": 2}),
            self.crear_fila(**{"Código Mesa": 3, "MAS - IPSP": 7}),
        ])
        resultado = alertas_cero_votos_validos(df)
        self.assertEqual(len(resultado), 2)
        self.assertEqual(set(resultado["Fila"]), {1, 2})
        fila_b = resultado[resultado["Fila"] == 1].iloc[0]
        self.assertEqual(fila_b["Código Mesa"], 2)
        self.assertEqual(fila_b["Elección"], "Diputados Especiales")

    def test_detalle_menciona_los_votos_de_partidos(self):
        df = pd.DataFrame([self.crear_fila(**{"MAS - IPSP": 113})])
        resultado = alertas_cero_votos_validos(df)
        self.assertIn("113", resultado.iloc[0]["Detalle"])

    def test_no_modifica_el_dataframe_original(self):
        df = pd.DataFrame([self.crear_fila(**{"MAS - IPSP": 30})])
        copia = df.copy()
        alertas_cero_votos_validos(df)
        pd.testing.assert_frame_equal(df, copia)

class TestAlertasVotosSuperioresInscritos(unittest.TestCase):

    COLUMNAS_ALERTA = [
        "Fila", "Código Mesa", "Elección", "Regla", "Nivel", "Detalle"
    ]

    def crear_fila(self, inscritos, validos, blancos, nulos, mesa=7000):
        return {
            "Código Mesa": mesa,
            "Elección": "Diputados Uninominales",
            "Inscritos": inscritos,
            "Votos Válidos": validos,
            "Blancos": blancos,
            "Nulos": nulos,
        }

    def test_sin_exceso_devuelve_tabla_vacia(self):
        casos = [
            (100, 70, 10, 5),    # total 85
            (100, 80, 10, 10),   # total igual a inscritos
        ]
        for inscritos, validos, blancos, nulos in casos:
            with self.subTest(total=validos + blancos + nulos):
                df = pd.DataFrame([
                    self.crear_fila(inscritos, validos, blancos, nulos)
                ])
                resultado = alertas_votos_superiores_inscritos(df)
                self.assertTrue(resultado.empty)
                self.assertEqual(
                    list(resultado.columns), self.COLUMNAS_ALERTA
                )

    def test_niveles_segun_se_exceda_con_o_sin_blancos(self):
        casos = [
            # (inscritos, validos, blancos, nulos, nivel)
            (100, 80, 15, 10, "Moderado"),  # total 105; sin blancos 90
            (100, 90, 5, 10, "Moderado"),   # total 105; sin blancos 100 (no excede)
            (100, 91, 5, 10, "Alto"),       # sin blancos 101
            (100, 95, 5, 10, "Alto"),       # sin blancos 105
            (100, 100, 0, 5, "Alto"),       # blancos en 0: ambas lecturas coinciden
        ]
        for inscritos, validos, blancos, nulos, nivel in casos:
            with self.subTest(fila=(inscritos, validos, blancos, nulos)):
                df = pd.DataFrame([
                    self.crear_fila(inscritos, validos, blancos, nulos)
                ])
                resultado = alertas_votos_superiores_inscritos(df)
                self.assertEqual(len(resultado), 1)
                self.assertEqual(resultado.iloc[0]["Nivel"], nivel)

    def test_excluye_actas_con_datos_faltantes_o_no_numericos(self):
        df = pd.DataFrame([
            self.crear_fila(100, 90, 10, None),
            self.crear_fila(100, "incorrecto", 10, 5),
        ])
        resultado = alertas_votos_superiores_inscritos(df)
        self.assertTrue(resultado.empty)

    def test_una_alerta_por_acta_con_fila_mesa_y_eleccion(self):
        df = pd.DataFrame([
            self.crear_fila(100, 70, 10, 5, mesa=1),
            self.crear_fila(100, 80, 15, 10, mesa=2),
            self.crear_fila(100, 90, 20, 10, mesa=3),
        ])
        resultado = alertas_votos_superiores_inscritos(df)
        self.assertEqual(len(resultado), 2)
        self.assertEqual(set(resultado["Fila"]), {1, 2})
        fila = resultado[resultado["Fila"] == 1].iloc[0]
        self.assertEqual(fila["Código Mesa"], 2)
        self.assertEqual(fila["Elección"], "Diputados Uninominales")
        self.assertEqual(fila["Regla"], "Votos superiores a inscritos")

    def test_detalle_menciona_total_e_inscritos(self):
        df = pd.DataFrame([self.crear_fila(100, 80, 15, 10)])
        resultado = alertas_votos_superiores_inscritos(df)
        detalle = resultado.iloc[0]["Detalle"]
        self.assertIn("105", detalle)
        self.assertIn("100", detalle)

    def test_no_modifica_el_dataframe_original(self):
        df = pd.DataFrame([self.crear_fila(100, 80, 15, 10)])
        copia = df.copy()
        alertas_votos_superiores_inscritos(df)
        pd.testing.assert_frame_equal(df, copia)

class TestGenerarAlertas(unittest.TestCase):

    COLUMNAS_ALERTA = [
        "Fila", "Código Mesa", "Elección", "Regla", "Nivel", "Detalle"
    ]

    def crear_fila(self, **cambios):
        """
        Acta normal por defecto: no debe generar ninguna alerta.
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

    def test_datos_sin_problemas_devuelve_tabla_vacia(self):
        df = pd.DataFrame([self.crear_fila(), self.crear_fila()])
        resultado = generar_alertas(df)
        self.assertTrue(resultado.empty)
        self.assertEqual(list(resultado.columns), self.COLUMNAS_ALERTA)

    def test_reune_alertas_de_las_tres_reglas(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 103}),
            self.crear_fila(**{"MAS - IPSP": 0, "Votos Válidos": 0,
                               "Blancos": 0, "Nulos": 0}),
            self.crear_fila(**{"Inscritos": 100, "MAS - IPSP": 90,
                               "Votos Válidos": 90, "Blancos": 20,
                               "Nulos": 10}),
        ])
        resultado = generar_alertas(df)
        self.assertEqual(len(resultado), 3)
        self.assertEqual(
            set(resultado["Regla"]),
            {
                "Diferencia de suma",
                "Cero votos válidos",
                "Votos superiores a inscritos",
            }
        )

    def test_ordena_de_mas_grave_a_menos_grave(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 101}),   # diferencia 1
            self.crear_fila(**{"Votos Válidos": 150}),   # diferencia 50
            self.crear_fila(**{"Votos Válidos": 105}),   # diferencia 5
        ])
        resultado = generar_alertas(df)
        self.assertEqual(
            list(resultado["Nivel"]),
            ["Alto", "Moderado", "Informativo"]
        )
        self.assertEqual(list(resultado["Fila"]), [1, 2, 0])

    def test_dentro_de_un_nivel_ordena_por_fila(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 130}),
            self.crear_fila(**{"Votos Válidos": 140}),
            self.crear_fila(**{"Votos Válidos": 125}),
        ])
        resultado = generar_alertas(df)
        self.assertEqual(list(resultado["Nivel"]), ["Alto", "Alto", "Alto"])
        self.assertEqual(list(resultado["Fila"]), [0, 1, 2])

    def test_reinicia_el_indice(self):
        df = pd.DataFrame([
            self.crear_fila(),
            self.crear_fila(**{"Votos Válidos": 150}),
            self.crear_fila(**{"Votos Válidos": 105}),
        ])
        resultado = generar_alertas(df)
        self.assertEqual(list(resultado.index), [0, 1])

    def test_una_acta_puede_generar_varias_alertas(self):
        df = pd.DataFrame([
            self.crear_fila(**{"MAS - IPSP": 113, "Votos Válidos": 0})
        ])
        resultado = generar_alertas(df)
        self.assertEqual(len(resultado), 2)
        self.assertEqual(set(resultado["Fila"]), {0})
        self.assertEqual(
            set(resultado["Regla"]),
            {"Diferencia de suma", "Cero votos válidos"}
        )

    def test_no_modifica_el_dataframe_original(self):
        df = pd.DataFrame([
            self.crear_fila(**{"Votos Válidos": 150}),
            self.crear_fila(),
        ])
        copia = df.copy()
        generar_alertas(df)
        pd.testing.assert_frame_equal(df, copia)

if __name__ == "__main__":
    unittest.main()