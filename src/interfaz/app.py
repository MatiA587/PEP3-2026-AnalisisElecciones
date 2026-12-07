import io

import pandas as pd
import plotly.express as px
import streamlit as st

from src.auditoria.alertas import generar_alertas
from src.auditoria.outliers import alertas_outliers_partido, UMBRAL_Z
from src.datos.cargar import COLUMNAS_REQUERIDAS, HOJA_EXCEL
from src.datos.limpiar import limpiar_actas
from src.interfaz.tabla import unir_alertas

st.set_page_config(page_title="Team Peak - Auditoría de actas", layout="wide")

st.title("Análisis de actas electorales")
st.warning(
    "Una alerta no demuestra fraude: solo señala algo que debe revisarse "
    "con contexto. Los niveles y el umbral de outliers son convenciones "
    "del proyecto, no valores estadísticos."
)


def leer_archivo(archivo):
    nombre = archivo.name.lower()
    if nombre.endswith(".csv"):
        df = pd.read_csv(archivo, encoding="utf-8-sig")
    elif nombre.endswith(".xlsx"):
        df = pd.read_excel(archivo, sheet_name=HOJA_EXCEL)
    else:
        raise ValueError("Use un archivo .csv o .xlsx.")
    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
    if faltantes:
        raise ValueError("Faltan columnas: " + ", ".join(faltantes))
    return df


@st.cache_data(show_spinner="Analizando actas...")
def analizar(contenido, nombre, umbral):
    archivo = io.BytesIO(contenido)
    archivo.name = nombre
    df = limpiar_actas(leer_archivo(archivo))
    arit = generar_alertas(df)
    out = alertas_outliers_partido(df, umbral=umbral)
    return len(df), arit, out


with st.sidebar:
    archivo = st.file_uploader("Archivo de actas", type=["xlsx", "csv"])
    umbral = st.slider("Umbral de outliers (z robusto)", 2.0, 8.0,
                       float(UMBRAL_Z), 0.5)

if archivo is None:
    st.info("Suba un archivo .xlsx (hoja Data) o .csv para comenzar.")
    st.stop()

try:
    total, arit, out = analizar(archivo.getvalue(), archivo.name, umbral)
except ValueError as error:
    st.error(str(error))
    st.stop()

alertas = unir_alertas(arit, out)
con_alerta = alertas["Fila"].nunique()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Actas cargadas", f"{total:,}")
c2.metric("Alertas aritméticas", f"{len(arit):,}")
c3.metric("Alertas de outliers", f"{len(out):,}")
c4.metric("Actas con alguna alerta", f"{con_alerta:,}")

if alertas.empty:
    st.success("No se generaron alertas.")
    st.stop()

col_a, col_b = st.columns(2)
reglas = col_a.multiselect("Regla", sorted(alertas["Regla"].unique()),
                           default=sorted(alertas["Regla"].unique()))
niveles = col_b.multiselect("Nivel", ["Alto", "Moderado", "Informativo"],
                            default=["Alto", "Moderado", "Informativo"])

filtradas = alertas[alertas["Regla"].isin(reglas)
                    & alertas["Nivel"].isin(niveles)]

conteo = (filtradas.groupby(["Regla", "Nivel"]).size()
          .reset_index(name="Alertas"))
if not conteo.empty:
    grafico = px.bar(conteo, x="Regla", y="Alertas", color="Nivel",
                     category_orders={"Nivel": ["Alto", "Moderado",
                                                "Informativo"]})
    st.plotly_chart(grafico, use_container_width=True)

st.caption(f"{len(filtradas):,} alertas mostradas")
st.dataframe(filtradas, use_container_width=True, hide_index=True)

st.download_button(
    "Descargar alertas filtradas (CSV)",
    filtradas.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
    file_name="alertas.csv",
    mime="text/csv",
)