import streamlit as st
import pandas as pd
from utils.pypsa_model import run_dispatch
from utils.plots import plot_dispatch_stack, plot_battery_soc

st.set_page_config(page_title="Batería", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
</style>""", unsafe_allow_html=True)

st.title("Almacenamiento con batería")

if "demand_df" not in st.session_state:
    st.warning("Primero descarga datos de demanda en la página 'Demanda CENACE'.")
    st.stop()

demand_df = st.session_state["demand_df"]
system = st.session_state.get("demand_system", "SIN")
all_cap = pd.read_csv("data/capacity_2024_by_system.csv")
capacity_df = all_cap[all_cap["system"] == system].reset_index(drop=True)

st.subheader("Configuración de batería")
col1, col2, col3 = st.columns(3)
with col1:
    p_nom = st.slider("Potencia (MW)", 100, 2000, 500, 100)
with col2:
    duration = st.slider("Duración (horas)", 1, 8, 4)
with col3:
    efficiency = st.slider("Eficiencia (%)", 70, 99, 90) / 100

e_nom = p_nom * duration
st.caption(f"Energía total: {e_nom:,.0f} MWh ({duration}h a {p_nom} MW)")

if st.button("Comparar con y sin batería"):
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Sin batería**")
        with st.spinner("Optimizando..."):
            r1 = run_dispatch(system, demand_df, capacity_df)
        if r1["status"] == "ok":
            st.metric("Costo total", f"{r1['total_cost']/1e6:.2f} MUSD")
            st.plotly_chart(plot_dispatch_stack(r1["dispatch_by_tech"], "Sin batería"), use_container_width=True)
    with col2:
        st.markdown("**Con batería**")
        bat = {"p_nom_mw": p_nom, "e_nom_mwh": e_nom, "efficiency": efficiency}
        with st.spinner("Optimizando..."):
            r2 = run_dispatch(system, demand_df, capacity_df, battery_params=bat)
        if r2["status"] == "ok":
            delta = (r2["total_cost"] - r1["total_cost"]) / r1["total_cost"] * 100
            st.metric("Costo total", f"{r2['total_cost']/1e6:.2f} MUSD", delta=f"{delta:+.1f}%")
            st.plotly_chart(plot_dispatch_stack(r2["dispatch_by_tech"], "Con batería"), use_container_width=True)
            if r2.get("battery_soc") is not None:
                st.plotly_chart(plot_battery_soc(r2["battery_soc"]), use_container_width=True)
