import pandas as pd

COLUMNAS_COMPARACION = ["Fila", "Columna", "Valor A", "Valor B"]

CLAVE_MESA = ["Código Mesa", "Elección"]

def comparar_datasets(a, b):
    """
    Devuelve las celdas que difieren entre dos conjuntos de actas
    (Fila, Columna, Valor A, Valor B), alineados por posición de fila.

    Exige el mismo número de filas y las mismas columnas (ValueError
    si no). Dos NaN en la misma celda cuentan como iguales. Conserva
    las etiquetas de fila de `a`. No modifica ninguna entrada.
    """

    if len(a) != len(b):
        raise ValueError(
            f"Distinto número de filas: {len(a)} frente a {len(b)}."
        )

    if set(a.columns) != set(b.columns):
        raise ValueError("Los conjuntos tienen columnas distintas.")

    b = b[list(a.columns)]

    valores_a = a.reset_index(drop=True)
    valores_b = b.reset_index(drop=True)

    registros = []

    for columna in a.columns:
        col_a = valores_a[columna]
        col_b = valores_b[columna]

        distintas = ~((col_a == col_b) | (col_a.isna() & col_b.isna()))

        for posicion in distintas.index[distintas]:
            registros.append({
                "Fila": a.index[posicion],
                "Columna": columna,
                "Valor A": col_a.iat[posicion],
                "Valor B": col_b.iat[posicion],
            })

    resultado = pd.DataFrame(registros, columns=COLUMNAS_COMPARACION)

    if resultado.empty:
        return resultado

    orden = {c: i for i, c in enumerate(a.columns)}
    resultado["_orden"] = resultado["Columna"].map(orden)

    return (
        resultado
        .sort_values(["Fila", "_orden"], kind="stable")
        .drop(columns="_orden")
        .reset_index(drop=True)
    )

def comparar_por_clave(a, b, claves=CLAVE_MESA):
    """
    Compara dos conjuntos de actas alineando por clave (por defecto
    Código Mesa + Elección), no por posición ni por orden.

    Devuelve (diferencias, solo_a, solo_b):
    - diferencias: claves + Columna, Valor A, Valor B, solo de mesas
      presentes en ambos conjuntos.
    - solo_a / solo_b: claves de mesas que están únicamente en A o en B.

    Compara solo las columnas presentes en ambos (menos las claves).
    Dos NaN cuentan como iguales. ValueError si falta una columna clave
    o si la clave está duplicada en alguno. No modifica las entradas.
    """

    claves = list(claves)

    for nombre, tabla in (("A", a), ("B", b)):
        faltantes = [c for c in claves if c not in tabla.columns]
        if faltantes:
            raise ValueError(
                f"Falta la columna clave {faltantes} en el conjunto {nombre}."
            )
        if tabla.duplicated(subset=claves).any():
            raise ValueError(
                f"La clave está duplicada en el conjunto {nombre}."
            )

    columnas = [
        c for c in a.columns if c in b.columns and c not in claves
    ]

    columnas_resultado = claves + ["Columna", "Valor A", "Valor B"]

    a_idx = a.set_index(claves)
    b_idx = b.set_index(claves)

    solo_a = a_idx.index.difference(b_idx.index).to_frame(index=False)
    solo_b = b_idx.index.difference(a_idx.index).to_frame(index=False)
    solo_a = solo_a.reindex(columns=claves)
    solo_b = solo_b.reindex(columns=claves)

    comunes = a_idx.index.intersection(b_idx.index)
    valores_a = a_idx.loc[comunes, columnas]
    valores_b = b_idx.loc[comunes, columnas]

    registros = []

    for columna in columnas:
        col_a = valores_a[columna]
        col_b = valores_b[columna]

        distintas = ~((col_a == col_b) | (col_a.isna() & col_b.isna()))

        for posicion in range(len(distintas)):
            if distintas.iat[posicion]:
                clave = comunes[posicion]
                if len(claves) == 1:
                    clave = (clave,)
                registro = dict(zip(claves, clave))
                registro["Columna"] = columna
                registro["Valor A"] = col_a.iat[posicion]
                registro["Valor B"] = col_b.iat[posicion]
                registros.append(registro)

    diferencias = pd.DataFrame(registros, columns=columnas_resultado)

    if not diferencias.empty:
        orden = {c: i for i, c in enumerate(columnas)}
        diferencias["_orden"] = diferencias["Columna"].map(orden)
        diferencias = (
            diferencias
            .sort_values(claves + ["_orden"], kind="stable")
            .drop(columns="_orden")
            .reset_index(drop=True)
        )

    return diferencias, solo_a, solo_b