import pandas as pd

from src.auditoria.alertas import generar_alertas

COLUMNAS_REGISTRO = [
    "Fila",
    "Columna",
    "Valor original",
    "Valor nuevo",
    "Tipo de anomalía",
    "Regla esperada"
]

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

def inyectar_diferencia_suma(df, filas, diferencia):
    """
    Introduce una diferencia de suma en las actas indicadas, sumando
    `diferencia` (positiva o negativa) a la columna Votos Válidos.

    Devuelve una copia modificada del conjunto de datos y un registro
    con cada cambio realizado. El conjunto original no se modifica.

    Se rechaza una diferencia de 0 (no sería una anomalía) y cualquier
    cambio que deje Votos Válidos en 0 o negativo, porque eso activaría
    otras reglas y confundiría la evaluación.
    """

    if diferencia == 0:
        raise ValueError(
            "La diferencia no puede ser 0: no sería una anomalía."
        )

    nuevo = df.copy()
    registros = []

    for fila in filas:
        original = nuevo.at[fila, "Votos Válidos"]
        valor_nuevo = original + diferencia

        if valor_nuevo <= 0:
            raise ValueError(
                f"La fila {fila} quedaría con {valor_nuevo} votos "
                f"válidos; debe quedar mayor que 0."
            )

        nuevo.at[fila, "Votos Válidos"] = valor_nuevo

        registros.append({
            "Fila": fila,
            "Columna": "Votos Válidos",
            "Valor original": int(original),
            "Valor nuevo": int(valor_nuevo),
            "Tipo de anomalía": "Diferencia de suma",
            "Regla esperada": "Diferencia de suma"
        })

    return nuevo, pd.DataFrame(registros, columns=COLUMNAS_REGISTRO)

def filas_aptas_diferencia_suma(df, filas, diferencia):
    """
    De las filas candidatas, devuelve las que soportan una diferencia
    de suma sin activar otras reglas de alerta.

    Una fila es apta si, tras sumar `diferencia` a Votos Válidos:
    1. Votos Válidos sigue siendo mayor que 0.
    2. Votos Válidos + Blancos + Nulos no supera a los Inscritos
       (la lectura más estricta, que evita las dos variantes de la
       regla de votos superiores a inscritos).

    Conserva el orden y las etiquetas de las filas recibidas.
    """

    columnas = ["Inscritos", "Votos Válidos", "Blancos", "Nulos"]

    datos = df.loc[list(filas), columnas]

    validos_nuevos = datos["Votos Válidos"] + diferencia

    total_nuevo = (
        validos_nuevos
        + datos["Blancos"]
        + datos["Nulos"]
    )

    aptas = (validos_nuevos > 0) & (total_nuevo <= datos["Inscritos"])

    return datos[aptas].index