import pandas as pd

COLUMNAS_COMPARACION = ["Fila", "Columna", "Valor A", "Valor B"]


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