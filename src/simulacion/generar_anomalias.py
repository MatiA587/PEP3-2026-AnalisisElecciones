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
    Introduce la misma diferencia de suma en todas las actas indicadas,
    sumando `diferencia` (positiva o negativa) a Votos Válidos.

    Es un envoltorio de `inyectar_diferencias`: construye una serie con
    el mismo valor para cada fila y delega en ella, de modo que las
    validaciones y el registro sean idénticos.

    Se rechaza una diferencia de 0 aunque no se indique ninguna fila,
    para conservar el comportamiento original.
    """

    if diferencia == 0:
        raise ValueError(
            "La diferencia no puede ser 0: no sería una anomalía."
        )

    diferencias = pd.Series(
        [diferencia] * len(filas),
        index=list(filas),
        dtype="int64"
    )

    return inyectar_diferencias(df, diferencias)

def inyectar_diferencias(df, diferencias):
    """
    Introduce una diferencia de suma distinta en cada acta indicada,
    sumando a Votos Válidos el valor que trae la serie `diferencias`
    (índice = fila, valor = diferencia, positiva o negativa).

    Devuelve una copia modificada del conjunto de datos y un registro
    con una fila por acta, en el mismo orden de la serie. El conjunto
    original no se modifica.

    Primero se valida todo y solo después se modifica, de modo que si
    algo falla no queda ningún cambio a medias. Se rechaza una
    diferencia de 0 (no sería una anomalía) y cualquier cambio que
    deje Votos Válidos en 0 o negativo, porque activaría otras reglas.
    """

    # 1. Validar todo antes de tocar nada
    for fila, diferencia in diferencias.items():
        if diferencia == 0:
            raise ValueError(
                f"La diferencia de la fila {fila} no puede ser 0: "
                f"no sería una anomalía."
            )

        valor_nuevo = df.at[fila, "Votos Válidos"] + diferencia

        if valor_nuevo <= 0:
            raise ValueError(
                f"La fila {fila} quedaría con {valor_nuevo} votos "
                f"válidos; debe quedar mayor que 0."
            )

    # 2. Aplicar los cambios sobre una copia y anotar el registro
    nuevo = df.copy()
    registros = []

    for fila, diferencia in diferencias.items():
        original = nuevo.at[fila, "Votos Válidos"]
        valor_nuevo = original + diferencia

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

PARTIDOS = [
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL"
]


def inyectar_trasvases(df, trasvases):
    """
    Mueve votos de un partido a otro en actas concretas, sin cambiar
    la suma de partidos ni Votos Válidos. Las reglas aritméticas no
    lo ven; solo una comparación estadística entre mesas podría verlo.

    `trasvases` es una tabla con columnas Fila, Origen, Destino, Votos.
    Devuelve (nuevo, registro) con dos filas de registro por trasvase
    (origen y luego destino). El original no se modifica.

    Se valida todo antes de modificar. Se rechaza: votos <= 0, votos
    mayores a los del origen, origen igual a destino, partidos
    inexistentes y más de un trasvase en la misma acta.
    """

    if trasvases["Fila"].duplicated().any():
        raise ValueError("No se permite más de un trasvase por acta.")

    for _, t in trasvases.iterrows():
        fila, origen, destino = t["Fila"], t["Origen"], t["Destino"]
        votos = int(t["Votos"])

        if origen not in PARTIDOS or destino not in PARTIDOS:
            raise ValueError(f"Partido inexistente en la fila {fila}.")
        if origen == destino:
            raise ValueError(f"Origen y destino iguales en la fila {fila}.")
        if votos <= 0:
            raise ValueError(f"Los votos de la fila {fila} deben ser > 0.")
        if votos > df.at[fila, origen]:
            raise ValueError(
                f"La fila {fila} no tiene {votos} votos en {origen}."
            )

    nuevo = df.copy()
    registros = []

    for _, t in trasvases.iterrows():
        fila, origen, destino = t["Fila"], t["Origen"], t["Destino"]
        votos = int(t["Votos"])

        for columna, cambio in ((origen, -votos), (destino, votos)):
            original = int(nuevo.at[fila, columna])
            nuevo.at[fila, columna] = original + cambio
            registros.append({
                "Fila": fila,
                "Columna": columna,
                "Valor original": original,
                "Valor nuevo": original + cambio,
                "Tipo de anomalía": "Trasvase de votos",
                "Regla esperada": "Outlier estadístico"
            })

    return nuevo, pd.DataFrame(registros, columns=COLUMNAS_REGISTRO)

import math

COLUMNAS_TRASVASE = ["Fila", "Origen", "Destino", "Votos"]
MINIMO_VALIDOS_TRASVASE = 20


def generar_trasvases(df, candidatas, cantidad, fraccion_min,
                      fraccion_max, semilla):
    """
    Genera una tabla de trasvases (Fila, Origen, Destino, Votos) para
    `cantidad` actas elegidas al azar entre las candidatas.

    Origen: el partido con más votos del acta. Destino: otro partido
    sorteado. Votos: entre fraccion_min y fraccion_max de los votos del
    origen, con mínimo 1. Solo son elegibles actas con al menos 20
    Votos Válidos. Reproducible con la misma semilla; no modifica df.
    """

    if not (0 < fraccion_min <= fraccion_max <= 1):
        raise ValueError("Se requiere 0 < fraccion_min <= fraccion_max <= 1.")

    ordenadas = sorted(candidatas)
    datos = df.loc[ordenadas]

    elegibles = datos.index[
        datos["Votos Válidos"] >= MINIMO_VALIDOS_TRASVASE
    ]

    if cantidad > len(elegibles):
        raise ValueError(
            f"No se pueden elegir {cantidad} actas: "
            f"solo {len(elegibles)} admiten un trasvase."
        )

    if cantidad == 0:
        return pd.DataFrame(columns=COLUMNAS_TRASVASE)

    filas = elegir_filas_aleatorias(elegibles, cantidad, semilla)

    generador = np.random.default_rng([semilla, 1])

    registros = []

    for fila in filas:
        votos_partidos = df.loc[fila, PARTIDOS]
        origen = votos_partidos.idxmax()
        disponibles = int(votos_partidos[origen])

        otros = [p for p in PARTIDOS if p != origen]
        destino = otros[int(generador.integers(0, len(otros)))]

        bajo = max(1, math.ceil(disponibles * fraccion_min))
        alto = max(bajo, math.floor(disponibles * fraccion_max))
        votos = min(int(generador.integers(bajo, alto + 1)), disponibles)

        registros.append({
            "Fila": fila,
            "Origen": origen,
            "Destino": destino,
            "Votos": votos,
        })

    return pd.DataFrame(registros, columns=COLUMNAS_TRASVASE)

def inyectar_cero_validos(df, filas):
    """
    Pone Votos Válidos en 0 en las actas indicadas, que deben tener
    votos de partidos (grupo A de la regla "Cero votos válidos").
    Esto dispara también la regla "Diferencia de suma", y es lo esperado.

    Devuelve (nuevo, registro) con una fila de registro por acta, en el
    orden recibido. El original no se modifica.

    Se valida todo antes de modificar. Se rechaza (ValueError): fila
    inexistente, acta con Votos Válidos ya en 0 y acta cuya suma de
    partidos sea 0.
    """

    filas = list(filas)

    for fila in filas:
        if fila not in df.index:
            raise ValueError(f"La fila {fila} no existe.")
        if df.at[fila, "Votos Válidos"] == 0:
            raise ValueError(f"La fila {fila} ya tiene 0 votos válidos.")
        if df.loc[fila, PARTIDOS].sum() == 0:
            raise ValueError(
                f"La fila {fila} no tiene votos de partidos."
            )

    nuevo = df.copy()
    registros = []

    for fila in filas:
        original = int(nuevo.at[fila, "Votos Válidos"])
        nuevo.at[fila, "Votos Válidos"] = 0
        registros.append({
            "Fila": fila,
            "Columna": "Votos Válidos",
            "Valor original": original,
            "Valor nuevo": 0,
            "Tipo de anomalía": "Cero votos válidos",
            "Regla esperada": "Cero votos válidos"
        })

    return nuevo, pd.DataFrame(registros, columns=COLUMNAS_REGISTRO)

def inyectar_exceso_inscritos(df, excesos):
    """
    Suma k votos al partido con más votos de cada acta y a Votos
    Válidos, de modo que la suma de partidos siga cuadrando pero el
    total supere a los inscritos.

    `excesos` es una serie (índice = fila, valor = k > 0). Devuelve
    (nuevo, registro) con dos filas de registro por acta (partido y
    luego Votos Válidos), en el orden de la serie. El original no se
    modifica.

    Se valida todo antes de modificar. Se rechaza (ValueError): k <= 0,
    fila inexistente y casos donde el resultado no excedería los
    inscritos ni contando los blancos aparte.
    """

    for fila, k in excesos.items():
        if fila not in df.index:
            raise ValueError(f"La fila {fila} no existe.")
        if k <= 0:
            raise ValueError(f"El exceso de la fila {fila} debe ser > 0.")

        total_con_blancos = (
            df.at[fila, "Votos Válidos"]
            + df.at[fila, "Blancos"]
            + df.at[fila, "Nulos"]
            + k
        )

        if total_con_blancos <= df.at[fila, "Inscritos"]:
            raise ValueError(
                f"La fila {fila} no excedería los inscritos con k={k}."
            )

    nuevo = df.copy()
    registros = []

    for fila, k in excesos.items():
        k = int(k)
        partido = nuevo.loc[fila, PARTIDOS].astype(int).idxmax()

        for columna in (partido, "Votos Válidos"):
            original = int(nuevo.at[fila, columna])
            nuevo.at[fila, columna] = original + k
            registros.append({
                "Fila": fila,
                "Columna": columna,
                "Valor original": original,
                "Valor nuevo": original + k,
                "Tipo de anomalía": "Exceso sobre inscritos",
                "Regla esperada": "Votos superiores a inscritos"
            })

    return nuevo, pd.DataFrame(registros, columns=COLUMNAS_REGISTRO)

def construir_dataset_mixto(df, candidatas, cantidad, semilla):
    """
    Construye una copia sintética con `cantidad` actas de cada tipo de
    anomalía: trasvase de votos, cero votos válidos, exceso sobre
    inscritos y diferencia de suma (3 a 20).

    Orden fijo de asignación (el de la lista anterior): cada tipo usa
    solo las actas que dejó libres el anterior, así que ninguna acta
    recibe dos anomalías. Todas salen de `candidatas`.

    El exceso se construye como k = margen + d (d entre 1 y 10), con
    margen = Inscritos - (Válidos + Blancos + Nulos). Es el caso fácil
    por construcción; documentarlo como limitación.

    Devuelve (sintetico, registro). El original no se modifica.
    ValueError si no hay actas suficientes para algún tipo.
    """

    libres = sorted(candidatas)
    nuevo = df.copy()
    registros = []

    def quitar(usadas):
        usadas = set(usadas)
        return [f for f in libres if f not in usadas]

    # 1. Trasvases
    trasvases = generar_trasvases(df, libres, cantidad, 0.2, 0.5, semilla)
    nuevo, reg = inyectar_trasvases(nuevo, trasvases)
    registros.append(reg)
    libres = quitar(trasvases["Fila"])

    # 2. Cero votos válidos
    datos = df.loc[libres]
    mascara = (
        (datos["Votos Válidos"] > 0) & (datos[PARTIDOS].sum(axis=1) > 0)
    )
    filas = elegir_filas_aleatorias(datos.index[mascara], cantidad, semilla)
    nuevo, reg = inyectar_cero_validos(nuevo, filas)
    registros.append(reg)
    libres = quitar(filas)

    # 3. Exceso sobre inscritos
    datos = df.loc[libres]
    margen = datos["Inscritos"] - (
        datos["Votos Válidos"] + datos["Blancos"] + datos["Nulos"]
    )
    mascara = (margen >= 0) & (datos["Votos Válidos"] > 0)
    filas = elegir_filas_aleatorias(datos.index[mascara], cantidad, semilla)
    generador = np.random.default_rng([semilla, 2])
    excesos = pd.Series(
        {f: int(margen[f]) + int(generador.integers(1, 11)) for f in filas},
        dtype="int64"
    )
    nuevo, reg = inyectar_exceso_inscritos(nuevo, excesos)
    registros.append(reg)
    libres = quitar(filas)

    # 4. Diferencia de suma
    diferencias = generar_diferencias(df, libres, cantidad, 3, 20, semilla)
    nuevo, reg = inyectar_diferencias(nuevo, diferencias)
    registros.append(reg)

    registros = [r for r in registros if not r.empty]

    if not registros:
        return nuevo, pd.DataFrame(columns=COLUMNAS_REGISTRO)

    return nuevo, pd.concat(registros, ignore_index=True)