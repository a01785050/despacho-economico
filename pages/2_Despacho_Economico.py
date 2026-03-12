import streamlit as st
import pandas as pd
from utils.pypsa_model import run_dispatch
from utils.plots import plot_dispatch_stack, plot_marginal_price, plot_merit_order

st.set_page_config(page_title="Despacho Económico", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
</style>""", unsafe_allow_html=True)

st.title("Despacho Económico")

if "demand_df" not in st.session_state:
    st.warning("Primero descarga datos de demanda en la página 'Demanda CENACE'.")
    st.stop()

demand_df = st.session_state["demand_df"]
system = st.session_state.get("demand_system", "SIN")
st.markdown(f"Usando datos de demanda de **{system}** ({len(demand_df)} horas).")

col1, col2 = st.columns(2)
with col1:
    cap_choice = st.selectbox("Capacidades instaladas", ["2024", "2026"])
    cap_file = f"data/capacity_{'2024_by_system' if cap_choice == '2024' else '2026_case'}.csv"
with col2:
    voll = st.slider("VOLL (USD/MWh)", 1000, 15000, 5000, 500)

all_cap = pd.read_csv(cap_file)
capacity_df = all_cap[all_cap["system"] == system].reset_index(drop=True)

if len(capacity_df) == 0:
    st.error(f"No hay datos de capacidad para {system}")
    st.stop()

st.subheader("Curva de orden de mérito")
st.markdown("Tecnologías ordenadas de menor a mayor costo marginal.")
fig_merit = plot_merit_order(capacity_df)
st.plotly_chart(fig_merit, use_container_width=True)

ninja_token = None
with st.expander("Perfiles renovables (Renewables.ninja, opcional)"):
    st.markdown("Token gratuito de [renewables.ninja](https://www.renewables.ninja/register)")
    ninja_token = st.text_input("API Token", type="password")
    if not ninja_token: ninja_token = None

if st.button("Ejecutar despacho"):
    with st.spinner("Optimizando..."):
        results = run_dispatch(system, demand_df, capacity_df, voll=voll, ninja_token=ninja_token)
    if results["status"] != "ok":
        st.error(f"Error en la optimización: {results.get('message', 'desconocido')}")
        st.code(str(results), language="text")
        st.stop()
    st.session_state["dispatch_results"] = results

    dispatch = results["dispatch_by_tech"]
    c1, c2, c3, c4 = st.columns(4)
    total_gen = dispatch[dispatch > 0].sum().sum()
    c1.metric("Generación total", f"{total_gen/1e3:.1f} GWh")
    c2.metric("Costo total", f"{results['total_cost']/1e6:.2f} MUSD")
    c3.metric("Precio marginal prom.", f"{results['marginal_price'].mean():.1f} USD/MWh")
    shed = results["shedding"].sum()
    c4.metric("Load shedding", f"{shed:.0f} MWh",
              delta="Sin cortes" if shed < 1 else "HAY CORTES",
              delta_color="off" if shed < 1 else "inverse")

    st.subheader("Despacho por tecnología")
    st.plotly_chart(plot_dispatch_stack(dispatch), use_container_width=True)
    st.subheader("Precio marginal horario")
    st.plotly_chart(plot_marginal_price(results["marginal_price"]), use_container_width=True)

elif "dispatch_results" in st.session_state:
    results = st.session_state["dispatch_results"]
    dispatch = results["dispatch_by_tech"]
    c1, c2, c3, c4 = st.columns(4)
    total_gen = dispatch[dispatch > 0].sum().sum()
    c1.metric("Generación total", f"{total_gen/1e3:.1f} GWh")
    c2.metric("Costo total", f"{results['total_cost']/1e6:.2f} MUSD")
    c3.metric("Precio marginal prom.", f"{results['marginal_price'].mean():.1f} USD/MWh")
    c4.metric("Load shedding", f"{results['shedding'].sum():.0f} MWh")
    st.plotly_chart(plot_dispatch_stack(dispatch), use_container_width=True)
    st.plotly_chart(plot_marginal_price(results["marginal_price"]), use_container_width=True)
