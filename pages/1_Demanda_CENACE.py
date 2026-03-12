import streamlit as st
import pandas as pd
from datetime import date
from utils.cenace_fetcher import fetch_demand, validate_demand

st.set_page_config(page_title="Demanda CENACE", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
</style>""", unsafe_allow_html=True)

st.title("Descarga de demanda — CENACE")
st.markdown("Datos reales del servicio web SWCAEZC (Cantidades Asignadas por Zona de Carga, MDA).")

col1, col2, col3 = st.columns(3)
with col1:
    system = st.selectbox("Sistema", ["SIN", "BCA", "BCS"])
with col2:
    start = st.date_input("Fecha inicio", value=date(2024, 3, 1), min_value=date(2016, 2, 1))
with col3:
    end = st.date_input("Fecha fin", value=date(2024, 3, 7), min_value=date(2016, 2, 1))

if end < start:
    st.error("La fecha fin debe ser posterior a la fecha inicio.")
    st.stop()

if (end - start).days > 30:
    st.warning("Períodos mayores a 30 días pueden tardar varios minutos.")

if st.button("Descargar de CENACE"):
    progress = st.progress(0)
    status = st.empty()
    status.info("Conectando con CENACE (puede tardar 1-2 min para SIN)...")

    df = fetch_demand(system, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"),
                      use_cache=True, progress_callback=lambda p: progress.progress(p))
    progress.progress(100)

    if len(df) == 0:
        st.error("CENACE no retornó datos. Verifica las fechas (deben ser de 2016 en adelante).")
        st.stop()

    status.success(f"{len(df)} registros obtenidos de CENACE [Datos reales]")
    st.session_state["demand_df"] = df
    st.session_state["demand_system"] = system

    report = validate_demand(df)
    with st.expander("Reporte de calidad"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registros", report["total_rows"])
        c2.metric("NaN", report["nan_count"])
        c3.metric("Negativos", report["negative_count"])
        c4.metric("Huecos", report["temporal_gaps"])
        st.markdown(f"Mín: **{report['min_demand']:.0f} MW** | Máx: **{report['max_demand']:.0f} MW** | Prom: **{report['mean_demand']:.0f} MW**")

    import plotly.graph_objects as go
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["demand_mw"], mode="lines", line=dict(color="#2D5F8A", width=1.5)))
    fig.update_layout(title=f"Demanda horaria — {system}", xaxis_title="Hora", yaxis_title="Demanda (MW)",
                      font=dict(family="Georgia, serif"), paper_bgcolor="#FAFAFA", plot_bgcolor="#FAFAFA")
    st.plotly_chart(fig, use_container_width=True)

elif "demand_df" in st.session_state:
    df = st.session_state["demand_df"]
    sys = st.session_state.get("demand_system", "?")
    st.info(f"Datos en memoria: {len(df)} registros de {sys}")
    import plotly.graph_objects as go
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["demand_mw"], mode="lines", line=dict(color="#2D5F8A", width=1.5)))
    fig.update_layout(title=f"Demanda horaria — {sys}", xaxis_title="Hora", yaxis_title="Demanda (MW)",
                      font=dict(family="Georgia, serif"), paper_bgcolor="#FAFAFA", plot_bgcolor="#FAFAFA")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Selecciona un período y haz clic en Descargar.")
