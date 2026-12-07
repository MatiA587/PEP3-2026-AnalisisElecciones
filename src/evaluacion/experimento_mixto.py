from pathlib import Path

import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.auditoria.outliers import alertas_outliers_partido
from src.datos.cargar import cargar_actas
from src.simulacion.generar_anomalias import (
    seleccionar_actas_limpias,
    construir_dataset_mixto,
)

RUTA_ORIGINAL = Path("data/raw/actas_eg_2019.xlsx")
CARPETA = Path("data/synthetic")
CANTIDAD = 100
SEMILLA = 42
UMBRAL = 3.5


def main():
    original = cargar_actas(RUTA_ORIGINAL)

    arit_orig = generar_alertas(original)
    out_orig = alertas_outliers_partido(original, umbral=UMBRAL)

    candidatas = seleccionar_actas_limpias(original).difference(
        pd.Index(out_orig["Fila"].unique())
    )

    sintetico, registro = construir_dataset_mixto(
        original, candidatas, CANTIDAD, SEMILLA
    )

    CARPETA.mkdir(parents=True, exist_ok=True)
    sintetico.to_csv(CARPETA / "actas_sinteticas_mixto.csv",
                     index=False, encoding="utf-8-sig")
    registro.to_csv(CARPETA / "registro_anomalias_mixto.csv",
                    index=False, encoding="utf-8-sig")

    arit = set(generar_alertas(sintetico)["Fila"])
    out = set(alertas_outliers_partido(sintetico, umbral=UMBRAL)["Fila"])

    por_acta = registro.drop_duplicates("Fila")
    print(f"Candidatas: {len(candidatas)}  Actas plantadas: {len(por_acta)}")
    print(f"{'Tipo':<24}{'Aritm.':>8}{'Outlier':>9}{'Ambas':>7}{'Total':>7}")

    for tipo, grupo in por_acta.groupby("Tipo de anomalía"):
        filas = set(grupo["Fila"])
        a = len(filas & arit)
        o = len(filas & out)
        c = len(filas & (arit | out))
        print(f"{tipo:<24}{a:>8}{o:>9}{c:>7}{len(filas):>7}")

    todas = set(por_acta["Fila"])
    print(f"Recall combinado global: "
          f"{len(todas & (arit | out)) / len(todas):.3f}")
    print()
    print("Nota: anomalías sintéticas plantadas por el equipo; "
          "no son evidencia sobre irregularidades reales.")


if __name__ == "__main__":
    main()