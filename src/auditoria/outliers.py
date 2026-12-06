import pandas as pd

from src.auditoria.alertas import COLUMNAS_ALERTA

PARTIDOS = [
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL"
]

# Convenciones del proyecto, no valores estadísticos
UMBRAL_Z = 3.5
MINIMO_GRUPO = 5
FACTOR_MAD = 0.6745


def alertas_outliers_partido(df, umbral=UMBRAL_Z, minimo_grupo=MINIMO_GRUPO):
    """
    Marca actas cuyo porcentaje de un partido (sobre Votos Válidos)
    se aleja de lo habitual en su mismo municipio y elección.

    Usa un puntaje z robusto: 0,6745 * (x - mediana) / MAD.
    Se omiten: actas sin votos válidos, grupos con menos de
    `minimo_grupo` actas y grupos donde MAD es 0 (sin variación).

    Una alerta de outlier solo indica una mesa distinta de sus
    vecinas; no demuestra irregularidades.
    """

    vacia = pd.DataFrame(columns=COLUMNAS_ALERTA)

    validos = pd.to_numeric(df["Votos Válidos"], errors="coerce")
    usables = df[validos > 0]

    if usables.empty:
        return vacia

    porcentajes = (
        usables[PARTIDOS].div(validos[usables.index], axis=0) * 100
    )

    claves = ["Municipio", "Elección"]
    tamano = usables.groupby(claves)["Votos Válidos"].transform("size")

    def por_grupo(tabla):
        return tabla.groupby([usables["Municipio"], usables["Elección"]])

    mediana = por_grupo(porcentajes).transform("median")
    mad = por_grupo((porcentajes - mediana).abs()).transform("median")

    z = FACTOR_MAD * (porcentajes - mediana) / mad.where(mad > 0)
    z.loc[tamano < minimo_grupo] = float("nan")

    registros = []

    for partido in PARTIDOS:
        for fila in z.index[z[partido].abs() > umbral]:
            registros.append({
                "Fila": fila,
                "Código Mesa": df.at[fila, "Código Mesa"],
                "Elección": df.at[fila, "Elección"],
                "Regla": "Outlier estadístico",
                "Nivel": "Informativo",
                "Detalle": (
                    f"{partido}: {porcentajes.at[fila, partido]:.1f}% de "
                    f"los votos válidos frente a una mediana de "
                    f"{mediana.at[fila, partido]:.1f}% en su municipio "
                    f"(z robusto {z.at[fila, partido]:+.1f})"
                )
            })

    if not registros:
        return vacia

    resultado = pd.DataFrame(registros, columns=COLUMNAS_ALERTA)

    return resultado.sort_values("Fila", kind="stable").reset_index(drop=True)