from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "datos" / "actas_eg_2019.xlsx"
SALIDA = ROOT / "resultados" / "auditoria"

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


def guardar(df, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA / nombre, index=False, encoding="utf-8-sig")


def main():
    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el Excel: {ARCHIVO}\n"
            "Coloca el archivo original dentro de datos/ y renómbralo "
            "actas_eg_2019.xlsx."
        )

    df = pd.read_excel(ARCHIVO)
    faltantes = [c for c in CAMPOS_OBLIGATORIOS + PARTIDOS if c not in df.columns]
    if faltantes:
        raise ValueError("Faltan columnas esperadas en el Excel: " + ", ".join(faltantes))

    # Conversión numérica segura: valores no convertibles quedan como NaN.
    numericas = ["Inscritos", "Votos Válidos", "Blancos", "Nulos"] + PARTIDOS
    for columna in numericas:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    SALIDA.mkdir(parents=True, exist_ok=True)

    resumen = pd.DataFrame([{
        "filas": len(df),
        "columnas": len(df.columns),
        "paises_distintos": df["País"].nunique(dropna=True),
        "departamentos_distintos": df["Departamento"].nunique(dropna=True),
        "municipios_distintos": df["Municipio"].nunique(dropna=True),
        "mesas_distintas": df["Código Mesa"].nunique(dropna=True),
        "estados_acta": df["Estado acta"].nunique(dropna=True),
    }])
    guardar(resumen, "resumen_general.csv")

    guardar(
        df.groupby("País", dropna=False).size().reset_index(name="registros"),
        "registros_por_pais.csv"
    )
    guardar(
        df[df["País"].astype(str).str.strip().str.lower().eq("bolivia")]
        .groupby("Departamento", dropna=False).size()
        .reset_index(name="registros"),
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

    # Duplicados candidatos: la clave debe revisarse según la granularidad
    # real del archivo; se reportan, no se eliminan automáticamente.
    duplicados = df[df.duplicated(subset=CAMPOS_CLAVE, keep=False)].copy()
    guardar(duplicados, "posibles_duplicados.csv")

    df["suma_votos_partidos"] = df[PARTIDOS].sum(axis=1, min_count=1)
    df["diferencia_validos_vs_partidos"] = (
        df["Votos Válidos"] - df["suma_votos_partidos"]
    )
    guardar(
        df[df["diferencia_validos_vs_partidos"].fillna(0).ne(0)],
        "diferencias_votos_validos_partidos.csv"
    )

    df["suma_validos_blancos_nulos"] = (
        df[["Votos Válidos", "Blancos", "Nulos"]].sum(axis=1, min_count=3)
    )
    df["diferencia_inscritos_vs_conteo"] = (
        df["Inscritos"] - df["suma_validos_blancos_nulos"]
    )
    guardar(
        df[df["diferencia_inscritos_vs_conteo"].fillna(0).lt(0)],
        "conteo_supera_inscritos.csv"
    )

    faltantes = df[CAMPOS_OBLIGATORIOS].isna().sum().reset_index()
    faltantes.columns = ["columna", "valores_faltantes"]
    guardar(faltantes, "valores_faltantes_por_columna.csv")

    print(f"Auditoría terminada. Reportes guardados en: {SALIDA}")


if __name__ == "__main__":
    main()
