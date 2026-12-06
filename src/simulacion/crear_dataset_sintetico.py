import pandas as pd
from pathlib import Path

from src.simulacion.generar_anomalias import (
    seleccionar_actas_limpias,
    generar_diferencias,
    inyectar_diferencias,
)


def construir_dataset_sintetico(df, rangos, cantidad_por_rango):
    """
    Construye una copia sintética de `df` con anomalías de diferencia
    de suma plantadas, y el registro de cada modificación.

    `rangos` es una lista de tuplas (minimo, maximo, semilla). Para cada
    rango se plantan `cantidad_por_rango` diferencias, con magnitud entre
    minimo y maximo. Las anomalías se plantan solo en actas que no
    tenían ninguna alerta en el original, y ninguna acta se usa dos
    veces: cada rango trabaja con las actas que dejó libres el anterior.

    Devuelve (sintetico, registro). El conjunto original no se modifica.
    Si no hay actas suficientes, se propaga el ValueError de
    `generar_diferencias`.

    Las anomalías plantadas son sintéticas: detectarlas no dice nada
    sobre irregularidades reales.
    """

    libres = seleccionar_actas_limpias(df)

    acumuladas = {}

    for minimo, maximo, semilla in rangos:
        diferencias = generar_diferencias(
            df, libres, cantidad_por_rango, minimo, maximo, semilla
        )

        for fila, diferencia in diferencias.items():
            acumuladas[fila] = diferencia

        libres = libres.difference(diferencias.index)

    todas = pd.Series(acumuladas, dtype="int64")

    return inyectar_diferencias(df, todas)

RUTA_ORIGINAL = Path("data/raw/actas_eg_2019.xlsx")
CARPETA_SALIDA = Path("data/synthetic")
RANGOS = [(1, 2, 42), (3, 20, 43), (21, 60, 44)]
CANTIDAD_POR_RANGO = 100


def main():
    """
    Genera el dataset sintético a partir del Excel oficial y guarda
    el resultado y su registro de modificaciones en data/synthetic.

    El Excel original solo se lee, nunca se modifica.
    """

    df = pd.read_excel(RUTA_ORIGINAL, sheet_name="Data")

    sintetico, registro = construir_dataset_sintetico(
        df, RANGOS, CANTIDAD_POR_RANGO
    )

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

    sintetico.to_csv(
        CARPETA_SALIDA / "actas_sinteticas.csv",
        index=False,
        encoding="utf-8-sig"
    )
    registro.to_csv(
        CARPETA_SALIDA / "registro_anomalias.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Actas sintéticas: {len(sintetico)}")
    print(f"Anomalías plantadas: {len(registro)}")


if __name__ == "__main__":
    main()