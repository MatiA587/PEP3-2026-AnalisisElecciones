import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA

COLUMNAS_CANTIDADES = [
    "Inscritos", "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL", "Votos Válidos", "Blancos", "Nulos",
]

COLUMNAS_PARTIDOS_Y_VALIDOS = [
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL", "Votos Válidos",
]


def _alerta(fila, acta, regla, nivel, detalle):
    return {
        "Fila": fila,
        "Código Mesa": acta["Código Mesa"],
        "Elección": acta["Elección"],
        "Regla": regla,
        "Nivel": nivel,
        "Detalle": detalle,
    }


def alertas_no_numericos(crudo):
    """
    Una alerta (Moderado) por acta con texto en columnas de cantidades.
    Necesita el dato CRUDO: tras limpiar, el texto pasa a NaN.
    No reporta celdas vacías. Una alerta no demuestra fraude.
    """

    columnas = [c for c in COLUMNAS_CANTIDADES if c in crudo.columns]
    originales = crudo[columnas]
    convertidos = originales.apply(pd.to_numeric, errors="coerce")
    mascara = convertidos.isna() & originales.notna()

    registros = []

    for fila in crudo.index[mascara.any(axis=1)]:
        celdas = [
            f"{c} = '{originales.at[fila, c]}'"
            for c in columnas if mascara.at[fila, c]
        ]
        registros.append(_alerta(
            fila, crudo.loc[fila], "Valor no numérico", "Moderado",
            "Valores no numéricos: " + ", ".join(celdas),
        ))

    return pd.DataFrame(registros, columns=COLUMNAS_ALERTA)


def alertas_negativos(df):
    """
    Una alerta (Alto) por acta con valores negativos en columnas de
    cantidades. Ignora texto y vacíos. Una alerta no demuestra fraude.
    """

    columnas = [c for c in COLUMNAS_CANTIDADES if c in df.columns]
    datos = df[columnas].apply(pd.to_numeric, errors="coerce")
    mascara = datos < 0

    registros = []

    for fila in df.index[mascara.any(axis=1)]:
        celdas = [
            f"{c} = {int(datos.at[fila, c])}"
            for c in columnas if mascara.at[fila, c]
        ]
        registros.append(_alerta(
            fila, df.loc[fila], "Valor negativo", "Alto",
            "Valores negativos: " + ", ".join(celdas),
        ))

    return pd.DataFrame(registros, columns=COLUMNAS_ALERTA)


def alertas_incompletos(df):
    """
    Una alerta (Informativo) por acta con valores vacíos en los partidos
    o en Votos Válidos. Inscritos, Blancos y Nulos no cuentan.
    Una alerta no demuestra fraude.
    """

    columnas = [c for c in COLUMNAS_PARTIDOS_Y_VALIDOS if c in df.columns]
    vacios = df[columnas].isna()

    registros = []

    for fila in df.index[vacios.any(axis=1)]:
        faltantes = [c for c in columnas if vacios.at[fila, c]]
        registros.append(_alerta(
            fila, df.loc[fila], "Datos incompletos", "Informativo",
            "Columnas vacías: " + ", ".join(faltantes),
        ))

    return pd.DataFrame(registros, columns=COLUMNAS_ALERTA)