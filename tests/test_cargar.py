import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.datos.cargar import cargar_actas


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


class TestCargarActas(unittest.TestCase):

    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.ruta = Path(self.carpeta.name)

    def tearDown(self):
        self.carpeta.cleanup()

    def test_carga_csv(self):
        df = crear_df()
        archivo = self.ruta / "actas.csv"
        df.to_csv(archivo, index=False, encoding="utf-8-sig")
        resultado = cargar_actas(archivo)
        pd.testing.assert_frame_equal(resultado, df, check_dtype=False)

    def test_csv_conserva_tildes_en_los_nombres(self):
        archivo = self.ruta / "actas.csv"
        crear_df().to_csv(archivo, index=False, encoding="utf-8-sig")
        resultado = cargar_actas(archivo)
        self.assertIn("Votos Válidos", resultado.columns)
        self.assertIn("Código Mesa", resultado.columns)

    def test_carga_xlsx_hoja_data(self):
        df = crear_df()
        archivo = self.ruta / "actas.xlsx"
        df.to_excel(archivo, sheet_name="Data", index=False)
        resultado = cargar_actas(archivo)
        pd.testing.assert_frame_equal(resultado, df, check_dtype=False)

    def test_xlsx_sin_hoja_data_falla(self):
        archivo = self.ruta / "actas.xlsx"
        crear_df().to_excel(archivo, sheet_name="Otra", index=False)
        with self.assertRaises(ValueError):
            cargar_actas(archivo)

    def test_extension_no_soportada(self):
        archivo = self.ruta / "actas.txt"
        archivo.write_text("hola")
        with self.assertRaises(ValueError):
            cargar_actas(archivo)

    def test_archivo_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            cargar_actas(self.ruta / "no_existe.csv")

    def test_faltan_columnas_requeridas(self):
        archivo = self.ruta / "actas.csv"
        crear_df().drop(columns=["Nulos", "PDC"]).to_csv(
            archivo, index=False, encoding="utf-8-sig"
        )
        with self.assertRaises(ValueError) as contexto:
            cargar_actas(archivo)
        self.assertIn("Nulos", str(contexto.exception))
        self.assertIn("PDC", str(contexto.exception))

    def test_acepta_texto_y_path(self):
        archivo = self.ruta / "actas.csv"
        crear_df().to_csv(archivo, index=False, encoding="utf-8-sig")
        a = cargar_actas(str(archivo))
        b = cargar_actas(archivo)
        pd.testing.assert_frame_equal(a, b)


if __name__ == "__main__":
    unittest.main()