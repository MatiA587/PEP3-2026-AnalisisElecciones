import unittest
import pandas as pd

from src.simulacion.generar_anomalias import seleccionar_actas_limpias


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


if __name__ == "__main__":
    unittest.main()