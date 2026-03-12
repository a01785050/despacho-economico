"""Simulador de Despacho Económico — México"""
import streamlit as st

st.set_page_config(
    page_title="Despacho Económico MX",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600;700&family=Inter:wght@400;500;600&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    h1, h2, h3 { font-family: 'Source Serif 4', Georgia, serif; color: #1A1A2E; }
    .block-container { max-width: 900px; padding-top: 2rem; }
    div[data-testid="stSidebar"] { background-color: #E8ECF1; }
    .cbox {
        background: white; border: 1px solid #D1D5DB;
        border-radius: 8px; padding: 1.2rem; margin-bottom: 1rem;
    }
    .cbox h4 { margin-top: 0; color: #2E4057; }
</style>
""", unsafe_allow_html=True)

st.title("Simulador de Despacho Económico")
st.markdown("**Sistemas eléctricos de México: SIN, BCA, BCS**")
st.markdown("---")

st.header("Qué es esto y cómo funciona")
st.markdown("""
Esta herramienta simula cómo se decide **qué plantas de electricidad prender en cada hora del día**
para cubrir la demanda de un sistema eléctrico al menor costo posible.
En la realidad, el CENACE hace esto diariamente. Aquí lo replicamos de forma simplificada
usando datos reales de demanda y un modelo de optimización matemática.
""")

st.header("Conceptos clave")
col1, col2 = st.columns(2)
with col1:
    st.markdown('<div class="cbox"><h4>Demanda eléctrica</h4>La electricidad que necesitan hogares, industrias y comercios cada hora. Cambia durante el día y según la temporada. Los datos vienen directamente del CENACE.</div>', unsafe_allow_html=True)
    st.markdown('<div class="cbox"><h4>Despacho económico</h4>Decidir cuánta electricidad genera cada planta en cada hora, minimizando el costo total. Las plantas baratas se despachan primero; las caras solo cuando no alcanza.</div>', unsafe_allow_html=True)
    st.markdown('<div class="cbox"><h4>Curva de orden de mérito</h4>Ordena todas las plantas de la más barata a la más cara. La última planta necesaria para cubrir la demanda fija el precio marginal del sistema.</div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="cbox"><h4>Tecnologías de generación</h4>México usa 11+ tecnologías: nuclear, geotérmica, hidroeléctrica, solar, eólica, cogeneración, ciclo combinado, termoeléctrica, turbogás, combustión interna y fuel oil.</div>', unsafe_allow_html=True)
    st.markdown('<div class="cbox"><h4>Perfiles renovables</h4>El sol y el viento no están siempre. Los perfiles se obtienen de Renewables.ninja (datos meteorológicos reales) o con modelos físicos basados en la ubicación.</div>', unsafe_allow_html=True)
    st.markdown('<div class="cbox"><h4>PyPSA y HiGHS</h4>PyPSA es una librería de Python para sistemas eléctricos. HiGHS es el solver que resuelve el problema de optimización con miles de variables en segundos.</div>', unsafe_allow_html=True)

st.header("Cómo usar el simulador")
st.markdown("""
1. **Demanda CENACE** — Descarga datos reales de demanda del CENACE (servicio SWCAEZC). Selecciona sistema, fechas, y descarga. Se guarda en caché.
2. **Despacho Económico** — Usa la demanda descargada para resolver el despacho. Muestra curva de orden de mérito, despacho por hora, precio marginal e indicadores.
3. **Sensibilidad de Costos** — Modifica costos con sliders y observa cómo cambia el despacho.
4. **Batería** — Agrega almacenamiento y compara resultados con/sin batería.
5. **Escenarios** — Ejecuta escenarios predefinidos y compara.
""")

st.header("Fuentes de datos")
st.markdown("""
- **Demanda**: CENACE, Servicio Web SWCAEZC (cantidades asignadas por zona de carga, MDA)
- **Capacidad instalada**: SENER/PRODESEN 2024, reportes CENACE
- **Perfiles VRE**: Renewables.ninja (MERRA-2) o modelo físico sintético
- **Costos marginales**: Literatura del sector eléctrico mexicano
""")
st.markdown("---")
st.caption("Proyecto académico. Resultados indicativos, no replican el despacho real del CENACE.")
