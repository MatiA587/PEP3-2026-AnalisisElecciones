import io

import pandas as pd
import plotly.express as px
import streamlit as st

from src.auditoria.alertas import generar_alertas
from src.auditoria.outliers import alertas_outliers_partido, UMBRAL_Z
from src.auditoria.calidad import (
    alertas_no_numericos, alertas_negativos, alertas_incompletos,
)
from src.auditoria.validaciones import detectar_valores_no_numericos
from src.datos.cargar import leer_actas
from src.datos.limpiar import limpiar_actas
from src.interfaz.tabla import unir_alertas

st.set_page_config(page_title="Team Peak - Auditoría de actas", layout="wide")

st.title("Análisis de actas electorales")
st.warning(
    "Una alerta no demuestra fraude: solo señala algo que debe revisarse "
    "con contexto. Los niveles y el umbral de outliers son convenciones "
    "del proyecto, no valores estadísticos."
)




@st.cache_data(show_spinner="Analizando actas...")
def analizar(contenido, nombre, umbral):
    crudo = leer_actas(io.BytesIO(contenido), nombre)
    no_numericos = detectar_valores_no_numericos(crudo)
    df = limpiar_actas(crudo)
    arit = generar_alertas(df)
    out = alertas_outliers_partido(df, umbral=umbral)
    calidad = unir_alertas(
        alertas_no_numericos(crudo),
        alertas_negativos(df),
        alertas_incompletos(df),
    )
    return len(df), arit, out, no_numericos, calidad

with st.sidebar:
    archivo = st.file_uploader("Archivo de actas", type=["xlsx", "csv"])
    umbral = st.slider("Umbral de outliers (z robusto)", 2.0, 8.0,
                       float(UMBRAL_Z), 0.5)

if archivo is None:
    st.info("Suba un archivo .xlsx (hoja Data) o .csv para comenzar.")
    st.stop()

try:
    total, arit, out, no_numericos, calidad = analizar(
        archivo.getvalue(), archivo.name, umbral
    )
except ValueError as error:
    st.error(str(error))
    st.stop()

if not no_numericos.empty:
    st.warning(
        f"Se encontraron {len(no_numericos):,} celdas no numéricas en "
        "columnas de cantidades. Se trataron como vacías y NO se "
        "evaluaron en las reglas. Revíselas en el archivo original."
    )
    st.dataframe(no_numericos, use_container_width=True, hide_index=True)

alertas = unir_alertas(arit, out, calidad)
con_alerta = alertas["Fila"].nunique()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Actas cargadas", f"{total:,}")
c2.metric("Alertas aritméticas", f"{len(arit):,}")
c3.metric("Alertas de outliers", f"{len(out):,}")
c4.metric("Alertas de calidad", f"{len(calidad):,}")
c5.metric("Actas con alguna alerta", f"{con_alerta:,}")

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

st.download_button(
    "Descargar alertas filtradas (CSV para Excel, separador ;)",
    filtradas.to_csv(index=False, sep=";", encoding="utf-8-sig").encode("utf-8-sig"),
    file_name="alertas_excel.csv",
    mime="text/csv",
)