import pandas as pd

from src.auditoria.validaciones import (
    detectar_diferencias_votos,
    detectar_cero_votos_validos,
    detectar_votos_superiores_inscritos,
)

COLUMNAS_ALERTA = [
    "Fila",
    "Código Mesa",
    "Elección",
    "Regla",
    "Nivel",
    "Detalle"
]

# Umbrales provisionales del proyecto (convención, no valor estadístico)
LIMITE_INFORMATIVO = 2
LIMITE_MODERADO = 20

# Orden de gravedad: menor número = más grave
ORDEN_NIVELES = {
    "Alto": 0,
    "Moderado": 1,
    "Informativo": 2
}

def nivel_por_diferencia(diferencia_absoluta):
    """
    Clasifica una diferencia de votos (en valor absoluto) en un nivel
    de alerta: Informativo, Moderado o Alto.
    """

    if diferencia_absoluta > LIMITE_MODERADO:
        return "Alto"

    if diferencia_absoluta > LIMITE_INFORMATIVO:
        return "Moderado"

    return "Informativo"


def alertas_diferencias_suma(df):
    """
    Genera una alerta por cada acta cuya suma de votos partidarios
    no coincide con los votos válidos.

    El nivel depende del tamaño de la diferencia. Una alerta señala
    algo que debe revisarse; no demuestra irregularidades por sí sola.
    """

    diferencias = detectar_diferencias_votos(df)

    registros = []

    for fila, acta in diferencias.iterrows():
        diferencia = int(acta["Diferencia"])

        registros.append({
            "Fila": fila,
            "Código Mesa": acta["Código Mesa"],
            "Elección": acta["Elección"],
            "Regla": "Diferencia de suma",
            "Nivel": nivel_por_diferencia(abs(diferencia)),
            "Detalle": (
                f"Votos válidos {int(acta['Votos Válidos'])} frente a "
                f"suma de partidos {int(acta['Suma partidos calculada'])} "
                f"(diferencia {diferencia:+d})"
            )
        })

    return pd.DataFrame(registros, columns=COLUMNAS_ALERTA)

def alertas_cero_votos_validos(df):
    """
    Genera una alerta por cada acta con cero votos válidos,
    clasificada en tres grupos:

    - Alto: los partidos suman votos (posible campo mal registrado).
    - Moderado: partidos, blancos y nulos en cero (acta sin votos).
    - Informativo: sin votos de partidos, pero con blancos o nulos.

    Las actas con datos partidarios incompletos se excluyen: no se
    puede saber si los partidos sumaban votos. Una alerta señala algo
    que debe revisarse; no demuestra irregularidades por sí sola.
    """

    registros = detectar_cero_votos_validos(df)

    # Excluir actas con datos de partidos faltantes
    registros = registros[~registros["Datos partidarios incompletos"]]

    alertas = []

    for fila, acta in registros.iterrows():
        suma_partidos = int(acta["Suma partidos calculada"])

        if acta["Tiene votos partidarios"]:
            nivel = "Alto"
            detalle = (
                f"Votos válidos en 0, pero los partidos suman "
                f"{suma_partidos} votos"
            )
        elif acta["Blancos"] == 0 and acta["Nulos"] == 0:
            nivel = "Moderado"
            detalle = (
                f"Acta sin votos de ningún tipo "
                f"({int(acta['Inscritos'])} inscritos)"
            )
        else:
            nivel = "Informativo"
            detalle = (
                f"Sin votos válidos; blancos {int(acta['Blancos'])}, "
                f"nulos {int(acta['Nulos'])} "
                f"({int(acta['Inscritos'])} inscritos)"
            )

        alertas.append({
            "Fila": fila,
            "Código Mesa": acta["Código Mesa"],
            "Elección": acta["Elección"],
            "Regla": "Cero votos válidos",
            "Nivel": nivel,
            "Detalle": detalle
        })

    return pd.DataFrame(alertas, columns=COLUMNAS_ALERTA)

def alertas_votos_superiores_inscritos(df):
    """
    Genera una alerta por cada acta cuyo total de votos supera
    a los inscritos.

    No se sabe con certeza si los votos en blanco están incluidos
    en los votos válidos, así que se usan dos lecturas:

    - Alto: excede los inscritos aun sin contar los blancos
      (válidos + nulos > inscritos). Se cumple con cualquiera
      de las dos lecturas.
    - Moderado: excede solo si los blancos se cuentan aparte
      (válidos + blancos + nulos > inscritos).

    Una alerta señala algo que debe revisarse; no demuestra
    irregularidades por sí sola.
    """

    registros = detectar_votos_superiores_inscritos(df)

    columnas = ["Inscritos", "Votos Válidos", "Blancos", "Nulos"]

    numericos = registros[columnas].apply(
        pd.to_numeric,
        errors="coerce"
    )

    alertas = []

    for fila, acta in registros.iterrows():
        inscritos = int(numericos.at[fila, "Inscritos"])
        validos = int(numericos.at[fila, "Votos Válidos"])
        blancos = int(numericos.at[fila, "Blancos"])
        nulos = int(numericos.at[fila, "Nulos"])

        total_sin_blancos = validos + nulos
        total_con_blancos = validos + blancos + nulos

        if total_sin_blancos > inscritos:
            nivel = "Alto"
            detalle = (
                f"Excede los inscritos aun sin contar blancos: "
                f"válidos {validos} + nulos {nulos} = "
                f"{total_sin_blancos} frente a {inscritos} inscritos"
            )
        else:
            nivel = "Moderado"
            detalle = (
                f"Excede los inscritos solo al contar blancos aparte: "
                f"válidos {validos} + blancos {blancos} + nulos {nulos} = "
                f"{total_con_blancos} frente a {inscritos} inscritos"
            )

        alertas.append({
            "Fila": fila,
            "Código Mesa": acta["Código Mesa"],
            "Elección": acta["Elección"],
            "Regla": "Votos superiores a inscritos",
            "Nivel": nivel,
            "Detalle": detalle
        })

    return pd.DataFrame(alertas, columns=COLUMNAS_ALERTA)

def generar_alertas(df):
    """
    Ejecuta todas las reglas de alertas y devuelve una sola tabla,
    ordenada de más grave a menos grave y, dentro de cada nivel,
    por número de fila.

    Una misma acta puede aparecer varias veces si incumple varias
    reglas. Las alertas señalan algo que debe revisarse; no
    demuestran irregularidades por sí solas.
    """

    partes = [
        alertas_diferencias_suma(df),
        alertas_cero_votos_validos(df),
        alertas_votos_superiores_inscritos(df),
    ]

    # Descartar las reglas que no generaron ninguna alerta
    partes = [parte for parte in partes if not parte.empty]

    if not partes:
        return pd.DataFrame(columns=COLUMNAS_ALERTA)

    alertas = pd.concat(partes, ignore_index=True)

    alertas["Orden"] = alertas["Nivel"].map(ORDEN_NIVELES)

    alertas = (
        alertas
        .sort_values(["Orden", "Fila"], kind="stable")
        .drop(columns="Orden")
        .reset_index(drop=True)
    )

    return alertas