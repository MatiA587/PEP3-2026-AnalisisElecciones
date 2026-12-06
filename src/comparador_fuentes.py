#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
comparador_fuentes.py
=====================

Compara DOS fuentes de datos electorales (archivos Excel/CSV/JSON o URLs) y
aplica las operaciones estadísticas definidas en el proyecto "Análisis
Estadístico e Informático de las Elecciones de Bolivia" (Team PEAK):

  1. Limpieza      : nulos, duplicados, formatos, valores no numéricos.
  2. Exploración   : frecuencias, media, mediana, moda, rango, desviación,
                     varianza, cuartiles, percentiles, asimetría, curtosis.
  3. Comparación   : diferencias absolutas y porcentuales por registro,
                     totales y proporciones (porcentaje de votos por partido,
                     tasas de blancos y nulos), comparación por grupos
                     (departamento, recinto, ...).
  4. Detección     : z-score, percentiles y umbrales previamente definidos.
  5. Correlación   : Pearson, Spearman y prueba t pareada entre las fuentes.
  6. Consistencia  : suma de partidos vs. votos válidos y total emitido vs.
                     inscritos, dentro de cada fuente.
  7. Visualización : histogramas, dispersión A vs. B, barras de proporciones.

IMPORTANTE: una anomalía estadística NO es una prueba de fraude ni de
responsabilidad de nadie. El programa solo señala registros que merecen una
revisión documental posterior.

Uso básico:
    python comparador_fuentes.py fuente_A.xlsx fuente_B.csv --nombre-a TREP --nombre-b Computo
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
import unicodedata
import warnings
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo guarda archivos PNG
import matplotlib.pyplot as plt  # noqa: E402

try:  # scipy es opcional: da valores p exactos; sin él se usa aproximación normal
    from scipy import stats as _sp
except ImportError:  # pragma: no cover
    _sp = None

warnings.filterwarnings("ignore", message="Workbook contains no default style")

# --------------------------------------------------------------------------
# Configuración por defecto (esquema del dataset actas_eg_2019.xlsx)
# --------------------------------------------------------------------------
CLAVES_POR_DEFECTO = ["Código Mesa", "Elección"]
PARTIDOS_POR_DEFECTO = ["CC", "FPV", "MTS", "UCS", "MAS - IPSP", "21F", "PDC", "MNR", "PAN-BOL"]
COL_VALIDOS, COL_BLANCOS, COL_NULOS, COL_INSCRITOS = "Votos Válidos", "Blancos", "Nulos", "Inscritos"
CONTEXTO_PREFERIDO = ["País", "Departamento", "Provincia", "Municipio", "Recinto", "Número Mesa"]
COLOR_A, COLOR_B = "#1f77b4", "#ff7f0e"

AVISO = (
    "Una diferencia o anomalía estadística NO constituye por sí sola una prueba de fraude, "
    "manipulación ni responsabilidad. Puede deberse a errores de digitación, correcciones "
    "legítimas, diferencias de reglas de cómputo o problemas de calidad de datos."
)


# --------------------------------------------------------------------------
# Utilidades de nombres y carga
# --------------------------------------------------------------------------
def canon(nombre) -> str:
    """Forma canónica de un nombre de columna: 'MAS - IPSP' == 'MAS-IPSP', 'Código' == 'codigo'."""
    s = unicodedata.normalize("NFKD", str(nombre))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def resolver_columna(nombre, columnas):
    """Devuelve el nombre real de la columna que equivale a `nombre`, o None."""
    c = canon(nombre)
    for col in columnas:
        if canon(col) == c:
            return col
    return None


def _leer_csv(origen: str, es_url: bool) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            if es_url:
                return pd.read_csv(origen, sep=None, engine="python", dtype=str, encoding=enc)
            with open(origen, "r", encoding=enc, newline="") as fh:
                muestra = fh.read(20000)
            try:
                sep = csv.Sniffer().sniff(muestra, delimiters=",;\t|").delimiter
            except csv.Error:
                sep = ","
            return pd.read_csv(origen, sep=sep, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"No se pudo decodificar el CSV: {origen}")


def cargar_fuente(origen: str, hoja=None) -> pd.DataFrame:
    """Carga un archivo local o una URL (.xlsx/.xls/.ods/.csv/.tsv/.json). Todo se lee como texto."""
    es_url = origen.lower().startswith(("http://", "https://"))
    if not es_url and not Path(origen).exists():
        raise FileNotFoundError(f"No existe el archivo: {origen}")
    ext = Path(urlparse(origen).path if es_url else origen).suffix.lower()

    if ext in (".xlsx", ".xlsm", ".xls", ".ods"):
        df = pd.read_excel(origen, sheet_name=hoja if hoja is not None else 0, dtype=str)
    elif ext == ".json":
        df = pd.read_json(origen, dtype=False)
    elif ext in (".csv", ".tsv", ".txt", ""):
        df = _leer_csv(origen, es_url)
    else:
        raise ValueError(f"Formato no soportado ('{ext}'). Use Excel, CSV o JSON.")

    df.columns = [str(c).strip() for c in df.columns]
    return df.astype("string")


def alinear_columnas(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Renombra las columnas de B para que coincidan con los nombres de A (por forma canónica)."""
    mapa_a = {canon(c): c for c in a.columns}
    renombres = {c: mapa_a[canon(c)] for c in b.columns if canon(c) in mapa_a and mapa_a[canon(c)] != c}
    return b.rename(columns=renombres)


def aplicar_filtros(df: pd.DataFrame, filtros, etiqueta: str) -> pd.DataFrame:
    """Filtros tipo 'COLUMNA=VALOR' (útil para comparar dos subconjuntos de un mismo archivo)."""
    for f in filtros or []:
        if "=" not in f:
            raise ValueError(f"Filtro inválido '{f}'. Use el formato COLUMNA=VALOR.")
        col, val = f.split("=", 1)
        real = resolver_columna(col.strip(), df.columns)
        if real is None:
            raise ValueError(f"Filtro {etiqueta}: la columna '{col}' no existe.")
        mask = df[real].str.strip().str.casefold() == val.strip().casefold()
        df = df[mask.fillna(False)]
    if df.empty:
        raise ValueError(f"La fuente {etiqueta} quedó vacía después de aplicar los filtros.")
    return df.copy()


def elegir_claves(a, b, pedidas):
    if pedidas:
        claves = []
        for p in pedidas:
            ra, rb = resolver_columna(p, a.columns), resolver_columna(p, b.columns)
            if ra is None or rb is None:
                raise ValueError(f"La clave '{p}' no existe en ambas fuentes.")
            claves.append(ra)
        return claves
    claves = [c for c in CLAVES_POR_DEFECTO if resolver_columna(c, a.columns) and resolver_columna(c, b.columns)]
    if not claves:
        comunes = [c for c in a.columns if c in b.columns]
        raise ValueError(
            "No se encontró una clave por defecto. Indique --clave con las columnas que "
            f"identifican cada registro. Columnas comunes: {comunes}"
        )
    return [resolver_columna(c, a.columns) for c in claves]


def _es_numerica(s: pd.Series) -> bool:
    x = s.dropna().head(5000)
    if len(x) == 0:
        return False
    conv = pd.to_numeric(x.str.strip().astype("object"), errors="coerce")
    return conv.notna().mean() >= 0.95


def elegir_columnas(a, b, claves, pedidas):
    comunes = [c for c in a.columns if c in b.columns and c not in claves]
    if pedidas:
        out = []
        for p in pedidas:
            real = resolver_columna(p, comunes)
            if real is None:
                raise ValueError(f"La columna '{p}' no existe en ambas fuentes (o es una clave). Comunes: {comunes}")
            out.append(real)
        return out
    out = []
    for c in comunes:
        k = canon(c)
        if k.startswith(("numero", "codigo")) or k == "id":
            continue  # identificadores, no variables
        if _es_numerica(a[c]) and _es_numerica(b[c]):
            out.append(c)
    if not out:
        raise ValueError("No se encontraron columnas numéricas comunes. Use --columnas.")
    return out


# --------------------------------------------------------------------------
# 1. Limpieza
# --------------------------------------------------------------------------
def a_numerico(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.strip().astype("object"), errors="coerce").astype("float64")


def limpiar(df, claves, numericas, nombre):
    """Normaliza claves, quita duplicados y convierte a número. Devuelve (df, informe, duplicados)."""
    df = df.copy()
    info = {"fuente": nombre, "filas_leidas": len(df)}

    for k in claves:
        df[k] = df[k].str.strip().str.replace(r"\.0+$", "", regex=True)
        df.loc[df[k] == "", k] = pd.NA
    sin_clave = df[claves].isna().any(axis=1)
    info["filas_sin_clave_descartadas"] = int(sin_clave.sum())
    df = df[~sin_clave]

    dup = df.duplicated(claves, keep=False)
    duplicados = df[dup].copy()
    info["filas_con_clave_repetida"] = int(dup.sum())
    info["filas_duplicadas_descartadas"] = int(df.duplicated(claves, keep="first").sum())
    df = df.drop_duplicates(claves, keep="first")

    filas_cols = []
    for c in numericas:
        crudo = df[c].str.strip().replace("", pd.NA)
        num = a_numerico(crudo)
        filas_cols.append({
            "fuente": nombre, "columna": c,
            "nulos_o_vacios": int(crudo.isna().sum()),
            "no_numericos": int((crudo.notna() & num.isna()).sum()),
            "negativos": int((num < 0).sum()),
        })
        df[c] = num
    info["filas_finales"] = len(df)
    return df.reset_index(drop=True), info, pd.DataFrame(filas_cols), duplicados


# --------------------------------------------------------------------------
# 2. Estadística descriptiva
# --------------------------------------------------------------------------
def estadisticas(s: pd.Series) -> dict:
    s = s.dropna()
    n = len(s)
    if n == 0:
        return {"n": 0}
    media = s.mean()
    sd = s.std(ddof=1) if n > 1 else np.nan
    q1, q3 = s.quantile([0.25, 0.75])
    moda = s.mode()
    return {
        "n": n, "suma": s.sum(), "media": media, "mediana": s.median(),
        "moda": moda.iloc[0] if len(moda) else np.nan,
        "minimo": s.min(), "maximo": s.max(), "rango": s.max() - s.min(),
        "desv_est": sd, "varianza": sd ** 2 if n > 1 else np.nan,
        "coef_var_pct": abs(sd / media) * 100 if n > 1 and media != 0 else np.nan,
        "q1": q1, "q3": q3, "iqr": q3 - q1,
        "p95": s.quantile(0.95), "p99": s.quantile(0.99),
        "asimetria": s.skew() if n > 2 else np.nan,
        "curtosis": s.kurt() if n > 3 else np.nan,
    }


def pct_dif(a: pd.Series, b: pd.Series) -> pd.Series:
    """Diferencia porcentual de B respecto de A. Si A=0 y B≠0 devuelve inf (base cero)."""
    dif = b - a
    pct = np.where(a != 0, dif / a.abs() * 100, np.where(dif == 0, 0.0, np.inf))
    pct = pd.Series(pct, index=a.index, dtype="float64")
    pct[a.isna() | b.isna()] = np.nan
    return pct


def _limpia_inf(df: pd.DataFrame) -> pd.DataFrame:
    return df.replace([np.inf, -np.inf], np.nan)


# --------------------------------------------------------------------------
# 3. Comparación
# --------------------------------------------------------------------------
def construir_comparacion(a, b, claves, columnas):
    """Une A y B por clave (outer). Devuelve (union, ambas)."""
    a_ = a[claves + columnas].rename(columns={c: f"{c}__A" for c in columnas})
    b_ = b[claves + columnas].rename(columns={c: f"{c}__B" for c in columnas})
    union = a_.merge(b_, on=claves, how="outer", indicator="origen")
    union["origen"] = union["origen"].map({"left_only": "solo_A", "right_only": "solo_B", "both": "ambas"}).astype(str)

    ctx_cols = [c for c in a.columns if c not in claves + columnas]
    ctx_a = a[claves + ctx_cols]
    ctx_b = b[claves + [c for c in ctx_cols if c in b.columns]]
    ctx = pd.concat([ctx_a, ctx_b], ignore_index=True).drop_duplicates(claves, keep="first")
    union = union.merge(ctx, on=claves, how="left")
    ambas = union[union["origen"] == "ambas"].reset_index(drop=True)
    return union, ambas, ctx_cols


def tabla_concordancia(ambas, columnas, na, nb):
    filas, dist = [], []
    bins = [-np.inf, 0.5, 1.5, 5.5, 10.5, 50.5, np.inf]
    etiquetas = ["0 (igual)", "1", "2-5", "6-10", "11-50", ">50"]
    for v in columnas:
        a, b = ambas[f"{v}__A"], ambas[f"{v}__B"]
        ok = a.notna() & b.notna()
        a, b = a[ok], b[ok]
        d = b - a
        n = len(d)
        if n == 0:
            continue
        iguales = int((d == 0).sum())
        filas.append({
            "variable": v, "n_pares": n, "n_iguales": iguales,
            "pct_iguales": iguales / n * 100, "n_con_diferencia": n - iguales,
            "pct_con_diferencia": (n - iguales) / n * 100,
            f"n_{nb}_mayor": int((d > 0).sum()), f"n_{nb}_menor": int((d < 0).sum()),
            f"n_{na}_cero_y_{nb}_no": int(((a == 0) & (b != 0)).sum()),
            "dif_abs_media": d.abs().mean(), "dif_abs_max": d.abs().max(),
            "dif_neta_total": d.sum(),
        })
        cat = pd.cut(d.abs(), bins=bins, labels=etiquetas)
        cuenta = cat.value_counts().reindex(etiquetas).fillna(0).astype(int)
        fila = {"variable": v}
        fila.update({f"|dif| {k}": int(x) for k, x in cuenta.items()})
        dist.append(fila)
    return pd.DataFrame(filas), pd.DataFrame(dist)


def tabla_estadisticas(ambas, columnas, na, nb):
    filas = []
    for v in columnas:
        a, b = ambas[f"{v}__A"], ambas[f"{v}__B"]
        ok = a.notna() & b.notna()
        a, b = a[ok], b[ok]
        for nombre, serie in ((na, a), (nb, b), (f"Dif ({nb}-{na})", b - a), ("|Dif|", (b - a).abs())):
            f = {"variable": v, "serie": nombre}
            f.update(estadisticas(serie))
            filas.append(f)
    return pd.DataFrame(filas)


def totales_y_proporciones(ambas, columnas, partidos, c_val, c_bl, c_nu, na, nb):
    """Totales por variable y proporciones (votos por partido y tasas de blancos/nulos)."""
    suma = {}
    filas_t = []
    for v in columnas:
        a, b = ambas[f"{v}__A"], ambas[f"{v}__B"]
        ok = a.notna() & b.notna()
        sa, sb = a[ok].sum(), b[ok].sum()
        suma[v] = (sa, sb)
        filas_t.append({
            "variable": v, f"suma_{na}": sa, f"suma_{nb}": sb, "dif_total": sb - sa,
            "dif_pct_total": (sb - sa) / abs(sa) * 100 if sa != 0 else np.nan,
        })

    filas_p = []
    pp = [p for p in partidos if p in suma]
    if len(pp) >= 2:
        ta, tb = sum(suma[p][0] for p in pp), sum(suma[p][1] for p in pp)
        for p in pp:
            pa = suma[p][0] / ta * 100 if ta else np.nan
            pb = suma[p][1] / tb * 100 if tb else np.nan
            filas_p.append({"indicador": f"% de votos de {p} (entre partidos)", f"{na}_%": pa, f"{nb}_%": pb, "dif_puntos_pct": pb - pa})
    if c_val in suma and c_bl in suma and c_nu in suma:
        ea = suma[c_val][0] + suma[c_bl][0] + suma[c_nu][0]
        eb = suma[c_val][1] + suma[c_bl][1] + suma[c_nu][1]
        for etiqueta, col in (("válidos", c_val), ("blancos", c_bl), ("nulos", c_nu)):
            pa = suma[col][0] / ea * 100 if ea else np.nan
            pb = suma[col][1] / eb * 100 if eb else np.nan
            filas_p.append({"indicador": f"Tasa de {etiqueta} (sobre emitidos)", f"{na}_%": pa, f"{nb}_%": pb, "dif_puntos_pct": pb - pa})
    return pd.DataFrame(filas_t), pd.DataFrame(filas_p)


def analisis_por_grupo(ambas, columnas, grupo_cols, p, na, nb):
    """Suma por grupo (departamento, recinto...) y variación porcentual entre fuentes."""
    g = ambas.copy()
    for c in grupo_cols:
        g[c] = g[c].astype("string").fillna("(sin dato)")
    partes = []
    for v in columnas:
        ca, cb = f"{v}__A", f"{v}__B"
        sub = g[grupo_cols + [ca, cb]].dropna(subset=[ca, cb])
        if sub.empty:
            continue
        agg = sub.groupby(grupo_cols).agg(n_registros=(ca, "size"), sa=(ca, "sum"), sb=(cb, "sum")).reset_index()
        agg["dif"] = agg["sb"] - agg["sa"]
        agg["dif_pct"] = pct_dif(agg["sa"], agg["sb"])
        fin = agg["dif_pct"].replace([np.inf, -np.inf], np.nan)
        sd = fin.std(ddof=1)
        agg["z_dif_pct_entre_grupos"] = (fin - fin.mean()) / sd if sd and sd > 0 else 0.0
        agg["supera_umbral"] = (agg["dif"].abs() >= p.umbral_abs) & (agg["dif_pct"].abs() >= p.umbral_pct)
        agg.insert(len(grupo_cols), "variable", v)
        agg = agg.rename(columns={"sa": f"suma_{na}", "sb": f"suma_{nb}"})
        partes.append(agg)
    return _limpia_inf(pd.concat(partes, ignore_index=True)) if partes else pd.DataFrame()


# --------------------------------------------------------------------------
# 4. Correlación y pruebas de hipótesis
# --------------------------------------------------------------------------
def tabla_pruebas(ambas, columnas):
    filas = []
    for v in columnas:
        a, b = ambas[f"{v}__A"], ambas[f"{v}__B"]
        ok = a.notna() & b.notna()
        a, b = a[ok], b[ok]
        n = len(a)
        f = {"variable": v, "n": n, "pearson_r": np.nan, "pearson_p": np.nan,
             "spearman_rho": np.nan, "spearman_p": np.nan, "r2": np.nan,
             "media_dif": np.nan, "ic95_inf": np.nan, "ic95_sup": np.nan,
             "t_pareada": np.nan, "p_t_pareada": np.nan}
        if n >= 3 and a.std() > 0 and b.std() > 0:
            f["pearson_r"] = a.corr(b)
            f["spearman_rho"] = a.rank().corr(b.rank())  # Spearman = Pearson sobre rangos (sin scipy)
            f["r2"] = f["pearson_r"] ** 2
            if _sp is not None:
                f["pearson_p"] = _sp.pearsonr(a, b)[1]
                f["spearman_p"] = _sp.spearmanr(a, b)[1]
        if n >= 2:
            d = b - a
            f["media_dif"] = d.mean()
            sd = d.std(ddof=1)
            if sd > 0:
                se = sd / math.sqrt(n)
                t = f["media_dif"] / se
                if _sp is not None:
                    p = 2 * _sp.t.sf(abs(t), n - 1)
                    crit = _sp.t.ppf(0.975, n - 1)
                else:  # aproximación normal (válida con n grande)
                    p = math.erfc(abs(t) / math.sqrt(2))
                    crit = 1.96
                f.update(t_pareada=t, p_t_pareada=p,
                         ic95_inf=f["media_dif"] - crit * se, ic95_sup=f["media_dif"] + crit * se)
            else:
                f.update(ic95_inf=f["media_dif"], ic95_sup=f["media_dif"],
                         p_t_pareada=1.0 if f["media_dif"] == 0 else 0.0)
        filas.append(f)
    return pd.DataFrame(filas)


# --------------------------------------------------------------------------
# 5. Detección de anomalías (z-score, percentil, umbral)
# --------------------------------------------------------------------------
def detectar_anomalias(ambas, columnas, claves, ctx_cols, p, na, nb):
    ctx_sel = [c for c in (resolver_columna(x, ctx_cols) for x in CONTEXTO_PREFERIDO) if c]
    largos, resumen = [], []
    for v in columnas:
        a, b = ambas[f"{v}__A"], ambas[f"{v}__B"]
        d = b - a
        validos = d.notna()
        if validos.sum() < 2:
            continue
        mu, sd = d.mean(), d.std(ddof=1)
        z = (d - mu) / sd if sd > 0 else pd.Series(0.0, index=d.index)
        z[~validos] = np.nan
        absd = d.abs()
        no_cero = absd[absd > 0]
        lim_p = no_cero.quantile(p.percentil / 100) if len(no_cero) else np.inf
        pct = pct_dif(a, b)

        # Piso de materialidad: diferencias menores que `umbral_abs` votos nunca se marcan
        # (casi todas las diferencias son 0, así que su desviación estándar es diminuta y
        # cualquier diferencia de 1-3 votos tendría un z-score enorme sin ser relevante).
        piso = absd >= p.umbral_abs
        r_z = (z.abs() >= p.umbral_z) & piso
        r_p = (absd >= lim_p) & piso
        r_u = (pct.abs() >= p.umbral_pct) & piso
        n_reglas = r_z.astype(int) + r_p.astype(int) + r_u.astype(int)
        marcado = piso & (n_reglas >= p.min_reglas)

        resumen.append({
            "variable": v, "n_pares": int(validos.sum()), "media_dif": mu, "desv_est_dif": sd,
            f"limite_percentil_{p.percentil:g}": lim_p if np.isfinite(lim_p) else np.nan,
            "n_sobre_piso": int(piso.sum()),
            "n_regla_zscore": int(r_z.sum()), "n_regla_percentil": int(r_p.sum()),
            "n_regla_porcentaje": int(r_u.sum()), f"n_marcados_(>= {p.min_reglas} reglas)": int(marcado.sum()),
        })
        if marcado.any():
            t = ambas.loc[marcado, claves + ctx_sel].copy()
            t["variable"] = v
            t[f"valor_{na}"], t[f"valor_{nb}"] = a[marcado], b[marcado]
            t["dif"], t["dif_pct"] = d[marcado], pct[marcado]
            t["base_cero"] = (a[marcado] == 0) & (d[marcado] != 0)
            t["z_score"] = z[marcado]
            t["regla_zscore"], t["regla_percentil"], t["regla_porcentaje"] = r_z[marcado], r_p[marcado], r_u[marcado]
            t["n_reglas"] = n_reglas[marcado]
            largos.append(t)

    resumen = pd.DataFrame(resumen)
    col_marc = f"n_marcados_(>= {p.min_reglas} reglas)"
    if largos:
        largo = pd.concat(largos, ignore_index=True)
        largo["_abs_z"] = largo["z_score"].abs()
        largo = largo.sort_values(["n_reglas", "_abs_z"], ascending=False).drop(columns="_abs_z").reset_index(drop=True)
        largo = _limpia_inf(largo)
        por_registro = (largo.groupby(claves)
                        .agg(n_variables_marcadas=("variable", "nunique"),
                             variables=("variable", lambda s: ", ".join(sorted(set(s)))),
                             max_abs_z=("z_score", lambda s: s.abs().max()))
                        .reset_index().sort_values(["n_variables_marcadas", "max_abs_z"], ascending=False))
    else:
        largo = pd.DataFrame()
        por_registro = pd.DataFrame()
    return largo, por_registro, resumen, col_marc


# --------------------------------------------------------------------------
# 6. Consistencia interna de cada fuente
# --------------------------------------------------------------------------
def resolver_perfil(df, args):
    cols = df.columns
    partidos = [resolver_columna(p, cols) for p in (args.partidos or PARTIDOS_POR_DEFECTO)]
    return {
        "partidos": [p for p in partidos if p],
        "validos": resolver_columna(args.col_validos, cols),
        "blancos": resolver_columna(args.col_blancos, cols),
        "nulos": resolver_columna(args.col_nulos, cols),
        "inscritos": resolver_columna(args.col_inscritos, cols),
    }


def consistencia_interna(df, nombre, perfil, claves):
    """Alertas aritméticas dentro de una fuente (no comparan entre fuentes)."""
    col_el = resolver_columna("Elección", df.columns)
    subconjuntos = [("Todas", df)]
    varias = bool(col_el) and df[col_el].nunique() > 1
    if varias:  # una elección = un bloque aparte; no se mezclan
        subconjuntos += [(str(k), g) for k, g in df.groupby(col_el)]
    ctx = [c for c in (resolver_columna(x, df.columns) for x in CONTEXTO_PREFERIDO) if c]

    resumen, detalle = [], []
    for sub_nombre, sub in subconjuntos:
        reglas = []
        if len(perfil["partidos"]) >= 2 and perfil["validos"]:
            suma = sub[perfil["partidos"]].sum(axis=1, min_count=len(perfil["partidos"]))
            dif = suma - sub[perfil["validos"]]
            reglas.append(("Suma de partidos ≠ votos válidos", dif.notna(), dif.abs() > 0, suma, sub[perfil["validos"]], dif))
        if perfil["validos"] and perfil["blancos"] and perfil["nulos"] and perfil["inscritos"]:
            emit = sub[[perfil["validos"], perfil["blancos"], perfil["nulos"]]].sum(axis=1, min_count=3)
            dif = emit - sub[perfil["inscritos"]]
            reglas.append(("Válidos+blancos+nulos > inscritos", dif.notna(), dif > 0, emit, sub[perfil["inscritos"]], dif))
        for regla, evaluable, falla, calc, ref, dif in reglas:
            n_eval, n_falla = int(evaluable.sum()), int((falla & evaluable).sum())
            resumen.append({
                "fuente": nombre, "subconjunto": sub_nombre, "regla": regla,
                "n_evaluados": n_eval, "n_inconsistentes": n_falla,
                "pct_inconsistentes": n_falla / n_eval * 100 if n_eval else np.nan,
                "dif_abs_media_en_inconsistentes": dif[falla & evaluable].abs().mean() if n_falla else np.nan,
                "dif_abs_max": dif[falla & evaluable].abs().max() if n_falla else np.nan,
            })
            if sub_nombre != "Todas" or not varias:
                t = sub.loc[falla & evaluable, claves + [c for c in ctx if c not in claves]].copy()
                t.insert(0, "fuente", nombre)
                t["regla"], t["valor_calculado"], t["valor_referencia"], t["diferencia"] = (
                    regla, calc[falla & evaluable], ref[falla & evaluable], dif[falla & evaluable])
                detalle.append(t)
    detalle = pd.concat(detalle, ignore_index=True) if detalle else pd.DataFrame()
    return pd.DataFrame(resumen), detalle


# --------------------------------------------------------------------------
# 7. Gráficos
# --------------------------------------------------------------------------
def _grid(n, ancho=5.0, alto=3.5, ncols=3):
    ncols = min(ncols, max(n, 1))
    nrows = math.ceil(n / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ancho * ncols, alto * nrows), squeeze=False)
    flat = list(axes.ravel())
    for ax in flat[n:]:
        ax.axis("off")
    return fig, flat[:n]


def grafico_histogramas(ambas, columnas, ruta, na, nb):
    """Histograma de las diferencias distintas de cero (las iguales a 0 se cuentan en el título)."""
    fig, axes = _grid(len(columnas))
    for ax, v in zip(axes, columnas):
        d = (ambas[f"{v}__B"] - ambas[f"{v}__A"]).dropna()
        iguales = int((d == 0).sum())
        nz = d[d != 0]
        ax.set_title(f"{v}  ({iguales} iguales a 0)", fontsize=10)
        if nz.empty:
            ax.text(0.5, 0.5, "sin diferencias", ha="center", va="center", transform=ax.transAxes)
            ax.set_xticks([])
            ax.set_yticks([])
            continue
        lo, hi = nz.quantile([0.01, 0.99])
        if lo == hi:
            lo, hi = lo - 1, hi + 1
        ax.hist(nz.clip(lo, hi), bins=np.linspace(lo, hi, 41), color=COLOR_B, edgecolor="white")
        ax.axvline(0, color="black", lw=0.8)
        ax.set_xlabel(f"{nb} − {na}  ({len(nz)} diferencias)", fontsize=8)
    fig.suptitle(f"Diferencias ({nb} − {na}) distintas de cero; extremos (1 % por lado) agrupados en los bordes", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def grafico_dispersion(ambas, columnas, tabla_p, ruta, na, nb):
    fig, axes = _grid(len(columnas))
    rs = dict(zip(tabla_p["variable"], tabla_p["pearson_r"])) if not tabla_p.empty else {}
    for ax, v in zip(axes, columnas):
        par = ambas[[f"{v}__A", f"{v}__B"]].dropna()
        if len(par) > 15000:
            par = par.sample(15000, random_state=0)
        ax.scatter(par.iloc[:, 0], par.iloc[:, 1], s=6, alpha=0.35, color=COLOR_A)
        if len(par):
            m = float(max(par.max()))
            ax.plot([0, m], [0, m], color="red", lw=0.9)
        r = rs.get(v, np.nan)
        ax.set_title(f"{v}  (r = {r:.4f})" if pd.notna(r) else v, fontsize=10)
        ax.set_xlabel(na, fontsize=8)
        ax.set_ylabel(nb, fontsize=8)
    fig.suptitle(f"{na} vs {nb} por registro (línea roja: igualdad)", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def grafico_proporciones(prop, ruta, na, nb):
    p = prop[prop["indicador"].str.startswith("% de votos")].reset_index(drop=True)
    if p.empty:
        return False
    x = np.arange(len(p))
    fig, ax = plt.subplots(figsize=(max(7, 0.9 * len(p) + 3), 5))
    ax.bar(x - 0.2, p[f"{na}_%"], 0.4, label=na, color=COLOR_A)
    ax.bar(x + 0.2, p[f"{nb}_%"], 0.4, label=nb, color=COLOR_B)
    etiquetas = [s.replace(" (entre partidos)", "").replace("% de votos de ", "").replace(" (sobre emitidos)", "") for s in p["indicador"]]
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas, rotation=40, ha="right", fontsize=8)
    ax.set_ylabel("%")
    ax.set_title("% de votos por partido en cada fuente (registros presentes en ambas)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)
    return True


def grafico_anomalias(resumen, col_marc, ruta):
    fig, ax = plt.subplots(figsize=(max(7, 0.8 * len(resumen) + 3), 4.5))
    ax.bar(resumen["variable"], resumen[col_marc], color="#d62728")
    ax.set_ylabel("registros marcados")
    ax.set_title(f"Registros marcados para revisión por variable ({col_marc.split('_', 2)[-1]})")
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right", fontsize=8)
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


# --------------------------------------------------------------------------
# Salida: Excel, CSV y resumen en Markdown
# --------------------------------------------------------------------------
def escribir_excel(ruta: Path, hojas: dict):
    from openpyxl.utils import get_column_letter
    with pd.ExcelWriter(ruta, engine="openpyxl") as w:
        for nombre, df in hojas.items():
            nombre = nombre[:31]
            df = _limpia_inf(df) if len(df.columns) else pd.DataFrame({"info": ["(sin datos)"]})
            df = df.round(4)
            df.to_excel(w, sheet_name=nombre, index=False)
            ws = w.sheets[nombre]
            ws.freeze_panes = "A2"
            for i, col in enumerate(df.columns, 1):
                muestra = max((len(str(x)) for x in df[col].head(300)), default=0)
                ws.column_dimensions[get_column_letter(i)].width = min(max(len(str(col)), muestra) + 2, 45)


def _fmt(x):
    if pd.isna(x):
        return "—"
    if isinstance(x, (bool, np.bool_)):
        return "sí" if x else "no"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, (float, np.floating)):
        if float(x).is_integer():
            return f"{x:.0f}"
        return f"{x:.1e}" if 0 < abs(x) < 0.001 else f"{x:.3f}"
    return str(x)


def md_tabla(df: pd.DataFrame, max_filas=25, columnas=None) -> str:
    if df is None or df.empty:
        return "_(sin datos)_\n"
    d = df[columnas] if columnas else df
    filas = ["| " + " | ".join(map(str, d.columns)) + " |", "|" + "|".join("---" for _ in d.columns) + "|"]
    for _, r in d.head(max_filas).iterrows():
        filas.append("| " + " | ".join(_fmt(x) for x in r) + " |")
    if len(d) > max_filas:
        filas.append(f"\n_(se muestran {max_filas} de {len(d)} filas; ver el Excel/CSV para el detalle)_")
    return "\n".join(filas) + "\n"


def _md_grupos(grupos: pd.DataFrame, args) -> str:
    if grupos.empty:
        return "_(sin datos)_\n"
    sobre = grupos[grupos["supera_umbral"]]
    orden = lambda d: d.sort_values("dif_pct", key=abs, ascending=False)  # noqa: E731
    if sobre.empty:
        return (f"_Ningún grupo supera los umbrales (|dif %| ≥ {args.umbral_pct:g} y |dif| ≥ {args.umbral_abs:g}). "
                "Mayores variaciones porcentuales:_\n\n" + md_tabla(orden(grupos), max_filas=5))
    return md_tabla(orden(sobre))


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def parsear_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Compara dos fuentes de datos electorales (Excel/CSV/JSON/URL) y aplica estadística descriptiva, "
                    "comparación, correlación y detección de anomalías.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("fuente_a", help="Ruta o URL de la fuente A (p. ej. TREP).")
    ap.add_argument("fuente_b", help="Ruta o URL de la fuente B (p. ej. cómputo oficial).")
    ap.add_argument("--nombre-a", default="A", help="Etiqueta de la fuente A en los reportes.")
    ap.add_argument("--nombre-b", default="B", help="Etiqueta de la fuente B en los reportes.")
    ap.add_argument("--hoja-a", default=None, help="Hoja de Excel de A (por defecto, la primera).")
    ap.add_argument("--hoja-b", default=None, help="Hoja de Excel de B (por defecto, la primera).")
    ap.add_argument("--filtro-a", action="append", metavar="COL=VALOR", help="Filtra A (repetible).")
    ap.add_argument("--filtro-b", action="append", metavar="COL=VALOR", help="Filtra B (repetible).")
    ap.add_argument("--clave", nargs="+", help="Columnas que identifican cada registro. "
                                                "Por defecto: 'Código Mesa' y 'Elección'.")
    ap.add_argument("--columnas", nargs="+", help="Variables numéricas a comparar (por defecto, todas las numéricas comunes).")
    ap.add_argument("--agrupar", nargs="+", default=None,
                    help="Columnas para comparar por grupo (p. ej. Departamento, o Recinto). Por defecto: Departamento.")
    ap.add_argument("--partidos", nargs="+", help="Columnas de partidos (para proporciones y consistencia).")
    ap.add_argument("--col-validos", default=COL_VALIDOS)
    ap.add_argument("--col-blancos", default=COL_BLANCOS)
    ap.add_argument("--col-nulos", default=COL_NULOS)
    ap.add_argument("--col-inscritos", default=COL_INSCRITOS)
    ap.add_argument("--umbral-abs", type=float, default=5.0,
                    help="PISO: diferencias con |dif| menor que este valor (en votos) nunca se marcan.")
    ap.add_argument("--umbral-z", type=float, default=3.0, help="Regla 1: |z-score| de la diferencia >= valor.")
    ap.add_argument("--percentil", type=float, default=99.0,
                    help="Regla 2: |dif| >= este percentil de las |dif| distintas de cero.")
    ap.add_argument("--umbral-pct", type=float, default=10.0, help="Regla 3: |dif %%| (respecto de A) >= valor.")
    ap.add_argument("--min-reglas", type=int, default=2, choices=[1, 2, 3],
                    help="Reglas (de las 3) que debe cumplir un registro, además del piso, para ser marcado.")
    ap.add_argument("--top", type=int, default=1000, help="Filas de anomalías incluidas en el Excel (el CSV tiene todas).")
    ap.add_argument("--salida", default="resultados", help="Carpeta donde se crea el reporte.")
    ap.add_argument("--sin-graficos", action="store_true", help="No generar gráficos PNG.")
    ap.add_argument("--depurar", action="store_true", help="Mostrar el traceback completo si ocurre un error.")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parsear_args(argv)
    na, nb = args.nombre_a, args.nombre_b
    if na == nb:
        print("Error: --nombre-a y --nombre-b deben ser distintos.", file=sys.stderr)
        return 2

    try:
        print(f"[1/7] Cargando fuentes...\n      {na}: {args.fuente_a}\n      {nb}: {args.fuente_b}")
        raw_a = cargar_fuente(args.fuente_a, args.hoja_a)
        raw_b = alinear_columnas(raw_a, cargar_fuente(args.fuente_b, args.hoja_b))
        raw_a = aplicar_filtros(raw_a, args.filtro_a, na)
        raw_b = aplicar_filtros(raw_b, args.filtro_b, nb)

        claves = elegir_claves(raw_a, raw_b, args.clave)
        columnas = elegir_columnas(raw_a, raw_b, claves, args.columnas)
        print(f"      Clave: {claves}\n      Variables comparadas ({len(columnas)}): {columnas}")

        print("[2/7] Limpieza...")
        perfil_a, perfil_b = resolver_perfil(raw_a, args), resolver_perfil(raw_b, args)

        def num_de(perfil):
            extra = perfil["partidos"] + [perfil[k] for k in ("validos", "blancos", "nulos", "inscritos") if perfil[k]]
            return list(dict.fromkeys(columnas + extra))

        a, inf_a, col_a, dup_a = limpiar(raw_a, claves, num_de(perfil_a), na)
        b, inf_b, col_b, dup_b = limpiar(raw_b, claves, num_de(perfil_b), nb)

        for inf in (inf_a, inf_b):
            if inf["filas_con_clave_repetida"] or inf["filas_sin_clave_descartadas"]:
                print(f"      ⚠ Fuente {inf['fuente']}: {inf['filas_con_clave_repetida']} filas con clave repetida "
                      f"({inf['filas_duplicadas_descartadas']} descartadas, se conserva la primera) y "
                      f"{inf['filas_sin_clave_descartadas']} filas sin clave.\n"
                      "        Si la clave tiene más de 15 dígitos y el archivo pasó por Excel, pudo perder precisión: "
                      "guarde esa columna como TEXTO. Revise detalle/claves_duplicadas.csv.")

        print("[3/7] Uniendo fuentes por clave y comparando...")
        union, ambas, ctx_cols = construir_comparacion(a, b, claves, columnas)
        n_ambas = len(ambas)
        if n_ambas == 0:
            raise ValueError("Ningún registro coincide por clave entre las dos fuentes. Revise --clave y los filtros.")
        n_solo_a, n_solo_b = int((union.origen == "solo_A").sum()), int((union.origen == "solo_B").sum())
        print(f"      Registros: {na}={len(a)}, {nb}={len(b)}, en ambas={n_ambas}, solo {na}={n_solo_a}, solo {nb}={n_solo_b}")

        concord, distrib = tabla_concordancia(ambas, columnas, na, nb)
        estad = tabla_estadisticas(ambas, columnas, na, nb)
        totales, proporciones = totales_y_proporciones(
            ambas, columnas, perfil_a["partidos"], perfil_a["validos"], perfil_a["blancos"], perfil_a["nulos"], na, nb)

        print("[4/7] Correlación y pruebas...")
        pruebas = tabla_pruebas(ambas, columnas)

        print("[5/7] Detección de anomalías (z-score, percentil, umbral)...")
        anom, por_registro, resumen_anom, col_marc = detectar_anomalias(ambas, columnas, claves, ctx_cols, args, na, nb)

        agr_pedidas = args.agrupar or ["Departamento"]
        grupo_cols = [c for c in (resolver_columna(x, ambas.columns) for x in agr_pedidas) if c]
        if args.agrupar and len(grupo_cols) < len(args.agrupar):
            print("      Aviso: alguna columna de --agrupar no existe y se omitió.")
        grupos = analisis_por_grupo(ambas, columnas, grupo_cols, args, na, nb) if grupo_cols else pd.DataFrame()

        print("[6/7] Consistencia interna de cada fuente...")
        cons_a, det_a = consistencia_interna(a, na, perfil_a, claves)
        cons_b, det_b = consistencia_interna(b, nb, perfil_b, claves)
        consistencia = pd.concat([cons_a, cons_b], ignore_index=True)
        detalle_incons = pd.concat([det_a, det_b], ignore_index=True)

        # ---------------- Salida ----------------
        print("[7/7] Escribiendo reporte...")
        carpeta = Path(args.salida) / f"comparacion_{datetime.now():%Y%m%d_%H%M%S}"
        (carpeta / "graficos").mkdir(parents=True, exist_ok=True)
        (carpeta / "detalle").mkdir(exist_ok=True)

        calidad_global = pd.DataFrame([inf_a, inf_b])
        calidad_cols = pd.concat([col_a, col_b], ignore_index=True)
        resumen_kv = pd.DataFrame([
            ("Fecha de ejecución", f"{datetime.now():%Y-%m-%d %H:%M:%S}"),
            (f"Fuente {na}", args.fuente_a), (f"Fuente {nb}", args.fuente_b),
            ("Filtros A / B", f"{args.filtro_a or '-'} / {args.filtro_b or '-'}"),
            ("Clave de unión", ", ".join(claves)), ("Variables comparadas", ", ".join(columnas)),
            (f"Registros {na} (limpios)", len(a)), (f"Registros {nb} (limpios)", len(b)),
            ("Registros en ambas fuentes", n_ambas), (f"Solo en {na}", n_solo_a), (f"Solo en {nb}", n_solo_b),
            ("Piso: |dif| >=", args.umbral_abs), ("Regla 1: |z| >=", args.umbral_z),
            ("Regla 2: percentil de |dif| no nulas", args.percentil), ("Regla 3: |dif %| >=", args.umbral_pct),
            ("Reglas mínimas para marcar (además del piso)", args.min_reglas),
            ("Valores p", "scipy (exactos)" if _sp else "aprox. normal (instale scipy para valores exactos)"),
            ("Aviso", AVISO),
        ], columns=["Concepto", "Valor"])

        hojas = {
            "Resumen": resumen_kv, "Calidad_fuentes": calidad_global, "Calidad_columnas": calidad_cols,
            "Estadisticas": estad, "Concordancia": concord, "Distribucion_dif": distrib,
            "Totales": totales, "Proporciones": proporciones, "Correlacion_pruebas": pruebas,
            "Resumen_anomalias": resumen_anom, f"Anomalias_top{args.top}": anom.head(args.top),
            "Registros_a_revisar": por_registro.head(args.top), "Por_grupo": grupos.head(100000),
            "Consistencia_interna": consistencia,
        }
        escribir_excel(carpeta / "reporte.xlsx", hojas)

        det = union.copy()
        for v in columnas:
            det[f"{v}__dif"] = det[f"{v}__B"] - det[f"{v}__A"]
        det.columns = [c.replace("__A", f"_{na}").replace("__B", f"_{nb}").replace("__dif", "_dif") for c in det.columns]
        det.to_csv(carpeta / "detalle" / "comparacion_por_registro.csv", index=False, encoding="utf-8-sig")
        if len(anom):
            _limpia_inf(anom).to_csv(carpeta / "detalle" / "anomalias_completo.csv", index=False, encoding="utf-8-sig")
        if len(detalle_incons):
            detalle_incons.to_csv(carpeta / "detalle" / "inconsistencias_internas.csv", index=False, encoding="utf-8-sig")
        if len(dup_a) or len(dup_b):
            pd.concat([dup_a.assign(fuente=na), dup_b.assign(fuente=nb)]).to_csv(
                carpeta / "detalle" / "claves_duplicadas.csv", index=False, encoding="utf-8-sig")
        cols_sin = claves + [c for c in ("origen",) if c in union.columns]
        union.loc[union.origen != "ambas", cols_sin].to_csv(
            carpeta / "detalle" / "registros_sin_pareja.csv", index=False, encoding="utf-8-sig")

        graficos = []
        if not args.sin_graficos:
            grafico_histogramas(ambas, columnas, carpeta / "graficos" / "hist_diferencias.png", na, nb)
            grafico_dispersion(ambas, columnas, pruebas, carpeta / "graficos" / "dispersion_A_vs_B.png", na, nb)
            graficos = ["hist_diferencias.png", "dispersion_A_vs_B.png"]
            if not proporciones.empty and grafico_proporciones(proporciones, carpeta / "graficos" / "proporciones.png", na, nb):
                graficos.append("proporciones.png")
            if not resumen_anom.empty:
                grafico_anomalias(resumen_anom, col_marc, carpeta / "graficos" / "anomalias_por_variable.png")
                graficos.append("anomalias_por_variable.png")

        total_marcados = len(anom)
        regs_marcados = len(por_registro)
        md = [
            f"# Comparación de fuentes: {na} vs {nb}\n",
            f"> **Advertencia.** {AVISO}\n",
            "## 1. Cobertura y calidad de datos\n",
            md_tabla(pd.DataFrame([
                {"concepto": f"Registros {na}", "valor": len(a)}, {"concepto": f"Registros {nb}", "valor": len(b)},
                {"concepto": "En ambas fuentes", "valor": n_ambas},
                {"concepto": f"Solo en {na}", "valor": n_solo_a}, {"concepto": f"Solo en {nb}", "valor": n_solo_b},
                {"concepto": "Duplicados descartados (A + B)", "valor": inf_a["filas_duplicadas_descartadas"] + inf_b["filas_duplicadas_descartadas"]},
            ])),
            "## 2. Concordancia por variable\n", md_tabla(concord, columnas=["variable", "n_pares", "pct_iguales", "pct_con_diferencia", "dif_abs_media", "dif_abs_max", "dif_neta_total"]),
            "## 3. Totales y proporciones\n", md_tabla(totales), md_tabla(proporciones),
            "## 4. Correlación y pruebas\n",
            md_tabla(pruebas, columnas=["variable", "n", "pearson_r", "spearman_rho", "media_dif", "ic95_inf", "ic95_sup", "p_t_pareada"]),
            "_Con muchos registros, incluso diferencias mínimas resultan estadísticamente significativas: "
            "interprete también la magnitud (media de la diferencia e IC 95 %)._\n",
            "## 5. Detección de anomalías\n",
            f"Piso: solo se consideran diferencias con |dif| ≥ {args.umbral_abs:g} votos. Reglas: (1) |z| ≥ {args.umbral_z:g}; "
            f"(2) |dif| ≥ percentil {args.percentil:g} de las diferencias no nulas; (3) |dif %| ≥ {args.umbral_pct:g}. "
            f"Se marca un registro-variable si supera el piso y cumple al menos {args.min_reglas} reglas.\n",
            f"**{total_marcados}** casos registro-variable marcados en **{regs_marcados}** registros.\n",
            md_tabla(resumen_anom),
            "## 6. Comparación por grupo\n",
            _md_grupos(grupos, args),
            "## 7. Consistencia interna de cada fuente\n", md_tabla(consistencia),
            "## 8. Archivos generados\n",
            "- `reporte.xlsx`: tablas resumen (estadísticas, concordancia, pruebas, anomalías, grupos, consistencia).\n"
            "- `detalle/`: CSV completos (comparación por registro, anomalías, inconsistencias, registros sin pareja).\n"
            + ("".join(f"- `graficos/{g}`\n" for g in graficos)),
            "## 9. Limitaciones\n",
            "- Los resultados son indicadores reproducibles para priorizar revisión; no sustituyen auditorías ni peritajes.\n"
            "- Las reglas de cómputo (válidos, blancos, nulos, inscritos) pueden variar por elección; confirmar con documentación oficial.\n"
            "- Solo se comparan registros presentes en ambas fuentes; los demás se listan en `detalle/registros_sin_pareja.csv`.\n"
            "- Las elecciones distintas se mantienen separadas por la clave; no se mezclan sus cifras.\n",
        ]
        (carpeta / "resumen.md").write_text("\n".join(md), encoding="utf-8")

    except (FileNotFoundError, ValueError, KeyError) as e:
        if args.depurar:
            raise
        print(f"\nError: {e}", file=sys.stderr)
        return 1

    print(f"\nListo. Reporte en: {carpeta.resolve()}")
    print(f"  Registros comparados: {n_ambas} | casos marcados: {total_marcados} en {regs_marcados} registros")
    print("  Recuerde: una anomalía estadística no es una prueba de fraude.")
    return 0


if __name__ == "__main__":
    sys.exit(main())