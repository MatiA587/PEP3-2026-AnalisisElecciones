import unittest
import pandas as pd
from src.auditoria.validaciones import detectar_cero_votos_validos
from src.auditoria.validaciones import detectar_diferencias_votos
from src.auditoria.validaciones import revisar_identificacion_mesas
from src.auditoria.validaciones import detectar_valores_faltantes
from src.auditoria.validaciones import detectar_registros_duplicados
from src.auditoria.validaciones import detectar_datos_incompletos_votos
from src.auditoria.validaciones import detectar_valores_no_numericos


class TestDiferenciasVotos(unittest.TestCase):

    def crear_dataframe(self, votos_cc, votos_validos):
        datos = {
            "CC": [votos_cc],
            "FPV": [0],
            "MTS": [0],
            "UCS": [0],
            "MAS - IPSP": [20],
            "21F": [0],
            "PDC": [0],
            "MNR": [0],
            "PAN-BOL": [0],
            "Votos Válidos": [votos_validos]
        }

        return pd.DataFrame(datos)

    def test_detecta_diferencia_positiva(self):
        df = self.crear_dataframe(10, 35)

        resultado = detectar_diferencias_votos(df)

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Suma partidos calculada"], 30)
        self.assertEqual(resultado.iloc[0]["Diferencia"], 5)
        self.assertEqual(resultado.iloc[0]["Tipo de diferencia"], "Positiva")

    def test_detecta_diferencia_negativa(self):
        df = self.crear_dataframe(10, 25)

        resultado = detectar_diferencias_votos(df)

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Diferencia"], -5)
        self.assertEqual(resultado.iloc[0]["Tipo de diferencia"], "Negativa")

    def test_no_detecta_diferencia_si_coinciden(self):
        df = self.crear_dataframe(10, 30)

        resultado = detectar_diferencias_votos(df)

        self.assertEqual(len(resultado), 0)

    def test_excluye_registro_incompleto(self):
        df = self.crear_dataframe(10, 35)
        df.loc[0, "FPV"] = None

        resultado = detectar_diferencias_votos(df)

        self.assertEqual(len(resultado), 0)


if __name__ == "__main__":
    unittest.main()


    import unittest
import pandas as pd

from src.auditoria.validaciones import detectar_votos_superiores_inscritos


class TestVotosSuperioresInscritos(unittest.TestCase):

    def test_detecta_exceso_de_votos(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "Votos Válidos": [80],
            "Blancos": [15],
            "Nulos": [10]
        })

        resultado = detectar_votos_superiores_inscritos(df)

        self.assertEqual(len(resultado), 1)
        self.assertEqual(
            resultado.iloc[0]["Total votos contabilizados"], 105
        )
        self.assertEqual(
            resultado.iloc[0]["Votos excedentes"], 5
        )

    def test_no_detecta_total_menor_a_inscritos(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "Votos Válidos": [70],
            "Blancos": [10],
            "Nulos": [5]
        })

        resultado = detectar_votos_superiores_inscritos(df)

        self.assertTrue(resultado.empty)

    def test_no_detecta_total_igual_a_inscritos(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "Votos Válidos": [80],
            "Blancos": [10],
            "Nulos": [10]
        })

        resultado = detectar_votos_superiores_inscritos(df)

        self.assertTrue(resultado.empty)

    def test_excluye_registro_con_dato_faltante(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "Votos Válidos": [90],
            "Blancos": [10],
            "Nulos": [None]
        })

        resultado = detectar_votos_superiores_inscritos(df)

        self.assertTrue(resultado.empty)

    def test_excluye_valor_no_numerico(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "Votos Válidos": ["incorrecto"],
            "Blancos": [10],
            "Nulos": [5]
        })

        resultado = detectar_votos_superiores_inscritos(df)

        self.assertTrue(resultado.empty)


if __name__ == "__main__":
    unittest.main()


from src.auditoria.validaciones import detectar_valores_negativos


class TestValoresNegativos(unittest.TestCase):

    def test_detecta_inscritos_negativos(self):
        df = pd.DataFrame({
            "Inscritos": [-5],
            "CC": [0],
            "FPV": [0],
            "MTS": [0],
            "UCS": [0],
            "MAS - IPSP": [0],
            "21F": [0],
            "PDC": [0],
            "MNR": [0],
            "PAN-BOL": [0],
            "Votos Válidos": [0],
            "Blancos": [0],
            "Nulos": [0]
        })

        resultado = detectar_valores_negativos(df)

        self.assertEqual(len(resultado), 1)

    def test_no_detecta_valores_no_negativos(self):
        df = pd.DataFrame({
            "Inscritos": [100],
            "CC": [10],
            "FPV": [0],
            "MTS": [0],
            "UCS": [0],
            "MAS - IPSP": [50],
            "21F": [0],
            "PDC": [0],
            "MNR": [0],
            "PAN-BOL": [0],
            "Votos Válidos": [60],
            "Blancos": [20],
            "Nulos": [10]
        })

        resultado = detectar_valores_negativos(df)

        self.assertTrue(resultado.empty)

    def test_maneja_valor_no_numerico(self):
        df = pd.DataFrame({
        "Inscritos": [100, 200],
        "CC": ["sin dato", 10],
        "FPV": [0, 0],
        "MTS": [0, 0],
        "UCS": [0, 0],
        "MAS - IPSP": [50, 100],
        "21F": [0, 0],
        "PDC": [0, 0],
        "MNR": [0, 0],
        "PAN-BOL": [0, 0],
        "Votos Válidos": [50, 110],
        "Blancos": [20, 30],
        "Nulos": [10, 10]
    })

        resultado = detectar_valores_negativos(df)

        self.assertTrue(resultado.empty)



class TestCeroVotosValidos(unittest.TestCase):

    def crear_fila(self):
        return {
            "CC": 0,
            "FPV": 0,
            "MTS": 0,
            "UCS": 0,
            "MAS - IPSP": 0,
            "21F": 0,
            "PDC": 0,
            "MNR": 0,
            "PAN-BOL": 0,
            "Votos Válidos": 0
        }

    def test_detecta_cero_votos_validos(self):
        df = pd.DataFrame([self.crear_fila()])

        resultado = detectar_cero_votos_validos(df)

        self.assertEqual(len(resultado), 1)
        self.assertFalse(
            resultado.iloc[0]["Tiene votos partidarios"]
        )

    def test_detecta_votos_partidarios_con_cero_validos(self):
        fila = self.crear_fila()
        fila["CC"] = 3

        df = pd.DataFrame([fila])

        resultado = detectar_cero_votos_validos(df)

        self.assertTrue(
            resultado.iloc[0]["Tiene votos partidarios"]
        )

    def test_identifica_datos_partidarios_incompletos(self):
        fila = self.crear_fila()
        fila["CC"] = None

        df = pd.DataFrame([fila])

        resultado = detectar_cero_votos_validos(df)

        self.assertTrue(
            resultado.iloc[0]["Datos partidarios incompletos"]
        )

        self.assertTrue(
            pd.isna(resultado.iloc[0]["Suma partidos calculada"])
        )

    def test_excluye_registros_con_votos_validos(self):
        fila = self.crear_fila()
        fila["Votos Válidos"] = 15
        fila["CC"] = 15

        df = pd.DataFrame([fila])

        resultado = detectar_cero_votos_validos(df)

        self.assertEqual(len(resultado), 0)


class TestIdentificacionMesas(unittest.TestCase):

    def test_detecta_mesa_asociada_a_varias_elecciones(self):
        df = pd.DataFrame({
            "Código Mesa": [90341, 90341, 90342],
            "Elección": ["Presidencial", "Diputados", "Presidencial"]
        })

        resultado = revisar_identificacion_mesas(df)

        self.assertEqual(len(resultado), 2)
        self.assertTrue(
            (resultado["Código Mesa"] == 90341).all()
        )

    def test_no_detecta_mesa_con_una_sola_eleccion(self):
        df = pd.DataFrame({
            "Código Mesa": [90341, 90342],
            "Elección": ["Presidencial", "Presidencial"]
        })

        resultado = revisar_identificacion_mesas(df)

        self.assertEqual(len(resultado), 0)

    def test_devuelve_todas_las_filas_de_mesa_repetida(self):
        df = pd.DataFrame({
            "Código Mesa": [90341, 90341, 90341],
            "Elección": [
                "Presidencial",
                "Diputados",
                "Senadores"
            ]
        })

        resultado = revisar_identificacion_mesas(df)

        self.assertEqual(len(resultado), 3)

class TestValoresFaltantes(unittest.TestCase):

    def test_detecta_valores_faltantes(self):
        df = pd.DataFrame({
            "CC": [10, None],
            "FPV": [5, 3],
            "MTS": [None, None]
        })

        resultado = detectar_valores_faltantes(df)

        self.assertEqual(len(resultado), 2)

        faltantes_cc = resultado[
            resultado["Columna"] == "CC"
        ]

        self.assertEqual(
            faltantes_cc.iloc[0]["Cantidad de faltantes"], 1
        )

    def test_no_detecta_faltantes(self):
        df = pd.DataFrame({
            "CC": [10, 20],
            "FPV": [5, 3]
        })

        resultado = detectar_valores_faltantes(df)

        self.assertTrue(resultado.empty)

class TestRegistrosDuplicados(unittest.TestCase):

    def test_detecta_registros_duplicados(self):
        df = pd.DataFrame({
            "Código Mesa": [100, 101, 100],
            "CC": [10, 20, 10],
            "FPV": [5, 8, 5]
        })

        resultado = detectar_registros_duplicados(df)

        self.assertEqual(len(resultado), 2)

    def test_no_detecta_registros_duplicados(self):
        df = pd.DataFrame({
            "Código Mesa": [100, 101, 102],
            "CC": [10, 20, 30],
            "FPV": [5, 8, 9]
        })

        resultado = detectar_registros_duplicados(df)

        self.assertTrue(resultado.empty)


class TestDatosIncompletosVotos(unittest.TestCase):

    def crear_dataframe(self):
        return pd.DataFrame({
            "CC": [10, 5, 8],
            "FPV": [2, 3, 1],
            "MTS": [0, 0, 0],
            "UCS": [0, 0, 0],
            "MAS - IPSP": [20, 15, 12],
            "21F": [0, 0, 0],
            "PDC": [0, 0, 0],
            "MNR": [0, 0, 0],
            "PAN-BOL": [0, 0, 0],
            "Votos Válidos": [32, 23, 21]
        })

    def test_detecta_registro_incompleto(self):
        df = self.crear_dataframe()
        df.loc[0, "CC"] = None

        resultado = detectar_datos_incompletos_votos(df)

        self.assertEqual(len(resultado), 1)
        self.assertIn("CC", resultado.iloc[0]["Columnas faltantes"])

    def test_identifica_varias_columnas_faltantes(self):
        df = self.crear_dataframe()
        df.loc[1, "FPV"] = None
        df.loc[1, "Votos Válidos"] = None

        resultado = detectar_datos_incompletos_votos(df)

        self.assertEqual(len(resultado), 1)

        faltantes = resultado.iloc[0]["Columnas faltantes"]

        self.assertIn("FPV", faltantes)
        self.assertIn("Votos Válidos", faltantes)

    def test_no_detecta_registros_completos(self):
        df = self.crear_dataframe()

        resultado = detectar_datos_incompletos_votos(df)

        self.assertTrue(resultado.empty)


class TestDetectarValoresNoNumericos(unittest.TestCase):

    def crear_df_base(self):
        df = pd.DataFrame({
            "Inscritos": [200, 300, 250],
            "CC": [10, 20, 30],
            "Votos Válidos": [100, 150, 120],
            "Blancos": [5, 6, 7],
            "Nulos": [3, 4, 5],
        })
        return df.astype(object)
    
    def test_datos_limpios_devuelve_vacio(self):
        df = self.crear_df_base()
        resultado = detectar_valores_no_numericos(df)
        self.assertTrue(resultado.empty)
        self.assertEqual(
            list(resultado.columns),
            ["Fila", "Columna", "Valor original"]
        )

    def test_detecta_texto_en_columna_numerica(self):
        df = self.crear_df_base()
        df.loc[1, "Inscritos"] = "sin dato"
        resultado = detectar_valores_no_numericos(df)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado.iloc[0]["Fila"], 1)
        self.assertEqual(resultado.iloc[0]["Columna"], "Inscritos")
        self.assertEqual(resultado.iloc[0]["Valor original"], "sin dato")

    def test_detecta_varios_valores_invalidos(self):
        df = self.crear_df_base()
        df.loc[0, "CC"] = "abc"
        df.loc[2, "Nulos"] = "12,5x"
        resultado = detectar_valores_no_numericos(df)
        encontrados = set(zip(resultado["Fila"], resultado["Columna"]))
        self.assertEqual(encontrados, {(0, "CC"), (2, "Nulos")})

    def test_no_reporta_valores_faltantes(self):
        df = self.crear_df_base()
        df.loc[1, "CC"] = float("nan")
        resultado = detectar_valores_no_numericos(df)
        self.assertTrue(resultado.empty)

    def test_no_reporta_valores_negativos(self):
        df = self.crear_df_base()
        df.loc[1, "Blancos"] = -5
        resultado = detectar_valores_no_numericos(df)
        self.assertTrue(resultado.empty)

    def test_no_reporta_numeros_guardados_como_texto(self):
        df = self.crear_df_base()
        df["Inscritos"] = df["Inscritos"].astype(object)
        df.loc[0, "Inscritos"] = "150"
        resultado = detectar_valores_no_numericos(df)
        self.assertTrue(resultado.empty)

    def test_no_modifica_el_dataframe_original(self):
        df = self.crear_df_base()
        df.loc[1, "CC"] = "abc"
        copia = df.copy()
        detectar_valores_no_numericos(df)
        pd.testing.assert_frame_equal(df, copia)

    def test_ignora_columnas_ausentes(self):
        df = pd.DataFrame({"Otra columna": ["x", "y"]})
        resultado = detectar_valores_no_numericos(df)
        self.assertTrue(resultado.empty)