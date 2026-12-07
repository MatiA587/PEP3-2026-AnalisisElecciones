import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA, ORDEN_NIVELES


def unir_alertas(aritmeticas, outliers):
    """
    Une las alertas aritméticas y las de outliers en una sola tabla,
    ordenada de más grave a menos grave y, dentro de cada nivel, por
    número de fila. Reinicia el índice.

    Una misma acta puede aparecer varias veces si tiene alertas de
    ambas reglas. No modifica las entradas. Una alerta señala algo
    que debe revisarse; no demuestra irregularidades.
    """

    partes = [p for p in (aritmeticas, outliers) if not p.empty]

    if not partes:
        return pd.DataFrame(columns=COLUMNAS_ALERTA)

    unidas = pd.concat(partes, ignore_index=True)

    unidas["Orden"] = unidas["Nivel"].map(ORDEN_NIVELES)

    return (
        unidas
        .sort_values(["Orden", "Fila"], kind="stable")
        .drop(columns="Orden")
        .reset_index(drop=True)
    )