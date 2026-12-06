import unittest
import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.simulacion.generar_anomalias import (
    seleccionar_actas_limpias,
    inyectar_diferencia_suma,
    inyectar_diferencias,
    filas_aptas_diferencia_suma,
    elegir_filas_aleatorias,
    generar_diferencias,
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

class TestElegirFilasAleatorias(unittest.TestCase):

    def candidatas(self):
        return list(range(1000, 2000))

    def test_devuelve_la_cantidad_pedida(self):
        resultado = elegir_filas_aleatorias(self.candidatas(), 10, 42)
        self.assertEqual(len(resultado), 10)

    def test_son_un_subconjunto_sin_repetidos(self):
        candidatas = self.candidatas()
        resultado = list(elegir_filas_aleatorias(candidatas, 50, 42))
        self.assertEqual(len(set(resultado)), 50)
        self.assertTrue(set(resultado).issubset(set(candidatas)))

    def test_misma_semilla_da_el_mismo_resultado(self):
        primero = list(elegir_filas_aleatorias(self.candidatas(), 10, 42))
        segundo = list(elegir_filas_aleatorias(self.candidatas(), 10, 42))
        self.assertEqual(primero, segundo)

    def test_semillas_distintas_dan_resultados_distintos(self):
        con_42 = list(elegir_filas_aleatorias(self.candidatas(), 10, 42))
        con_7 = list(elegir_filas_aleatorias(self.candidatas(), 10, 7))
        self.assertNotEqual(con_42, con_7)

    def test_resultado_ordenado_de_menor_a_mayor(self):
        resultado = list(elegir_filas_aleatorias(self.candidatas(), 20, 42))
        self.assertEqual(resultado, sorted(resultado))

    def test_no_depende_del_orden_de_entrada(self):
        candidatas = self.candidatas()
        al_derecho = list(elegir_filas_aleatorias(candidatas, 10, 42))
        al_reves = list(
            elegir_filas_aleatorias(list(reversed(candidatas)), 10, 42)
        )
        self.assertEqual(al_derecho, al_reves)

    def test_acepta_un_index_de_pandas(self):
        candidatas = pd.Index([5, 10, 15, 20])
        resultado = list(elegir_filas_aleatorias(candidatas, 2, 42))
        self.assertEqual(len(resultado), 2)
        self.assertTrue(set(resultado).issubset({5, 10, 15, 20}))

    def test_cantidad_cero_devuelve_vacio(self):
        resultado = elegir_filas_aleatorias(self.candidatas(), 0, 42)
        self.assertEqual(len(resultado), 0)

    def test_rechaza_pedir_mas_de_las_disponibles(self):
        with self.assertRaises(ValueError):
            elegir_filas_aleatorias([1, 2, 3], 4, 42)

    def test_no_modifica_la_lista_recibida(self):
        candidatas = list(reversed(self.candidatas()))
        copia = list(candidatas)
        elegir_filas_aleatorias(candidatas, 10, 42)
        self.assertEqual(candidatas, copia)

class TestGenerarDiferencias(unittest.TestCase):

    def crear_df(self, inscritos, validos):
        """
        Una acta por cada par (inscritos, validos), con blancos 5
        y nulos 5: el total de votos es validos + 10.
        """
        filas = []
        for ins, val in zip(inscritos, validos):
            filas.append({
                "Inscritos": ins,
                "Votos Válidos": val,
                "Blancos": 5,
                "Nulos": 5,
            })
        return pd.DataFrame(filas)

    def test_excluye_filas_donde_no_cabe_ninguna_diferencia(self):
        # 0: cabe en ambos sentidos; 1: sin margen; 2: un solo voto
        # válido; 3: ni margen ni votos que restar
        df = self.crear_df([1000, 110, 1000, 11], [100, 100, 1, 1])
        resultado = generar_diferencias(df, [0, 1, 2, 3], 3, 1, 5, 42)
        self.assertEqual(list(resultado.index), [0, 1, 2])

    def test_rechaza_pedir_mas_filas_de_las_elegibles(self):
        df = self.crear_df([1000, 110, 1000, 11], [100, 100, 1, 1])
        with self.assertRaises(ValueError):
            generar_diferencias(df, [0, 1, 2, 3], 4, 1, 5, 42)

    def test_fila_sin_margen_solo_recibe_diferencias_negativas(self):
        df = self.crear_df([110] * 50, [100] * 50)
        resultado = generar_diferencias(df, list(range(50)), 50, 1, 5, 42)
        self.assertTrue((resultado < 0).all())

    def test_fila_con_un_voto_valido_solo_recibe_positivas(self):
        df = self.crear_df([1000] * 50, [1] * 50)
        resultado = generar_diferencias(df, list(range(50)), 50, 1, 5, 42)
        self.assertTrue((resultado > 0).all())

    def test_respeta_el_rango_de_magnitud_y_usa_ambos_signos(self):
        df = self.crear_df([1000] * 200, [100] * 200)
        resultado = generar_diferencias(df, list(range(200)), 100, 3, 20, 42)
        self.assertEqual(len(resultado), 100)
        self.assertTrue((resultado.abs() >= 3).all())
        self.assertTrue((resultado.abs() <= 20).all())
        self.assertTrue((resultado > 0).any())
        self.assertTrue((resultado < 0).any())

    def test_las_positivas_no_superan_el_margen(self):
        # total 110 e inscritos 118: margen de 8
        df = self.crear_df([118] * 200, [100] * 200)
        resultado = generar_diferencias(df, list(range(200)), 100, 3, 20, 42)
        self.assertTrue((resultado <= 8).all())

    def test_no_activa_otras_reglas(self):
        validos = [1 + (i * 7) % 150 for i in range(300)]
        inscritos = [v + 10 + (i % 40) for i, v in enumerate(validos)]
        df = self.crear_df(inscritos, validos)
        resultado = generar_diferencias(df, list(range(300)), 100, 1, 20, 42)
        self.assertEqual(len(resultado), 100)
        for fila, diferencia in resultado.items():
            nuevos_validos = df.at[fila, "Votos Válidos"] + diferencia
            self.assertGreater(nuevos_validos, 0)
            self.assertLessEqual(
                nuevos_validos + 10, df.at[fila, "Inscritos"]
            )

    def test_misma_semilla_da_el_mismo_resultado(self):
        df = self.crear_df([1000] * 300, [100] * 300)
        filas = list(range(300))
        primero = generar_diferencias(df, filas, 20, 1, 50, 42)
        segundo = generar_diferencias(df, filas, 20, 1, 50, 42)
        pd.testing.assert_series_equal(primero, segundo)

    def test_semillas_distintas_dan_resultados_distintos(self):
        df = self.crear_df([1000] * 300, [100] * 300)
        filas = list(range(300))
        con_42 = generar_diferencias(df, filas, 20, 1, 50, 42)
        con_7 = generar_diferencias(df, filas, 20, 1, 50, 7)
        self.assertFalse(con_42.equals(con_7))

    def test_no_depende_del_orden_de_las_candidatas(self):
        df = self.crear_df([1000] * 300, [100] * 300)
        filas = list(range(300))
        al_derecho = generar_diferencias(df, filas, 20, 1, 50, 42)
        al_reves = generar_diferencias(
            df, list(reversed(filas)), 20, 1, 50, 42
        )
        pd.testing.assert_series_equal(al_derecho, al_reves)

    def test_resultado_ordenado_por_fila(self):
        df = self.crear_df([1000] * 100, [100] * 100)
        resultado = generar_diferencias(df, list(range(100)), 30, 1, 5, 42)
        self.assertEqual(list(resultado.index), sorted(resultado.index))

    def test_rechaza_rangos_invalidos(self):
        df = self.crear_df([1000] * 10, [100] * 10)
        for minimo, maximo in [(0, 5), (-1, 5), (5, 3)]:
            with self.subTest(minimo=minimo, maximo=maximo):
                with self.assertRaises(ValueError):
                    generar_diferencias(
                        df, list(range(10)), 5, minimo, maximo, 42
                    )

    def test_cantidad_cero_devuelve_serie_vacia(self):
        df = self.crear_df([1000] * 10, [100] * 10)
        resultado = generar_diferencias(df, list(range(10)), 0, 1, 5, 42)
        self.assertEqual(len(resultado), 0)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df([1000] * 20, [100] * 20)
        copia = df.copy()
        generar_diferencias(df, list(range(20)), 5, 1, 5, 42)
        pd.testing.assert_frame_equal(df, copia)

class TestInyectarDiferencias(unittest.TestCase):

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

    def crear_df(self, cantidad=5):
        return pd.DataFrame([self.crear_fila() for _ in range(cantidad)])

    def test_cada_fila_recibe_su_propia_diferencia(self):
        df = self.crear_df(5)
        diferencias = pd.Series({1: 7, 3: -30})
        nuevo, _ = inyectar_diferencias(df, diferencias)
        self.assertEqual(
            list(nuevo["Votos Válidos"]), [100, 107, 100, 70, 100]
        )
        pd.testing.assert_frame_equal(
            nuevo.drop(columns="Votos Válidos"),
            df.drop(columns="Votos Válidos")
        )

    def test_registro_una_fila_por_acta_en_el_orden_de_la_serie(self):
        df = self.crear_df(5)
        diferencias = pd.Series({3: -30, 1: 7})
        _, registro = inyectar_diferencias(df, diferencias)
        self.assertEqual(list(registro.columns), self.COLUMNAS_REGISTRO)
        self.assertEqual(list(registro["Fila"]), [3, 1])
        primera = registro.iloc[0]
        self.assertEqual(primera["Columna"], "Votos Válidos")
        self.assertEqual(primera["Valor original"], 100)
        self.assertEqual(primera["Valor nuevo"], 70)
        self.assertEqual(primera["Tipo de anomalía"], "Diferencia de suma")
        self.assertEqual(primera["Regla esperada"], "Diferencia de suma")
        segunda = registro.iloc[1]
        self.assertEqual(segunda["Valor original"], 100)
        self.assertEqual(segunda["Valor nuevo"], 107)

    def test_serie_vacia_devuelve_copia_y_registro_vacio(self):
        df = self.crear_df(3)
        nuevo, registro = inyectar_diferencias(
            df, pd.Series(dtype="int64")
        )
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)
        self.assertEqual(list(registro.columns), self.COLUMNAS_REGISTRO)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df(3)
        copia = df.copy()
        inyectar_diferencias(df, pd.Series({0: 5, 2: -5}))
        pd.testing.assert_frame_equal(df, copia)

    def test_rechaza_cualquier_diferencia_cero(self):
        df = self.crear_df(3)
        for diferencias in (pd.Series({0: 0}), pd.Series({0: 5, 1: 0})):
            with self.subTest(diferencias=dict(diferencias)):
                with self.assertRaises(ValueError):
                    inyectar_diferencias(df, diferencias)

    def test_rechaza_dejar_votos_validos_en_cero_o_negativos(self):
        df = self.crear_df(3)
        for diferencias in (
            pd.Series({0: -100}),
            pd.Series({0: -101}),
            pd.Series({0: 5, 1: -100}),
        ):
            with self.subTest(diferencias=dict(diferencias)):
                with self.assertRaises(ValueError):
                    inyectar_diferencias(df, diferencias)

    def test_ciclo_completo_las_alertas_marcan_las_filas_inyectadas(self):
        df = self.crear_df(50)
        diferencias = generar_diferencias(
            df, list(range(50)), 10, 1, 20, 42
        )
        nuevo, _ = inyectar_diferencias(df, diferencias)
        alertas = generar_alertas(nuevo)
        self.assertEqual(len(diferencias), 10)
        self.assertEqual(set(alertas["Fila"]), set(diferencias.index))
        self.assertEqual(len(alertas), 10)
        self.assertEqual(set(alertas["Regla"]), {"Diferencia de suma"})

if __name__ == "__main__":
    unittest.main()