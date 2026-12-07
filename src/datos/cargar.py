from pathlib import Path

import pandas as pd

HOJA_EXCEL = "Data"

COLUMNAS_REQUERIDAS = [
    "Código Mesa", "Elección", "Municipio", "Inscritos",
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL",
    "Votos Válidos", "Blancos", "Nulos",
]


def cargar_actas(ruta):
    """
    Carga un archivo de actas en formato Excel (.xlsx, hoja "Data")
    o CSV (.csv) y comprueba que existan las columnas necesarias.

    Acepta texto o Path. Lanza FileNotFoundError si el archivo no
    existe y ValueError si la extensión no es soportada, falta la hoja
    "Data" o faltan columnas requeridas.

    Solo lee; no modifica el archivo.
    """

    ruta = Path(ruta)

    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")

    extension = ruta.suffix.lower()

    if extension == ".csv":
        df = pd.read_csv(ruta, encoding="utf-8-sig")
    elif extension == ".xlsx":
        try:
            df = pd.read_excel(ruta, sheet_name=HOJA_EXCEL)
        except ValueError as error:
            raise ValueError(
                f'El archivo no tiene la hoja "{HOJA_EXCEL}".'
            ) from error
    else:
        raise ValueError(
            f"Formato no soportado: {extension}. Use .csv o .xlsx."
        )

    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]

    if faltantes:
        raise ValueError(
            "Faltan columnas requeridas: " + ", ".join(faltantes)
        )

    return df