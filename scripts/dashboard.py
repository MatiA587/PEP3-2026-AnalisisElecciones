from pathlib import Path
import io

import plotly.express as px
import streamlit as st

from analisis_anomalias import ARCHIVO, cargar_y_analizar

st.set_page_config(page_title="Auditoría electoral Bolivia 2019", page_icon="📊", layout="wide")
st.title("Auditoría estadística electoral — Bolivia 2019")
st.caption("Solo resultados oficiales de Presidente y Vicepresidente. Las alertas requieren revisión y no prueban fraude.")

uploaded = st.sidebar.file_uploader("Cargar Excel oficial (opcional)", type=["xlsx"])
if uploaded is not None:
    source = io.BytesIO(uploaded.getvalue())
elif ARCHIVO.exists():
    source = ARCHIVO
    st.sidebar.success("Usando el Excel oficial del repositorio.")
else:
    st.warning("No se encontró datos/actas_eg_2019.xlsx. Carga el archivo oficial para comenzar.")
    st.stop()

try:
    with st.spinner("Analizando las actas..."):
        df, resumen, por_departamento = cargar_y_analizar(source)
except Exception as exc:
    st.error(f"No se pudo analizar el archivo: {exc}")
    st.stop()

alertas = df[df["cantidad_alertas"].gt(0)].copy()
alta = df[df["nivel_revision"].eq("Prioridad alta de verificación")]
contextual = df[df["nivel_revision"].eq("Revisión contextual")]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Actas presidenciales", f"{len(df):,}")
c2.metric("Actas con alertas", f"{len(alertas):,}")
c3.metric("Prioridad alta", f"{len(alta):,}")
c4.metric("Revisión contextual", f"{len(contextual):,}")

st.subheader("Resumen de controles")
st.dataframe(resumen, use_container_width=True, hide_index=True)

left, right = st.columns(2)
with left:
    fig = px.bar(
        por_departamento.sort_values("actas_con_alertas", ascending=False),
        x="Departamento", y="actas_con_alertas",
        title="Actas con alertas por departamento",
        labels={"actas_con_alertas": "Actas señaladas", "Departamento": "Departamento"},
    )
    fig.update_layout(xaxis_tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)
with right:
    fig = px.scatter(
        df.dropna(subset=["participacion"]), x="Inscritos", y="participacion",
        color="nivel_revision",
        hover_data=["Departamento", "Municipio", "Recinto", "Número Mesa"],
        title="Participación por mesa según inscritos",
        labels={"participacion": "Participación (proporción)", "Inscritos": "Inscritos"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Distribución de participación")
fig = px.histogram(
    df.dropna(subset=["participacion"]), x="participacion", nbins=40,
    title="Distribución de participación",
    labels={"participacion": "Votos contabilizados / inscritos"},
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Actas que requieren revisión")
filtro = st.selectbox("Nivel de revisión", ["Todas las alertas", "Prioridad alta de verificación", "Revisión contextual"])
if filtro == "Prioridad alta de verificación":
    tabla = alta
elif filtro == "Revisión contextual":
    tabla = contextual
else:
    tabla = alertas

cols = [
    "Departamento", "Provincia", "Municipio", "Recinto", "Número Mesa", "Código Mesa",
    "Inscritos", "Votos Válidos", "Blancos", "Nulos", "suma_votos_partidos",
    "diferencia_validos_vs_partidos", "participacion", "cantidad_alertas", "nivel_revision",
]
st.dataframe(tabla[[c for c in cols if c in tabla.columns]], use_container_width=True, hide_index=True)

st.download_button("Descargar actas señaladas (CSV)", alertas.to_csv(index=False).encode("utf-8-sig"), "actas_con_alertas.csv", "text/csv")
st.download_button("Descargar resumen (CSV)", resumen.to_csv(index=False).encode("utf-8-sig"), "resumen_anomalias.csv", "text/csv")
st.download_button("Descargar resumen por departamento (CSV)", por_departamento.to_csv(index=False).encode("utf-8-sig"), "alertas_por_departamento.csv", "text/csv")

with st.expander("Metodología y límites"):
    st.markdown("""
    - **Integridad aritmética:** votos válidos frente a suma de las nueve organizaciones.
    - **Votos sobre inscritos:** válidos + blancos + nulos superiores a inscritos.
    - **Participación atípica:** IQR dentro del departamento, con al menos ocho observaciones.
    - **Distribución atípica:** IQR por partido dentro del municipio, con al menos ocho mesas.
    - **Calidad:** campos numéricos faltantes, negativos, claves incompletas y duplicadas.
    
    Una alerta no equivale a irregularidad comprobada. Para confirmar un hallazgo se debe cotejar el acta original y considerar el contexto territorial. El análisis no calcula una probabilidad de fraude.
    """)
