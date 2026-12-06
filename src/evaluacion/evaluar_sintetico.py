from pathlib import Path

import pandas as pd

from src.auditoria.alertas import generar_alertas
from src.evaluacion.metricas import evaluar_deteccion

RUTA_ORIGINAL = Path("data/raw/actas_eg_2019.xlsx")
RUTA_SINTETICO = Path("data/synthetic/actas_sinteticas.csv")
RUTA_REGISTRO = Path("data/synthetic/registro_anomalias.csv")


def main():
    """
    Evalúa si el sistema detecta las anomalías plantadas en el dataset
    sintético. Solo lee archivos; no modifica ninguno.
    """

    original = pd.read_excel(RUTA_ORIGINAL, sheet_name="Data")
    sintetico = pd.read_csv(RUTA_SINTETICO)
    registro = pd.read_csv(RUTA_REGISTRO)

    alertas_originales = generar_alertas(original)
    alertas_sinteticas = generar_alertas(sintetico)

    resultado = evaluar_deteccion(
        alertas_originales,
        alertas_sinteticas,
        registro,
        len(sintetico),
    )

    for clave, valor in resultado.items():
        print(f"{clave}: {valor}")

    print()
    print("Nota: las anomalías son sintéticas (plantadas por el equipo).")
    print("Estas métricas no son evidencia sobre irregularidades reales.")


if __name__ == "__main__":
    main()