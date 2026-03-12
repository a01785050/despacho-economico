import streamlit as st
import pandas as pd
from utils.scenarios import SCENARIOS
from utils.pypsa_model import run_dispatch
from utils.plots import plot_dispatch_stack, plot_scenario_comparison

st.set_page_config(page_title="Escenarios", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
</style>""", unsafe_allow_html=True)

st.title("Escenarios predefinidos")

if "demand_df" not in st.session_state:
    st.warning("Primero descarga datos de demanda en la página 'Demanda CENACE'.")
    st.stop()

demand_df = st.session_state["demand_df"]
system = st.session_state.get("demand_system", "SIN")

for name, cfg in SCENARIOS.items():
    st.markdown(f"**{name}** — {cfg['description']}")
st.markdown("---")

selected = st.multiselect("Escenarios a ejecutar", list(SCENARIOS.keys()),
                          default=list(SCENARIOS.keys())[:2])

if st.button("Ejecutar escenarios seleccionados"):
    all_results = {}
    for name in selected:
        cfg = SCENARIOS[name]
        st.markdown(f"### {name}")
        cap = pd.read_csv(cfg["capacity_file"])
        cap = cap[cap["system"] == system].reset_index(drop=True)
        if "capacity_modifier" in cfg:
            for tech, factor in cfg["capacity_modifier"].items():
                cap.loc[cap["technology"] == tech, "p_nom_mw"] *= factor
        with st.spinner(f"Optimizando {name}..."):
            r = run_dispatch(system, demand_df, cap, voll=cfg["voll"],
                           battery_params=cfg.get("battery"),
                           cost_overrides=cfg.get("cost_overrides"))
        all_results[name] = r
        if r["status"] == "ok":
            c1, c2, c3 = st.columns(3)
            c1.metric("Costo total", f"{r['total_cost']/1e6:.2f} MUSD")
            c2.metric("Precio prom.", f"{r['marginal_price'].mean():.1f} USD/MWh")
            c3.metric("Shedding", f"{r['shedding'].sum():.0f} MWh")
            st.plotly_chart(plot_dispatch_stack(r["dispatch_by_tech"], name), use_container_width=True)
            st.info(f"Lección: {cfg['lesson']}")
        else:
            st.error(f"Error: {r.get('message', 'desconocido')}")
        st.markdown("---")
    if len(all_results) > 1:
        st.subheader("Comparación")
        fig, df_comp = plot_scenario_comparison(all_results)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_comp, use_container_width=True)
