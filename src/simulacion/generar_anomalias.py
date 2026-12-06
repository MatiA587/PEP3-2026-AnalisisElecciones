import pandas as pd

from src.auditoria.alertas import generar_alertas


def seleccionar_actas_limpias(df):
    """
    Devuelve las etiquetas de fila de las actas que NO generan
    ninguna alerta en el conjunto de datos original.

    Es la línea base para la simulación: las anomalías sintéticas
    se inyectan solo en estas actas, de modo que cualquier alerta
    posterior se pueda atribuir a la modificación introducida.
    """

    alertas = generar_alertas(df)

    filas_con_alerta = list(set(alertas["Fila"]))

    return df.index[~df.index.isin(filas_con_alerta)]