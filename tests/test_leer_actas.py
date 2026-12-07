import io
import unittest

import pandas as pd

from src.datos.cargar import leer_actas


def crear_df():
    return pd.DataFrame([
        {"Código Mesa": 1, "Elección": "Presidente", "Municipio": "M1",
         "Inscritos": 300, "CC": 40, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 60, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": 100, "Blancos": 5, "Nulos": 5},
        {"Código Mesa": 2, "Elección": "Presidente", "Municipio": "M1",
         "Inscritos": 250, "CC": 30, "FPV": 0, "MTS": 0, "UCS": 0,
         "MAS - IPSP": 50, "21F": 0, "PDC": 0, "MNR": 0, "PAN-BOL": 0,
         "Votos Válidos": 80, "Blancos": 2, "Nulos": 3},
    ])


def csv_en_memoria(df):
    return io.BytesIO(df.to_csv(index=False).encode("utf-8-sig"))


def xlsx_en_memoria(df, hoja="Data"):
    buffer = io.BytesIO()
    df.to_excel(buffer, sheet_name=hoja, index=False)
    buffer.seek(0)
    return buffer


class TestLeerActas(unittest.TestCase):

    def test_lee_csv_desde_memoria(self):
        df = crear_df()
        resultado = leer_actas(csv_en_memoria(df), "actas.csv")
        pd.testing.assert_frame_equal(resultado, df, check_dtype=False)

    def test_lee_xlsx_desde_memoria(self):
        df = crear_df()
        resultado = leer_actas(xlsx_en_memoria(df), "actas.xlsx")
        pd.testing.assert_frame_equal(resultado, df, check_dtype=False)

    def test_extension_en_mayusculas(self):
        df = crear_df()
        resultado = leer_actas(csv_en_memoria(df), "ACTAS.CSV")
        self.assertEqual(len(resultado), 2)

    def test_extension_no_soportada(self):
        with self.assertRaises(ValueError):
            leer_actas(io.BytesIO(b"hola"), "actas.txt")

    def test_xlsx_sin_hoja_data_falla_con_mensaje_propio(self):
        archivo = xlsx_en_memoria(crear_df(), hoja="Otra")
        with self.assertRaises(ValueError) as contexto:
            leer_actas(archivo, "actas.xlsx")
        self.assertIn("Data", str(contexto.exception))

    def test_faltan_columnas_requeridas(self):
        df = crear_df().drop(columns=["Nulos", "PDC"])
        with self.assertRaises(ValueError) as contexto:
            leer_actas(csv_en_memoria(df), "actas.csv")
        self.assertIn("Nulos", str(contexto.exception))
        self.assertIn("PDC", str(contexto.exception))

    def test_conserva_texto_en_columna_numerica(self):
        df = crear_df()
        df["Nulos"] = df["Nulos"].astype(object)
        df.loc[0, "Nulos"] = "abc"
        resultado = leer_actas(csv_en_memoria(df), "actas.csv")
        self.assertIn("abc", resultado["Nulos"].tolist())


if __name__ == "__main__":
    unittest.main()