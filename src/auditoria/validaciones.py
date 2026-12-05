import pandas as pd

def detectar_valores_faltantes(df):
    
    """
    Detecta los valores faltantes en cada columna del conjunto de datos.
    """

    faltantes = df.isnull().sum()

    resultado = faltantes[faltantes > 0].reset_index()

    resultado.columns = ["Columna", "Cantidad de faltantes"]

    return resultado

def detectar_registros_duplicados(df):
    """
    Detecta registros completamente duplicados en el conjunto de datos.
    """

    duplicados = df[df.duplicated(keep=False)].copy()

    return duplicados


def detectar_diferencias_votos(df):
    """
    Detecta diferencias entre votos partidarios y votos válidos,
    excluyendo registros incompletos de esta comparación.
    """

    columnas_partidos = [
        "CC",
        "FPV",
        "MTS",
        "UCS",
        "MAS - IPSP",
        "21F",
        "PDC",
        "MNR",
        "PAN-BOL"
    ]

    columnas_revision = columnas_partidos + ["Votos Válidos"]

    # Separar registros completos e incompletos
    completos = df[columnas_revision].notna().all(axis=1)

    df_completo = df.loc[completos].copy()

    suma_partidos = df_completo[columnas_partidos].sum(axis=1)

    diferencias = df_completo[
        suma_partidos != df_completo["Votos Válidos"]
    ].copy()

    diferencias["Suma partidos calculada"] = suma_partidos[
        suma_partidos != df_completo["Votos Válidos"]
    ]

    diferencias["Diferencia"] = (
    diferencias["Votos Válidos"]
    - diferencias["Suma partidos calculada"]
)

    diferencias["Tipo de diferencia"] = diferencias["Diferencia"].apply(
    lambda x: "Positiva" if x > 0 else "Negativa"
)

    return diferencias


def detectar_datos_incompletos_votos(df):
    """
    Identifica registros con datos faltantes en columnas
    necesarias para comprobar la consistencia de los votos.
    """

    columnas_revision = [
        "CC",
        "FPV",
        "MTS",
        "UCS",
        "MAS - IPSP",
        "21F",
        "PDC",
        "MNR",
        "PAN-BOL",
        "Votos Válidos"
    ]

    incompletos = df[
        df[columnas_revision].isna().any(axis=1)
    ].copy()

    incompletos["Columnas faltantes"] = (
        df[columnas_revision]
        .isna()
        .apply(
            lambda fila: ", ".join(fila.index[fila]),
            axis=1
        )
        .loc[incompletos.index]
    )

    return incompletos




def detectar_votos_superiores_inscritos(df):
    """
    Detecta registros donde los votos válidos, blancos y nulos
    superan los inscritos.

    Excluye de la comparación filas con datos ausentes
    o no numéricos en las columnas requeridas.
    """

    columnas = [
        "Inscritos",
        "Votos Válidos",
        "Blancos",
        "Nulos"
    ]

    datos = df[columnas].apply(
        pd.to_numeric,
        errors="coerce"
    )

    completos = datos.notna().all(axis=1)

    total_votos = (
        datos["Votos Válidos"]
        + datos["Blancos"]
        + datos["Nulos"]
    )

    mascara = (
        completos
        & (total_votos > datos["Inscritos"])
    )

    inconsistencias = df.loc[mascara].copy()

    inconsistencias["Total votos contabilizados"] = (
        total_votos.loc[mascara]
    )

    inconsistencias["Votos excedentes"] = (
        total_votos.loc[mascara]
        - datos.loc[mascara, "Inscritos"]
    )

    return inconsistencias




def detectar_valores_negativos(df):
    """
    Detecta registros con valores negativos en columnas
    relacionadas con cantidades de votos e inscritos.

    Los valores no numéricos se convierten temporalmente
    en NaN para evitar errores durante la comparación.
    """

    columnas_numericas = [
        "Inscritos",
        "CC",
        "FPV",
        "MTS",
        "UCS",
        "MAS - IPSP",
        "21F",
        "PDC",
        "MNR",
        "PAN-BOL",
        "Votos Válidos",
        "Blancos",
        "Nulos"
    ]

    datos = df[columnas_numericas].apply(
        pd.to_numeric,
        errors="coerce"
    )

    mascara = (datos < 0).any(axis=1)

    negativos = df.loc[mascara].copy()

    return negativos



def detectar_cero_votos_validos(df):
    """
    Detecta registros con cero votos válidos.
    Identifica si existen votos partidarios y señala datos incompletos.
    """

    columnas_partidos = [
        "CC",
        "FPV",
        "MTS",
        "UCS",
        "MAS - IPSP",
        "21F",
        "PDC",
        "MNR",
        "PAN-BOL"
    ]

    suma_partidos = df[columnas_partidos].sum(axis=1)

    registros = df[
        df["Votos Válidos"] == 0
    ].copy()

    datos_partidos = registros[columnas_partidos]

    registros["Datos partidarios incompletos"] = (
        datos_partidos.isnull().any(axis=1)
    )

    registros["Suma partidos calculada"] = (
        datos_partidos.sum(axis=1, min_count=len(columnas_partidos))
    )

    registros["Tiene votos partidarios"] = (
        registros["Suma partidos calculada"] > 0
    )

    return registros


def revisar_identificacion_mesas(df):
    """
    Identifica códigos de mesa asociados a más de un tipo
    de elección para facilitar su revisión.
    """

    elecciones_por_mesa = (
        df.groupby("Código Mesa")["Elección"]
        .nunique()
    )

    mesas_con_varias_elecciones = elecciones_por_mesa[
        elecciones_por_mesa > 1
    ].index

    registros = df[
        df["Código Mesa"].isin(mesas_con_varias_elecciones)
    ].copy()

    return registros

def detectar_valores_no_numericos(df):
    """
    Detecta celdas con texto u otros valores que no pueden
    interpretarse como número en columnas que deberían ser numéricas.

    No reporta valores faltantes (NaN) ni valores negativos:
    esos casos tienen sus propias validaciones.

    Devuelve un DataFrame con una fila por celda inválida:
    Fila, Columna y Valor original.
    """

    columnas_numericas = [
        "Inscritos",
        "CC",
        "FPV",
        "MTS",
        "UCS",
        "MAS - IPSP",
        "21F",
        "PDC",
        "MNR",
        "PAN-BOL",
        "Votos Válidos",
        "Blancos",
        "Nulos"
    ]

    columnas_resultado = ["Fila", "Columna", "Valor original"]

    # Solo revisamos las columnas que existan en este DataFrame
    columnas_presentes = [
        c for c in columnas_numericas if c in df.columns
    ]

    originales = df[columnas_presentes]

    convertidos = originales.apply(
        pd.to_numeric,
        errors="coerce"
    )

    # No numérico = ahora es NaN, pero antes NO era nulo
    mascara = convertidos.isna() & originales.notna()

    registros = []

    for columna in columnas_presentes:
        for fila in originales.index[mascara[columna]]:
            registros.append({
                "Fila": fila,
                "Columna": columna,
                "Valor original": originales.at[fila, columna]
            })

    return pd.DataFrame(registros, columns=columnas_resultado)
