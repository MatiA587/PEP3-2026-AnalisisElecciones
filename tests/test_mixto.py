import unittest

import pandas as pd

from src.simulacion.generar_anomalias import (
    construir_dataset_mixto,
    PARTIDOS,
)


def crear_df(cantidad=400):
    filas = []
    for i in range(cantidad):
        fila = {p: 0 for p in PARTIDOS}
        fila["CC"] = 40
        fila["MAS - IPSP"] = 60
        fila.update({
            "Código Mesa": 1000 + i,
            "Elección": "Presidente",
            "Municipio": "M1",
            "Inscritos": 300,
            "Votos Válidos": 100,
            "Blancos": 5,
            "Nulos": 5,
        })
        filas.append(fila)
    return pd.DataFrame(filas)


TIPOS = {"Trasvase de votos", "Cero votos válidos",
         "Exceso sobre inscritos", "Diferencia de suma"}


class TestConstruirDatasetMixto(unittest.TestCase):

    def test_cantidad_por_tipo_y_actas_distintas(self):
        df = crear_df()
        _, registro = construir_dataset_mixto(df, list(df.index), 10, 42)
        por_acta = registro.drop_duplicates("Fila")
        self.assertEqual(len(por_acta), 40)
        conteo = por_acta["Tipo de anomalía"].value_counts().to_dict()
        self.assertEqual(set(conteo), TIPOS)
        self.assertTrue(all(v == 10 for v in conteo.values()))

    def test_ninguna_acta_tiene_dos_tipos(self):
        df = crear_df()
        _, registro = construir_dataset_mixto(df, list(df.index), 10, 42)
        tipos = registro.groupby("Fila")["Tipo de anomalía"].nunique()
        self.assertTrue((tipos == 1).all())

    def test_solo_usa_las_candidatas(self):
        df = crear_df()
        candidatas = list(range(100, 300))
        _, registro = construir_dataset_mixto(df, candidatas, 10, 42)
        self.assertTrue(set(registro["Fila"]).issubset(set(candidatas)))

    def test_es_reproducible(self):
        df = crear_df()
        a = construir_dataset_mixto(df, list(df.index), 10, 42)
        b = construir_dataset_mixto(df, list(df.index), 10, 42)
        pd.testing.assert_frame_equal(a[0], b[0])
        pd.testing.assert_frame_equal(a[1], b[1])

    def test_el_registro_coincide_con_los_cambios(self):
        df = crear_df()
        nuevo, registro = construir_dataset_mixto(
            df, list(df.index), 10, 42)
        for _, c in registro.iterrows():
            self.assertEqual(df.at[c["Fila"], c["Columna"]],
                             c["Valor original"])
            self.assertEqual(nuevo.at[c["Fila"], c["Columna"]],
                             c["Valor nuevo"])
        celdas = registro[["Fila", "Columna"]].drop_duplicates()
        cambiadas = int((nuevo != df).sum().sum())
        self.assertEqual(cambiadas, len(celdas))

    def test_rechaza_si_faltan_actas(self):
        df = crear_df(20)
        with self.assertRaises(ValueError):
            construir_dataset_mixto(df, list(df.index), 10, 42)

    def test_cantidad_cero(self):
        df = crear_df(50)
        nuevo, registro = construir_dataset_mixto(
            df, list(df.index), 0, 42)
        pd.testing.assert_frame_equal(nuevo, df)
        self.assertTrue(registro.empty)

    def test_no_modifica_el_original(self):
        df = crear_df()
        copia = df.copy()
        construir_dataset_mixto(df, list(df.index), 10, 42)
        pd.testing.assert_frame_equal(df, copia)


if __name__ == "__main__":
    unittest.main()