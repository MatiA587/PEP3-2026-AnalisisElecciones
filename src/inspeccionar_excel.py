
from pathlib import Path
import pandas as pd

ruta_excel = Path("data/raw/actas_eg_2019.xlsx")

df = pd.read_excel(ruta_excel, sheet_name="Data")

columnas = [
    "País",
    "Departamento",
    "Estado acta",
    "Elección"
]

for columna in columnas:
    print(f"\nVALORES ÚNICOS DE: {columna}")
    print("-" * 50)

    valores = df[columna].value_counts(dropna=False)

    print(valores.to_string())
    print("Total de categorías:", df[columna].nunique(dropna=False))

print("\nDEPARTAMENTOS DE BOLIVIA")
print("-" * 50)

df_bolivia = df[df["País"] == "Bolivia"]

departamentos = df_bolivia["Departamento"].value_counts()

print(departamentos.to_string())

print("\nTotal de departamentos:", df_bolivia["Departamento"].nunique())

print("Total de registros de Bolivia:", len(df_bolivia))

print("\nANÁLISIS DE MESAS ELECTORALES")
print("-" * 50)

print("Total de registros:", len(df))

print(
    "Códigos de mesa diferentes:",
    df["Código Mesa"].nunique()
)

print(
    "Números de mesa diferentes:",
    df["Número Mesa"].nunique()
)

print(
    "Códigos de mesa duplicados:",
    df["Código Mesa"].duplicated().sum()
)

print("\nREGISTROS POR TIPO DE ELECCIÓN Y PAÍS")

print(
    df.groupby(["País", "Elección"]).size().to_string()
)

print("\nCOMPROBACIÓN DE CÓDIGOS DE MESA")
print("-" * 50)

# Cantidad de elecciones asociadas a cada código
elecciones_por_codigo = df.groupby("Código Mesa")["Elección"].nunique()

print(
    "Códigos asociados a más de una elección:",
    (elecciones_por_codigo > 1).sum()
)

print(
    "Códigos asociados a una sola elección:",
    (elecciones_por_codigo == 1).sum()
)

# Comprobar duplicados dentro de cada elección
duplicados_por_eleccion = df.duplicated(
    subset=["Código Mesa", "Elección"]
)

print(
    "\nRegistros duplicados considerando código y elección:",
    duplicados_por_eleccion.sum()
)   

print("\nINSPECCIÓN DE CONSISTENCIA ARITMÉTICA")
print("-" * 50)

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

df["Suma partidos"] = df[columnas_partidos].sum(axis=1)

df["Diferencia votos válidos"] = (
    df["Votos Válidos"] - df["Suma partidos"]
)

print(
    "Registros donde coinciden los votos:",
    (df["Diferencia votos válidos"] == 0).sum()
)

print(
    "Registros donde NO coinciden los votos:",
    (df["Diferencia votos válidos"] != 0).sum()
)

print("\nDistribución de las diferencias:")

print(
    df["Diferencia votos válidos"]
    .value_counts()
    .sort_index()
    .to_string()
)

print("\nCONSISTENCIA ARITMÉTICA POR TIPO DE ELECCIÓN")
print("-" * 60)

resumen = df.groupby("Elección").agg(
    Total_registros=("Diferencia votos válidos", "count"),
    Coinciden=("Diferencia votos válidos", lambda x: (x == 0).sum()),
    No_coinciden=("Diferencia votos válidos", lambda x: (x != 0).sum())
)

resumen["Porcentaje_no_coinciden"] = (
    resumen["No_coinciden"] / resumen["Total_registros"] * 100
)

print(resumen.to_string())

print("\nMUESTRA DE REGISTROS CON MAYORES DIFERENCIAS")
print("-" * 70)

columnas_revision = [
    "País",
    "Departamento",
    "Municipio",
    "Localidad",
    "Recinto",
    "Número Mesa",
    "Elección",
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
    "Diferencia votos válidos"
]

registros_diferentes = df[
    df["Diferencia votos válidos"] != 0
]

for eleccion, grupo in registros_diferentes.groupby("Elección"):

    print(f"\nTIPO DE ELECCIÓN: {eleccion}")
    print("-" * 70)

    muestra = grupo.loc[
        grupo["Diferencia votos válidos"].abs().nlargest(3).index,
        columnas_revision
    ]

    print(muestra.to_string(index=False))

    print("\nANÁLISIS DE REGISTROS CON VOTOS VÁLIDOS EN CERO")
print("-" * 65)

registros_cero = df[df["Votos Válidos"] == 0]

print("Registros con votos válidos en cero:", len(registros_cero))

print("\nPor tipo de elección:")

resumen_ceros = registros_cero.groupby("Elección").agg(
    Total_registros=("Votos Válidos", "count"),
    Con_votos_en_partidos=(
        "Suma partidos",
        lambda x: (x > 0).sum()
    ),
    Sin_votos_en_partidos=(
        "Suma partidos",
        lambda x: (x == 0).sum()
    )
)

print(resumen_ceros.to_string())

print("\nREGISTROS CON VOTOS VÁLIDOS EN CERO Y VOTOS EN PARTIDOS:")

casos_cero = registros_cero[
    registros_cero["Suma partidos"] > 0
]

print("Cantidad:", len(casos_cero))

print(
    casos_cero[
        [
            "Departamento",
            "Municipio",
            "Recinto",
            "Número Mesa",
            "Elección",
            "Suma partidos",
            "Votos Válidos"
        ]
    ].head(10).to_string(index=False)
)

print("\nREVISIÓN DETALLADA DE LOS 58 REGISTROS")
print("-" * 65)

casos_revision = df[
    (df["Votos Válidos"] == 0) &
    (df["Suma partidos"] > 0)
].copy()

columnas = [
    "País",
    "Departamento",
    "Municipio",
    "Recinto",
    "Número Mesa",
    "Elección",
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Suma partidos"
]

print(
    casos_revision[columnas]
    .sort_values("Suma partidos", ascending=False)
    .head(15)
    .to_string(index=False)
)

print("\nRESUMEN POR TIPO DE ELECCIÓN")
print("-" * 65)

print(
    casos_revision.groupby("Elección").agg(
        Casos=("Suma partidos", "count"),
        Promedio_partidos=("Suma partidos", "mean"),
        Maximo_partidos=("Suma partidos", "max")
    ).to_string()
)

# ==========================================
# 16. COMPROBACIÓN DE VOTOS E INSCRITOS
# ==========================================

print("\n========== COMPROBACIÓN DE VOTOS E INSCRITOS ==========")

# Columnas que representan los tipos de votos
columnas_votacion = [
    "Votos Válidos",
    "Blancos",
    "Nulos"
]

# Calcular el total de votos contabilizados
df["Total votos contabilizados"] = df[columnas_votacion].sum(axis=1)

# Identificar registros donde los votos superan a los inscritos
casos_superan_inscritos = df[
    df["Total votos contabilizados"] > df["Inscritos"]
]

# Identificar registros con cantidades negativas
columnas_numericas = [
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos"
]

casos_negativos = df[
    (df[columnas_numericas] < 0).any(axis=1)
]

print("\n--- RESULTADOS GENERALES ---")

print("Total de registros:", len(df))

print(
    "Registros donde los votos superan a los inscritos:",
    len(casos_superan_inscritos)
)

print(
    "Registros con cantidades negativas:",
    len(casos_negativos)
)

# Distribución por tipo de elección
print("\n--- VOTOS SUPERIORES A INSCRITOS POR ELECCIÓN ---")

print(
    casos_superan_inscritos["Elección"].value_counts()
)

# Revisar específicamente los 58 casos anteriores
casos_58 = df[
    (df["Votos Válidos"] == 0) &
    (df["Suma partidos"] > 0)
]

print("\n--- REVISIÓN DE LOS 58 CASOS ---")

print("Total de casos:", len(casos_58))

print(
    "Casos donde los votos contabilizados superan a los inscritos:",
    (casos_58["Total votos contabilizados"] >
     casos_58["Inscritos"]).sum()
)

print("\nDistribución de los 58 casos por elección:")

print(casos_58["Elección"].value_counts())

print("\n========== FIN DE LA COMPROBACIÓN ==========")

print("\n========== ANÁLISIS DE LOS 316 CASOS ==========")

# Calcular cuánto exceden los votos a los inscritos
casos_superan_inscritos = casos_superan_inscritos.copy()

casos_superan_inscritos["Exceso de votos"] = (
    casos_superan_inscritos["Total votos contabilizados"]
    - casos_superan_inscritos["Inscritos"]
)

print("\n--- DISTRIBUCIÓN POR PAÍS ---")
print(casos_superan_inscritos["País"].value_counts())

print("\n--- DISTRIBUCIÓN POR DEPARTAMENTO ---")
print(casos_superan_inscritos["Departamento"].value_counts())

print("\n--- RESUMEN POR TIPO DE ELECCIÓN ---")
print(
    casos_superan_inscritos.groupby("Elección")["Exceso de votos"]
    .agg(["count", "mean", "max", "min"])
)

print("\n--- MAYORES EXCESOS DETECTADOS ---")

columnas_revision = [
    "País",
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
    "Exceso de votos"
]

print(
    casos_superan_inscritos
    .sort_values("Exceso de votos", ascending=False)
    [columnas_revision]
    .head(20)
    .to_string(index=False)
)

print("\n========== FIN DEL ANÁLISIS DE LOS 316 CASOS ==========")

print("\n========== COMPARACIÓN DE REGISTROS DE UNA MISMA MESA ==========")

# Seleccionar los 10 casos con mayor exceso
top_10 = casos_superan_inscritos.sort_values(
    "Exceso de votos", ascending=False
).head(10)

columnas_comparacion = [
    "Código Mesa",
    "País",
    "Departamento",
    "Municipio",
    "Número Mesa",
    "Elección",
    "Inscritos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Total votos contabilizados"
]

for _, caso in top_10.iterrows():

    codigo = caso["Código Mesa"]

    registros_misma_mesa = df[
        df["Código Mesa"] == codigo
    ].copy()

    print(f"\n--- CÓDIGO DE MESA: {codigo} ---")

    print(
        registros_misma_mesa[columnas_comparacion]
        .to_string(index=False)
    )

print("\n========== FIN DE LA COMPARACIÓN ==========")

print("\n========== CLASIFICACIÓN DE LOS 316 CASOS ==========")

# Tipo A: los votos válidos por sí solos superan los inscritos
casos_tipo_a = casos_superan_inscritos[
    casos_superan_inscritos["Votos Válidos"]
    > casos_superan_inscritos["Inscritos"]
]

# Tipo B: el exceso aparece al sumar blancos y nulos
casos_tipo_b = casos_superan_inscritos[
    casos_superan_inscritos["Votos Válidos"]
    <= casos_superan_inscritos["Inscritos"]
]

print("\n--- CLASIFICACIÓN GENERAL ---")
print("Tipo A - Válidos superiores a inscritos:", len(casos_tipo_a))
print("Tipo B - Exceso al incluir blancos y nulos:", len(casos_tipo_b))

print("\n--- CLASIFICACIÓN POR ELECCIÓN ---")

for nombre, grupo in [
    ("Tipo A", casos_tipo_a),
    ("Tipo B", casos_tipo_b)
]:
    print(f"\n{nombre}:")
    print(grupo["Elección"].value_counts())

print("\n--- COMPROBACIÓN DE SUMA DE PARTIDOS ---")

print(
    "Casos donde la suma de partidos coincide con votos válidos:",
    (
        casos_superan_inscritos["Diferencia votos válidos"] == 0
    ).sum()
)

print(
    "Casos donde la suma de partidos NO coincide con votos válidos:",
    (
        casos_superan_inscritos["Diferencia votos válidos"] != 0
    ).sum()
)

print("\n========== FIN DE LA CLASIFICACIÓN ==========")

print("\n========== CLASIFICACIÓN PRECISA DEL EXCESO ==========")

# Calculamos cuánto exceden los votos blancos y los nulos
# al comparar cada uno junto con los votos válidos frente a inscritos.

casos_tipo_b["Exceso blancos"] = (
    casos_tipo_b["Votos Válidos"]
    + casos_tipo_b["Blancos"]
    - casos_tipo_b["Inscritos"]
)

casos_tipo_b["Exceso nulos"] = (
    casos_tipo_b["Votos Válidos"]
    + casos_tipo_b["Nulos"]
    - casos_tipo_b["Inscritos"]
)

blancos_superan = casos_tipo_b["Exceso blancos"] > 0
nulos_superan = casos_tipo_b["Exceso nulos"] > 0

condiciones = [
    blancos_superan & ~nulos_superan,
    ~blancos_superan & nulos_superan,
    blancos_superan & nulos_superan
]

categorias = [
    "Solo blancos",
    "Solo nulos",
    "Blancos y nulos por separado"
]

import numpy as np

casos_tipo_b["Clasificación precisa"] = np.select(
    condiciones,
    categorias,
    default="Solo combinación de blancos y nulos"
)

print("\n--- DISTRIBUCIÓN GENERAL ---")
print(casos_tipo_b["Clasificación precisa"].value_counts())

print("\n--- DISTRIBUCIÓN POR ELECCIÓN ---")
print(
    pd.crosstab(
        casos_tipo_b["Elección"],
        casos_tipo_b["Clasificación precisa"]
    )
)

print("\n========== FIN DE LA CLASIFICACIÓN ==========")

# 1. Revisar tipos de datos
print("\n--- TIPOS DE DATOS ---")
print(df.dtypes)

# 2. Revisar valores faltantes
print("\n--- VALORES FALTANTES ---")
faltantes = df.isnull().sum()

print(faltantes[faltantes > 0])

# 3. Porcentaje de valores faltantes
print("\n--- PORCENTAJE DE FALTANTES ---")
porcentajes = (df.isnull().mean() * 100).round(2)

print(porcentajes[porcentajes > 0])

# 4. Revisar cantidad de filas duplicadas
print("\n--- FILAS DUPLICADAS ---")
print(df.duplicated().sum())

print("\n========== ANÁLISIS DE CIRCUNSCRIPCIÓN ==========")

# Valores faltantes por tipo de elección
print("\n--- FALTANTES POR ELECCIÓN ---")

faltantes_eleccion = df.groupby("Elección")[
    "Circunscripción"
].apply(lambda x: x.isnull().sum())

print(faltantes_eleccion)

# Valores completos por tipo de elección
print("\n--- VALORES COMPLETOS POR ELECCIÓN ---")

completos_eleccion = df.groupby("Elección")[
    "Circunscripción"
].apply(lambda x: x.notnull().sum())

print(completos_eleccion)

# Faltantes por país
print("\n--- FALTANTES POR PAÍS ---")

faltantes_pais = df.groupby("País")[
    "Circunscripción"
].apply(lambda x: x.isnull().sum())

print(faltantes_pais)

# Comprobar clave compuesta
print("\n--- UNICIDAD DE LA CLAVE COMPUESTA ---")

duplicados = df.duplicated(
    subset=["Código Mesa", "Elección"]
).sum()

print("Registros duplicados:", duplicados)

print("\n========== FIN DEL ANÁLISIS ==========")

print("\n========== VERIFICACIÓN DE LOS 316 REGISTROS ==========")

# Comprobar si todos tienen diferencias entre partidos y votos válidos
coinciden = casos_superan_inscritos[
    casos_superan_inscritos["Suma partidos"]
    == casos_superan_inscritos["Votos Válidos"]
]

no_coinciden = casos_superan_inscritos[
    casos_superan_inscritos["Suma partidos"]
    != casos_superan_inscritos["Votos Válidos"]
]

print("Total de registros:", len(casos_superan_inscritos))
print("Coinciden partidos y votos válidos:", len(coinciden))
print("No coinciden partidos y votos válidos:", len(no_coinciden))

# Mostrar ejemplos de las diferencias
print("\n--- CINCO EJEMPLOS ---")

columnas_verificacion = [
    "Departamento",
    "Municipio",
    "Número Mesa",
    "Elección",
    "Inscritos",
    "Suma partidos",
    "Votos Válidos",
    "Blancos",
    "Nulos",
    "Total votos contabilizados",
    "Diferencia votos válidos"
]

print(
    no_coinciden[columnas_verificacion]
    .head(5)
    .to_string(index=False)
)

print("\n========== FIN DE LA VERIFICACIÓN ==========")