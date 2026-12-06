import pandas as pd
import numpy as np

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

def elegir_filas_aleatorias(filas, cantidad, semilla):
    """
    Elige `cantidad` filas distintas entre las candidatas, de forma
    aleatoria pero reproducible: la misma semilla da siempre el mismo
    resultado.

    Las candidatas se ordenan antes de elegir, de modo que el resultado
    no depende del orden en que se reciban. Devuelve una lista de
    etiquetas ordenada de menor a mayor.
    """

    ordenadas = sorted(filas)

    if cantidad > len(ordenadas):
        raise ValueError(
            f"No se pueden elegir {cantidad} filas: "
            f"solo hay {len(ordenadas)} disponibles."
        )

    if cantidad == 0:
        return []

    generador = np.random.default_rng(semilla)

    posiciones = generador.choice(
        len(ordenadas),
        size=cantidad,
        replace=False
    )

    return [ordenadas[i] for i in sorted(posiciones)]

def generar_diferencias(df, candidatas, cantidad, minimo, maximo, semilla):
    """
    Genera una diferencia de suma aleatoria para cada una de `cantidad`
    actas elegidas entre las candidatas.

    La magnitud de cada diferencia está entre `minimo` y `maximo`, y su
    signo se sortea entre los que son posibles para esa acta:

    - Positiva: hasta el margen (Inscritos - total de votos), para no
      superar los inscritos.
    - Negativa: hasta Votos Válidos - 1, para que Votos Válidos siga
      siendo mayor que 0.

    Las actas donde no cabe ni la diferencia mínima, en ningún sentido,
    no son elegibles. Devuelve una serie (fila -> diferencia) ordenada
    por fila. Es reproducible con la misma semilla.
    """

    if minimo < 1 or maximo < minimo:
        raise ValueError(
            "El rango debe cumplir 1 <= minimo <= maximo."
        )

    ordenadas = sorted(candidatas)

    datos = df.loc[
        ordenadas,
        ["Inscritos", "Votos Válidos", "Blancos", "Nulos"]
    ]

    total = datos["Votos Válidos"] + datos["Blancos"] + datos["Nulos"]
    margen = datos["Inscritos"] - total

    tope_positivo = margen.clip(upper=maximo)
    tope_negativo = (datos["Votos Válidos"] - 1).clip(upper=maximo)

    caben_positivas = tope_positivo >= minimo
    caben_negativas = tope_negativo >= minimo

    elegibles = datos.index[caben_positivas | caben_negativas]

    if cantidad > len(elegibles):
        raise ValueError(
            f"No se pueden elegir {cantidad} actas: "
            f"solo {len(elegibles)} admiten esta diferencia."
        )

    if cantidad == 0:
        return pd.Series(dtype="int64")

    filas = elegir_filas_aleatorias(elegibles, cantidad, semilla)

    # Flujo aleatorio distinto al de la selección de filas
    generador = np.random.default_rng([semilla, 1])

    diferencias = {}

    for fila in filas:
        puede_subir = caben_positivas[fila]
        puede_bajar = caben_negativas[fila]

        if puede_subir and puede_bajar:
            signo = generador.choice([1, -1])
        elif puede_subir:
            signo = 1
        else:
            signo = -1

        tope = tope_positivo[fila] if signo == 1 else tope_negativo[fila]

        magnitud = generador.integers(minimo, tope + 1)

        diferencias[fila] = int(signo * magnitud)

    return pd.Series(diferencias, dtype="int64")