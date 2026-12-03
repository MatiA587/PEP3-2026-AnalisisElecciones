from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "datos" / "actas_eg_2019.xlsx"
SALIDA = ROOT / "resultados" / "anomalias"
HOJA = "Data"
PARTIDOS = ["CC", "FPV", "MTS", "UCS", "MAS - IPSP", "21F", "PDC", "MNR", "PAN-BOL"]
CLAVE = ["País", "Código Mesa", "Elección"]
NUMERICAS = ["Inscritos", "Votos Válidos", "Blancos", "Nulos"] + PARTIDOS
OBLIGATORIAS = CLAVE + [
    "Departamento", "Provincia", "Municipio", "Localidad", "Recinto",
    "Número Mesa", "Inscritos", "Votos Válidos", "Blancos", "Nulos",
    "Estado acta",
] + PARTIDOS


def _iqr_outliers(values: pd.Series, groups: pd.Series, min_group: int = 8) -> pd.Series:
    """Detecta valores fuera de Q1-1.5*IQR / Q3+1.5*IQR en grupos comparables."""
    frame = pd.DataFrame({"value": values, "group": groups})
    grouped = frame.groupby("group", dropna=False)["value"]
    q1 = grouped.transform(lambda s: s.quantile(0.25))
    q3 = grouped.transform(lambda s: s.quantile(0.75))
    count = grouped.transform("count")
    spread = q3 - q1
    return (
        values.notna() & count.ge(min_group) & spread.gt(0)
        & (values.lt(q1 - 1.5 * spread) | values.gt(q3 + 1.5 * spread))
    ).fillna(False)


def cargar_y_analizar(origen=ARCHIVO):
    """Carga el Excel y analiza solo Bolivia / Presidente y Vicepresidente."""
    if isinstance(origen, (str, Path)) and not Path(origen).exists():
        raise FileNotFoundError(f"No se encontró el Excel oficial: {origen}")

    df = pd.read_excel(origen, sheet_name=HOJA, dtype={"Código Mesa": "string"})
    faltan = [c for c in OBLIGATORIAS if c not in df.columns]
    if faltan:
        raise ValueError("Faltan columnas obligatorias: " + ", ".join(faltan))

    pais = df["País"].astype("string").str.strip().str.casefold()
    eleccion = df["Elección"].astype("string").str.strip().str.casefold()
    df = df.loc[pais.eq("bolivia") & eleccion.eq("presidente y vicepresidente")].copy()
    if df.empty:
        raise ValueError("No hay registros para Bolivia / Presidente y Vicepresidente.")

    for col in NUMERICAS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["suma_votos_partidos"] = df[PARTIDOS].sum(axis=1, min_count=len(PARTIDOS))
    df["diferencia_validos_vs_partidos"] = df["Votos Válidos"] - df["suma_votos_partidos"]
    df["total_votos_contabilizados"] = df[["Votos Válidos", "Blancos", "Nulos"]].sum(axis=1, min_count=3)
    df["participacion"] = df["total_votos_contabilizados"] / df["Inscritos"].where(df["Inscritos"].gt(0))

    df["alerta_suma_votos"] = df["diferencia_validos_vs_partidos"].notna() & df["diferencia_validos_vs_partidos"].ne(0)
    df["alerta_votos_superan_inscritos"] = (df["total_votos_contabilizados"] > df["Inscritos"]).fillna(False)
    df["alerta_valores_negativos"] = df[NUMERICAS].lt(0).any(axis=1)
    df["alerta_datos_numericos_faltantes"] = df[NUMERICAS].isna().any(axis=1)
    df["alerta_clave_incompleta"] = df[CLAVE].isna().any(axis=1)
    df["alerta_acta_duplicada"] = df.duplicated(subset=CLAVE, keep=False)

    df["alerta_participacion_atipica"] = _iqr_outliers(df["participacion"], df["Departamento"])
    distribucion_atipica = pd.Series(False, index=df.index)
    for partido in PARTIDOS:
        share = df[partido] / df["Votos Válidos"].where(df["Votos Válidos"].gt(0))
        df[f"porcentaje_{partido}"] = share * 100
        distribucion_atipica |= _iqr_outliers(share, df["Municipio"])
    df["alerta_distribucion_votos_atipica"] = distribucion_atipica

    alert_cols = [
        "alerta_suma_votos", "alerta_votos_superan_inscritos", "alerta_valores_negativos",
        "alerta_datos_numericos_faltantes", "alerta_clave_incompleta", "alerta_acta_duplicada",
        "alerta_participacion_atipica", "alerta_distribucion_votos_atipica",
    ]
    df["cantidad_alertas"] = df[alert_cols].sum(axis=1)
    df["nivel_revision"] = "Sin alertas según las pruebas aplicadas"
    alta_cols = [
        "alerta_suma_votos", "alerta_votos_superan_inscritos",
        "alerta_valores_negativos", "alerta_acta_duplicada",
    ]
    contexto_cols = [
        "alerta_datos_numericos_faltantes", "alerta_clave_incompleta",
        "alerta_participacion_atipica", "alerta_distribucion_votos_atipica",
    ]
    df.loc[df[alta_cols].any(axis=1), "nivel_revision"] = "Prioridad alta de verificación"
    df.loc[
        df[contexto_cols].any(axis=1) & df["nivel_revision"].eq("Sin alertas según las pruebas aplicadas"),
        "nivel_revision",
    ] = "Revisión contextual"

    pruebas = {
        "Actas analizadas": len(df),
        "Actas con al menos una alerta": int(df["cantidad_alertas"].gt(0).sum()),
        "Diferencia votos válidos / suma partidos": int(df["alerta_suma_votos"].sum()),
        "Votos contabilizados superiores a inscritos": int(df["alerta_votos_superan_inscritos"].sum()),
        "Valores numéricos negativos": int(df["alerta_valores_negativos"].sum()),
        "Actas con datos numéricos faltantes": int(df["alerta_datos_numericos_faltantes"].sum()),
        "Claves incompletas": int(df["alerta_clave_incompleta"].sum()),
        "Claves duplicadas": int(df["alerta_acta_duplicada"].sum()),
        "Participación atípica por departamento (IQR)": int(df["alerta_participacion_atipica"].sum()),
        "Distribución de votos atípica por municipio (IQR)": int(df["alerta_distribucion_votos_atipica"].sum()),
    }
    resumen = pd.DataFrame([{"indicador": k, "cantidad": v} for k, v in pruebas.items()])
    por_departamento = df.groupby("Departamento", dropna=False).agg(
        actas=("Código Mesa", "size"),
        actas_con_alertas=("cantidad_alertas", lambda s: int(s.gt(0).sum())),
        participacion_mediana=("participacion", "median"),
        participacion_media=("participacion", "mean"),
        alertas_aritmeticas=("alerta_suma_votos", "sum"),
        alertas_participacion=("alerta_participacion_atipica", "sum"),
        alertas_distribucion=("alerta_distribucion_votos_atipica", "sum"),
    ).reset_index()
    return df, resumen, por_departamento


def guardar_reportes(df, resumen, por_departamento):
    SALIDA.mkdir(parents=True, exist_ok=True)
    df.loc[df["cantidad_alertas"].gt(0)].to_csv(SALIDA / "actas_con_alertas.csv", index=False, encoding="utf-8-sig")
    resumen.to_csv(SALIDA / "resumen_anomalias.csv", index=False, encoding="utf-8-sig")
    por_departamento.to_csv(SALIDA / "alertas_por_departamento.csv", index=False, encoding="utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description="Auditoría estadística de resultados oficiales presidenciales de Bolivia 2019.")
    parser.add_argument("--archivo", default=str(ARCHIVO), help="Ruta al Excel oficial.")
    args = parser.parse_args()
    df, resumen, por_departamento = cargar_y_analizar(args.archivo)
    guardar_reportes(df, resumen, por_departamento)
    print(f"Análisis terminado: {len(df):,} actas presidenciales de Bolivia.")
    print(f"Actas con alertas: {int(df['cantidad_alertas'].gt(0).sum()):,}")
    print(f"Reportes guardados en: {SALIDA}")


if __name__ == "__main__":
    main()
