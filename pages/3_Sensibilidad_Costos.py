import streamlit as st
import pandas as pd
from utils.pypsa_model import run_dispatch
from utils.plots import plot_dispatch_stack

st.set_page_config(page_title="Sensibilidad de Costos", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
</style>""", unsafe_allow_html=True)

st.title("Sensibilidad de costos")
st.markdown("Ajusta el costo marginal de cada tecnología y observa cómo cambia el despacho.")

if "demand_df" not in st.session_state:
    st.warning("Primero descarga datos de demanda en la página 'Demanda CENACE'.")
    st.stop()

demand_df = st.session_state["demand_df"]
system = st.session_state.get("demand_system", "SIN")
all_cap = pd.read_csv("data/capacity_2024_by_system.csv")
capacity_df = all_cap[all_cap["system"] == system].reset_index(drop=True)

st.subheader("Costos marginales (USD/MWh)")
overrides = {}
cols = st.columns(4)
for i, (_, row) in enumerate(capacity_df.iterrows()):
    tech = row["technology"]
    base = row["marginal_cost_usd_mwh"]
    with cols[i % 4]:
        new_val = st.slider(tech.replace("_"," "), 0, 300, int(base), key=f"cost_{tech}")
        if new_val != base:
            overrides[tech] = new_val

voll = st.slider("VOLL (USD/MWh)", 1000, 15000, 5000, 500)

if st.button("Ejecutar comparación"):
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Caso base**")
        with st.spinner("Optimizando base..."):
            r_base = run_dispatch(system, demand_df, capacity_df, voll=voll)
        if r_base["status"] == "ok":
            st.metric("Costo total", f"{r_base['total_cost']/1e6:.2f} MUSD")
            st.plotly_chart(plot_dispatch_stack(r_base["dispatch_by_tech"], "Base"), use_container_width=True)
    with col2:
        st.markdown("**Costos modificados**")
        with st.spinner("Optimizando modificado..."):
            r_mod = run_dispatch(system, demand_df, capacity_df, voll=voll, cost_overrides=overrides)
        if r_mod["status"] == "ok":
            delta = (r_mod["total_cost"] - r_base["total_cost"]) / r_base["total_cost"] * 100
            st.metric("Costo total", f"{r_mod['total_cost']/1e6:.2f} MUSD", delta=f"{delta:+.1f}%")
            st.plotly_chart(plot_dispatch_stack(r_mod["dispatch_by_tech"], "Modificado"), use_container_width=True)
