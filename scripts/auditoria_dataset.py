from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "datos" / "actas_eg_2019.xlsx"
SALIDA = ROOT / "resultados" / "auditoria"
HOJA = "Data"

PARTIDOS = [
    "CC", "FPV", "MTS", "UCS", "MAS - IPSP",
    "21F", "PDC", "MNR", "PAN-BOL"
]
CAMPOS_CLAVE = ["País", "Código Mesa", "Elección"]
CAMPOS_OBLIGATORIOS = [
    "País", "Departamento", "Provincia", "Municipio",
    "Localidad", "Recinto", "Número Mesa", "Código Mesa",
    "Elección", "Inscritos", "Votos Válidos", "Blancos",
    "Nulos", "Estado acta"
]
NUMERICAS = ["Inscritos", "Votos Válidos", "Blancos", "Nulos"] + PARTIDOS


def guardar(df, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA / nombre, index=False, encoding="utf-8-sig")


def main():
    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el Excel: {ARCHIVO}\n"
            "Descarga el original y colócalo en datos/ como actas_eg_2019.xlsx."
        )

    # Código Mesa es un identificador: se conserva como texto, no como cantidad.
    df = pd.read_excel(ARCHIVO, sheet_name=HOJA, dtype={"Código Mesa": "string"})
    faltan_columnas = [
        c for c in CAMPOS_OBLIGATORIOS + PARTIDOS if c not in df.columns
    ]
    if faltan_columnas:
        raise ValueError(
            "Faltan columnas esperadas en el Excel: "
            + ", ".join(faltan_columnas)
        )

    for columna in NUMERICAS:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    SALIDA.mkdir(parents=True, exist_ok=True)
    resumen = pd.DataFrame([{
        "hoja": HOJA,
        "filas": len(df),
        "columnas": len(df.columns),
        "paises_distintos": df["País"].nunique(dropna=True),
        "departamentos_distintos": df["Departamento"].nunique(dropna=True),
        "municipios_distintos": df["Municipio"].nunique(dropna=True),
        "mesas_distintas": df["Código Mesa"].nunique(dropna=True),
        "elecciones_distintas": df["Elección"].nunique(dropna=True),
        "estados_acta_distintos": df["Estado acta"].nunique(dropna=True),
    }])
    guardar(resumen, "resumen_general.csv")

    guardar(
        df.groupby("País", dropna=False).size().reset_index(name="registros"),
        "registros_por_pais.csv"
    )
    bolivia = df["País"].astype("string").str.strip().str.casefold().eq("bolivia")
    guardar(
        df.loc[bolivia].groupby("Departamento", dropna=False)
        .size().reset_index(name="registros"),
        "registros_por_departamento_bolivia.csv"
    )
    guardar(
        df.groupby(["País", "Departamento", "Municipio"], dropna=False)
        .size().reset_index(name="registros"),
        "registros_por_municipio.csv"
    )
    guardar(
        df.groupby("Elección", dropna=False).size().reset_index(name="registros"),
        "registros_por_tipo_eleccion.csv"
    )

    # Duplicados candidatos; se reportan y nunca se eliminan automáticamente.
    duplicados = df[df.duplicated(subset=CAMPOS_CLAVE, keep=False)].copy()
    guardar(duplicados, "posibles_duplicados.csv")

    df["suma_votos_partidos"] = df[PARTIDOS].sum(axis=1, min_count=1)
    df["diferencia_validos_vs_partidos"] = (
        df["Votos Válidos"] - df["suma_votos_partidos"]
    )
    discrepancias = df[df["diferencia_validos_vs_partidos"].ne(0)].copy()
    guardar(discrepancias, "diferencias_votos_validos_partidos.csv")

    df["total_votos_emitidos_contabilizados"] = (
        df[["Votos Válidos", "Blancos", "Nulos"]].sum(axis=1, min_count=3)
    )
    df["diferencia_inscritos_vs_votos"] = (
        df["Inscritos"] - df["total_votos_emitidos_contabilizados"]
    )
    # Que el total sea menor que inscritos puede reflejar abstención.
    # Solo se reporta como alerta cuando el conteo supera a los inscritos.
    supera_inscritos = df[
        df["total_votos_emitidos_contabilizados"] > df["Inscritos"]
    ].copy()
    guardar(supera_inscritos, "conteo_supera_inscritos.csv")

    # Incluye celdas vacías y cadenas que solo contienen espacios.
    faltantes = df.isna().sum()
    blancos_texto = df.select_dtypes(include=["object", "string"]).apply(
        lambda serie: serie.astype("string").str.strip().eq("").sum()
    )
    reporte_faltantes = pd.DataFrame({
        "columna": df.columns,
        "valores_nulos": [int(faltantes.get(c, 0)) for c in df.columns],
        "cadenas_vacias_o_espacios": [
            int(blancos_texto.get(c, 0)) for c in df.columns
        ],
    })
    guardar(reporte_faltantes, "valores_faltantes_por_columna.csv")

    print(f"Auditoría terminada. Reportes guardados en: {SALIDA}")
    print(f"Registros: {len(df)} | Discrepancias partidos/válidos: {len(discrepancias)}")
    print(f"Registros con votos contabilizados superiores a inscritos: {len(supera_inscritos)}")


if __name__ == "__main__":
    main()
