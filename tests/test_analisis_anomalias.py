import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scripts.analisis_anomalias import PARTIDOS, cargar_y_analizar


class AnalisisAnomaliasTests(unittest.TestCase):
    def crear_excel(self, ruta: Path):
        filas = []
        for i in range(9):
            fila = {
                "País": "Bolivia",
                "Departamento": "Cochabamba",
                "Provincia": "Cercado",
                "Municipio": "Cochabamba",
                "Localidad": "Centro",
                "Recinto": "Unidad Educativa",
                "Número Mesa": i + 1,
                "Código Mesa": f"0101001{i + 1}",
                "Elección": "Presidente y Vicepresidente",
                "Inscritos": 100,
                "Votos Válidos": 80,
                "Blancos": 5,
                "Nulos": 5,
                "Estado acta": "Computada",
            }
            for partido in PARTIDOS:
                fila[partido] = 0
            fila["CC"] = 80
            if i == 0:
                fila["Votos Válidos"] = 81  # diferencia aritmética intencional
            if i == 1:
                fila["Inscritos"] = 80  # total contabilizado superior a inscritos
            filas.append(fila)

        # Filas fuera del alcance: no deben entrar al análisis.
        exterior = dict(filas[0])
        exterior["País"] = "Argentina"
        legislativa = dict(filas[0])
        legislativa["Elección"] = "Diputados Uninominales"
        filas.extend([exterior, legislativa])
        pd.DataFrame(filas).to_excel(ruta, sheet_name="Data", index=False)

    def test_filtra_bolivia_y_presidenciales_y_detecta_reglas_aritmeticas(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "datos_prueba.xlsx"
            self.crear_excel(ruta)
            df, resumen, por_departamento = cargar_y_analizar(ruta)

        self.assertEqual(len(df), 9)
        self.assertTrue(df["País"].str.casefold().eq("bolivia").all())
        self.assertTrue(
            df["Elección"].str.casefold().eq("presidente y vicepresidente").all()
        )
        self.assertEqual(int(df["alerta_suma_votos"].sum()), 1)
        self.assertEqual(int(df["alerta_votos_superan_inscritos"].sum()), 1)
        self.assertEqual(len(resumen), 10)
        self.assertEqual(len(por_departamento), 1)

    def test_rechaza_archivo_sin_columnas_requeridas(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "incompleto.xlsx"
            pd.DataFrame({"País": ["Bolivia"]}).to_excel(
                ruta, sheet_name="Data", index=False
            )
            with self.assertRaisesRegex(ValueError, "Faltan columnas obligatorias"):
                cargar_y_analizar(ruta)


if __name__ == "__main__":
    unittest.main()
