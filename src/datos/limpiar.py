import pandas as pd

COLUMNAS_NUMERICAS = [
    "Inscritos",
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL",
    "Votos Válidos", "Blancos", "Nulos",
]


def limpiar_actas(df):
    """
    Limpieza mínima y no destructiva de un conjunto de actas.

    - Quita espacios al inicio y fin de todas las columnas de texto.
    - Convierte a número las columnas de cantidades; lo que no se pueda
      convertir pasa a NaN (se pierde el texto original, por eso la
      validación de valores no numéricos debe correr ANTES sobre el
      dato crudo).

    No elimina ni reordena filas o columnas, no rellena vacíos y no
    corrige valores. Devuelve una copia; el original no se modifica.
    """

    limpio = df.copy()

    for columna in limpio.columns:
        if columna in COLUMNAS_NUMERICAS:
            continue
        if (pd.api.types.is_object_dtype(limpio[columna])
                or pd.api.types.is_string_dtype(limpio[columna])):
            limpio[columna] = limpio[columna].apply(
                lambda v: v.strip() if isinstance(v, str) else v
            )

    for columna in COLUMNAS_NUMERICAS:
        if columna in limpio.columns:
            limpio[columna] = pd.to_numeric(
                limpio[columna], errors="coerce"
            )

    return limpio