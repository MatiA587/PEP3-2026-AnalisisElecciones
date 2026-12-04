
import pandas as pd
from pathlib import Path

from auditoria.validaciones import (
    detectar_valores_faltantes,
    detectar_registros_duplicados,
    detectar_diferencias_votos,
    detectar_datos_incompletos_votos,
    detectar_votos_superiores_inscritos,
    detectar_valores_negativos,
    detectar_cero_votos_validos,
    revisar_identificacion_mesas
)

ruta_excel = "../data/raw/actas_eg_2019.xlsx"

df = pd.read_excel(ruta_excel)

print("Dataset cargado correctamente")
print("Dimensiones:", df.shape)

# Carpeta donde se guardarán los resultados
carpeta_resultados = Path("../resultados/auditoria")
carpeta_resultados.mkdir(parents=True, exist_ok=True)

# Ejecutar validaciones
resultados = {
    "V01_faltantes": detectar_valores_faltantes(df),
    "V02_duplicados": detectar_registros_duplicados(df),
    "V03_diferencias_votos": detectar_diferencias_votos(df),
    "V03_datos_incompletos_votos": detectar_datos_incompletos_votos(df),
    "V04_votos_superiores_inscritos": detectar_votos_superiores_inscritos(df),
    "V05_valores_negativos": detectar_valores_negativos(df),
    "V06_cero_votos_validos": detectar_cero_votos_validos(df),
    "V07_revision_mesas": revisar_identificacion_mesas(df)
}

# Exportar cada resultado
for nombre, resultado in resultados.items():

    ruta_csv = carpeta_resultados / f"{nombre}.csv"

    resultado.to_csv(
        ruta_csv,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"{nombre}: {len(resultado)} registros exportados")

# Crear resumen general de auditoría

descripciones = {
    "V01_faltantes": {
        "validacion": "Valores faltantes",
        "criterio": "Identifica datos ausentes en las columnas.",
        "interpretacion": "Registros con información incompleta.",
        "revision": "Sí"
    },
    "V02_duplicados": {
        "validacion": "Registros duplicados",
        "criterio": "Detecta filas completamente duplicadas.",
        "interpretacion": "Posible duplicación de registros.",
        "revision": "Sí"
    },
    "V03_diferencias_votos": {
        "validacion": "Diferencias de votos",
        "criterio": "Compara votos partidarios con votos válidos.",
        "interpretacion": "Posible inconsistencia aritmética.",
        "revision": "Sí"
    },
    "V03_datos_incompletos_votos": {
    "validacion": "Datos incompletos para revisión de votos",
    "criterio": "Identifica filas con valores faltantes en partidos o votos válidos.",
    "interpretacion": "No es posible comprobar completamente la consistencia aritmética.",
    "revision": "Sí"
    },
    "V04_votos_superiores_inscritos": {
        "validacion": "Votos superiores a inscritos",
        "criterio": "Compara votos contabilizados con inscritos.",
        "interpretacion": "Posible inconsistencia en cantidades.",
        "revision": "Sí"
    },
    "V05_valores_negativos": {
        "validacion": "Valores negativos",
        "criterio": "Identifica valores numéricos negativos.",
        "interpretacion": "Valor potencialmente inválido.",
        "revision": "Sí"
    },
    "V06_cero_votos_validos": {
        "validacion": "Cero votos válidos",
        "criterio": "Revisa registros con cero votos válidos.",
        "interpretacion": "Situación que requiere contextualización.",
        "revision": "Sí"
    },
    "V07_revision_mesas": {
        "validacion": "Revisión exploratoria de mesas",
        "criterio": "Examina códigos de mesa asociados a elecciones.",
        "interpretacion": "Resultado exploratorio, no anomalía confirmada.",
        "revision": "Exploratoria"
    }
}

unidades_contabilizadas = {
    "V01_faltantes": "Columnas",
    "V02_duplicados": "Filas",
    "V03_diferencias_votos": "Filas",
    "V03_datos_incompletos_votos": "Filas",
    "V04_votos_superiores_inscritos": "Filas",
    "V05_valores_negativos": "Filas",
    "V06_cero_votos_validos": "Filas",
    "V07_revision_mesas": "Resultados exploratorios"
}

filas_resumen = []

for codigo, resultado in resultados.items():

    info = descripciones[codigo]

    filas_resumen.append({
        "Código": codigo,
        "Validación": info["validacion"],
        "Cantidad contabilizada": len(resultado),
        "Unidad contabilizada": unidades_contabilizadas[codigo],
        "Criterio": info["criterio"],
        "Interpretación": info["interpretacion"],
        "Revisión manual": info["revision"]
    })

df_resumen = pd.DataFrame(filas_resumen)

ruta_resumen = carpeta_resultados / "resumen_auditoria.csv"

df_resumen.to_csv(
    ruta_resumen,
    index=False,
    encoding="utf-8-sig"
)

print("\nResumen general:")
print(df_resumen[
    ["Código", "Validación", "Cantidad contabilizada", "Unidad contabilizada"]
])

print(f"\nResumen guardado en: {ruta_resumen}")
print("\nAuditoría exportada correctamente.")


# Análisis exploratorio de V04

print("\n===== ANÁLISIS DE V04 =====")

v04 = resultados["V04_votos_superiores_inscritos"]

print("\nResultados por tipo de elección:")
print(
    v04["Elección"].value_counts(dropna=False)
)

print("\nResultados por estado del acta:")
print(
    v04["Estado acta"].value_counts(dropna=False)
)

print("\nEstadísticas de votos excedentes:")
print(
    v04["Votos excedentes"].describe()
)

print("\nPrimeros 10 casos encontrados:")

columnas_muestra = [
    "Departamento",
    "Municipio",
    "Recinto",
    "Número Mesa",
    "Elección",
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Total votos contabilizados",
    "Votos excedentes",
    "Estado acta"
]

print(v04[columnas_muestra].head(10).to_string(index=False))


# Comparación entre V03 y V04

print("\n===== RELACIÓN ENTRE V03 Y V04 =====")

v03 = resultados["V03_diferencias_votos"]
v04 = resultados["V04_votos_superiores_inscritos"]

coincidencias = v03.index.intersection(v04.index)

print("Registros detectados por V03:", len(v03))
print("Registros detectados por V04:", len(v04))
print("Registros presentes en ambas validaciones:", len(coincidencias))
print("Casos exclusivos de V03:", len(v03) - len(coincidencias))
print("Casos exclusivos de V04:", len(v04) - len(coincidencias))


# Análisis de V04 por tipo de elección

print("\n===== ESTADÍSTICAS POR ELECCIÓN =====")

estadisticas = v04.groupby("Elección").agg(
    Cantidad=("Votos excedentes", "count"),
    Promedio=("Votos excedentes", "mean"),
    Mediana=("Votos excedentes", "median"),
    Maximo=("Votos excedentes", "max")
)

print(estadisticas.round(2))


# Comparación detallada de V03 y V04

print("\n===== COMPARACIÓN NUMÉRICA V03 Y V04 =====")

comparacion = pd.concat(
    [
        v03.loc[
            coincidencias,
            [
                "Elección",
                "Votos Válidos",
                "Suma partidos calculada",
                "Diferencia"
            ]
        ],
        v04.loc[
            coincidencias,
            [
                "Inscritos",
                "Blancos",
                "Nulos",
                "Votos excedentes"
            ]
        ]
    ],
    axis=1
)

print("\nEstadísticas de las diferencias de V03:")
print(comparacion["Diferencia"].describe())

print("\nEstadísticas de los excedentes de V04:")
print(comparacion["Votos excedentes"].describe())

print("\nPrimeros 15 registros comparados:")
print(comparacion.head(15).to_string(index=False))

print("\nCorrelación entre ambas diferencias:")
print(
    comparacion[
        ["Diferencia", "Votos excedentes"]
    ].corr().round(4)
)

# Distribución de diferencias de V03

print("\n===== DISTRIBUCIÓN DE DIFERENCIAS V03 =====")

print("\nDiferencias positivas:")
print((v03["Diferencia"] > 0).sum())

print("\nDiferencias negativas:")
print((v03["Diferencia"] < 0).sum())

print("\nEstadísticas generales:")
print(v03["Diferencia"].describe())

print("\nDistribución por tipo de elección y signo:")

v03["Tipo de diferencia"] = v03["Diferencia"].apply(
    lambda x: "Positiva" if x > 0 else "Negativa"
)

print(
    pd.crosstab(
        v03["Elección"],
        v03["Tipo de diferencia"],
        margins=True
    )
)

print("\n===== CLASIFICACIÓN V03 =====")

print(
    v03["Tipo de diferencia"].value_counts()
)

print("\nClasificación por elección:")

print(
    pd.crosstab(
        v03["Elección"],
        v03["Tipo de diferencia"],
        margins=True
    )
)

print("\n===== INSPECCIÓN DETALLADA DE V04 =====")

columnas_revision = [
    "Elección",
    "Código Mesa",
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Estado acta"
]

print(
    v04[columnas_revision].head(20).to_string(index=False)
)

print("\n===== COLUMNAS DEL DATASET ORIGINAL =====")
print(df.columns.tolist())

# ===== DISTRIBUCIÓN GEOGRÁFICA DE V04 =====

print("\n===== V04 POR PAÍS =====")

print(
    v04["País"].value_counts(dropna=False)
)

print("\n===== V04 POR DEPARTAMENTO =====")

print(
    v04["Departamento"].value_counts(dropna=False)
)

print("\n===== V04 POR PAÍS Y ELECCIÓN =====")

print(
    pd.crosstab(
        v04["País"],
        v04["Elección"],
        margins=True,
        dropna=False
    )
)

print("\n===== V04 POR DEPARTAMENTO Y ELECCIÓN =====")

print(
    pd.crosstab(
        v04["Departamento"],
        v04["Elección"],
        margins=True,
        dropna=False
    )
)

# ===== TASAS DE V04 POR DEPARTAMENTO Y ELECCIÓN =====

print("\n===== PROPORCIÓN DE V04 POR DEPARTAMENTO Y ELECCIÓN =====")

# Total de actas por departamento y elección
total_actas = (
    df.groupby(
        ["País", "Departamento", "Elección"],
        dropna=False
    )
    .size()
    .rename("Total actas")
)

# Cantidad de casos V04 por departamento y elección
casos_v04 = (
    v04.groupby(
        ["País", "Departamento", "Elección"],
        dropna=False
    )
    .size()
    .rename("Casos V04")
)

# Unir ambos resultados
tasas_v04 = pd.concat(
    [total_actas, casos_v04],
    axis=1
).fillna(0)

# Calcular porcentaje
tasas_v04["Porcentaje V04"] = (
    tasas_v04["Casos V04"]
    / tasas_v04["Total actas"]
) * 100

tasas_v04 = tasas_v04.sort_values(
    "Porcentaje V04",
    ascending=False
)

print(tasas_v04.round(2).to_string())


# ===== INSPECCIÓN DEL REGISTRO DE BRASIL =====

print("\n===== REGISTRO V04 DE BRASIL =====")

caso_brasil = v04[
    v04["País"] == "Brasil"
]

columnas_brasil = [
    "País",
    "Departamento",
    "Municipio",
    "Localidad",
    "Recinto",
    "Número Mesa",
    "Código Mesa",
    "Elección",
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Total votos contabilizados",
    "Votos excedentes",
    "Estado acta"
]

print(
    caso_brasil[columnas_brasil].to_string(index=False)
)

# ===== INSPECCIÓN DE LOS GRUPOS CON MAYOR TASA V04 =====

print("\n===== CASOS V04 EN GRUPOS CON MAYOR PROPORCIÓN =====")

grupos_prioritarios = [
    ("Bolivia", "Cochabamba", "Diputados Especiales"),
    ("Bolivia", "Pando", "Diputados Especiales"),
    ("Bolivia", "Pando", "Diputados Uninominales")
]

columnas_revision = [
    "País",
    "Departamento",
    "Municipio",
    "Localidad",
    "Recinto",
    "Número Mesa",
    "Código Mesa",
    "Elección",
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
    "Nulos",
    "Total votos contabilizados",
    "Votos excedentes",
    "Estado acta"
]

for pais, departamento, eleccion in grupos_prioritarios:

    casos = v04[
        (v04["País"] == pais) &
        (v04["Departamento"] == departamento) &
        (v04["Elección"] == eleccion)
    ]

    print(f"\n--- {departamento} | {eleccion} ---")
    print(casos[columnas_revision].to_string(index=False))

    # ===== COMPARACIÓN DE MESAS ENTRE TIPOS DE ELECCIÓN =====

print("\n===== COMPARACIÓN DE MESAS DE LOS CASOS PRIORITARIOS =====")

codigos_prioritarios = [
    "100320334780000101",
    "100320935300000101",
    "100320935310000101",
    "100320927732504010",
    "100320911460003802",
    "100320932980000101",
    "100320932540000101",
    "100320933030000101"
]

columnas_comparacion = [
    "País",
    "Departamento",
    "Municipio",
    "Localidad",
    "Recinto",
    "Número Mesa",
    "Código Mesa",
    "Elección",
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
    "Nulos",
    "Estado acta"
]

mesas_relacionadas = df[
    df["Código Mesa"].astype(str).isin(codigos_prioritarios)
]

print(
    mesas_relacionadas[columnas_comparacion]
    .sort_values(["Código Mesa", "Elección"])
    .to_string(index=False)
)

print("\nCantidad de registros encontrados:", len(mesas_relacionadas))

# ===== DIAGNÓSTICO COMPLETO DE LAS MESAS SELECCIONADAS =====

print("\n===== DIAGNÓSTICO V03 Y V04 DE LAS MESAS SELECCIONADAS =====")

columnas_partidos = [
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL"
]

diagnostico = mesas_relacionadas.copy()

diagnostico["Suma partidos"] = (
    diagnostico[columnas_partidos]
    .apply(pd.to_numeric, errors="coerce")
    .sum(axis=1, min_count=len(columnas_partidos))
)

diagnostico["Diferencia V03"] = (
    diagnostico["Votos Válidos"] - diagnostico["Suma partidos"]
)

diagnostico["Total contabilizado"] = (
    diagnostico["Votos Válidos"]
    + diagnostico["Blancos"]
    + diagnostico["Nulos"]
)

diagnostico["Exceso sobre inscritos"] = (
    diagnostico["Total contabilizado"]
    - diagnostico["Inscritos"]
)

columnas_diagnostico = [
    "Departamento",
    "Municipio",
    "Número Mesa",
    "Código Mesa",
    "Elección",
    "Inscritos",
    "Suma partidos",
    "Votos Válidos",
    "Diferencia V03",
    "Blancos",
    "Nulos",
    "Total contabilizado",
    "Exceso sobre inscritos"
]

print(
    diagnostico[columnas_diagnostico]
    .sort_values(["Código Mesa", "Elección"])
    .to_string(index=False)
)