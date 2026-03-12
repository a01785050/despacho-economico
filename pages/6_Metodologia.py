import streamlit as st

st.set_page_config(page_title="Metodología", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400;600&family=Inter:wght@400;500&display=swap');
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif;} html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.block-container{max-width:850px;}
</style>""", unsafe_allow_html=True)

st.title("Metodología y limitaciones")

st.header("Fuente de datos de demanda")
st.markdown("""
Los datos de demanda provienen del servicio web **SWCAEZC** de CENACE, que reporta las
cantidades asignadas de energía eléctrica por zona de carga en el Mercado del Día en Adelanto (MDA).

Para obtener la demanda total de un sistema (ej: SIN), se suman las 101 zonas de carga
que lo componen. Cada consulta a la API está limitada a 10 zonas y 7 días, por lo que
el simulador realiza múltiples consultas y las agrega.

**Nota SSL:** El servidor de CENACE (ws01.cenace.gob.mx) no tiene un certificado SSL válido.
El código usa `verify=False` en las solicitudes HTTP, lo cual es aceptable para lectura
de datos públicos.
""")

st.header("Modelo de optimización")
st.markdown("""
Se usa **PyPSA** (Python for Power System Analysis) con el solver **HiGHS** para resolver
un problema de despacho económico de mínimo costo:

- **Función objetivo:** Minimizar el costo total de generación
- **Restricción principal:** Generación = Demanda en cada hora
- **Restricciones de capacidad:** Cada planta tiene un límite máximo (p_nom)
- **Modelo de red:** Copperplate (un solo nodo por sistema, sin transmisión)
""")

st.header("Tecnologías modeladas")
st.markdown("""
| Tecnología | Tipo | Notas |
|---|---|---|
| Nuclear | Baseload | Opera al 72-90% fijo (Laguna Verde en SIN) |
| Geotérmica | Baseload | Opera al 68-85% fijo (Cerro Prieto en BCA) |
| Hidroeléctrica | Despachable | Factor de planta limitado al 35% |
| Solar | Variable | Perfil basado en posición solar o Renewables.ninja |
| Eólica | Variable | Perfil sintético o Renewables.ninja |
| Cogeneración | Semi-base | Genera calor y electricidad simultáneamente |
| CCGT | Despachable | Ciclo combinado, backbone del SIN |
| Termoeléctrica | Despachable | Vapor convencional |
| Fuel Oil | Despachable | Plantas viejas, costo alto |
| Turbogás | Pico | Arranque rápido, costo alto |
| Combustión Interna | Pico | Emergencia, costo más alto |
""")

st.header("Limitaciones")
st.markdown("""
Este modelo es educativo y tiene simplificaciones importantes:

- No modela la red de transmisión (copperplate)
- No incluye unit commitment (arranque/paro de plantas)
- No modela rampas ni tiempos mínimos de operación
- No incluye reservas ni servicios conexos
- No replica contratos de largo plazo ni must-run
- Los costos marginales son aproximados
- Los perfiles VRE sintéticos son simplificados
- La demanda SWCAEZC es la programada en MDA, no la demanda real observada

Los resultados son indicativos para entender conceptos de despacho económico,
no para replicar las decisiones operativas reales de CENACE.
""")

st.header("Fuentes de datos")
st.markdown("""
- **Demanda:** CENACE, Servicio Web SWCAEZC (datos públicos)
- **Capacidades:** PRODESEN 2024-2038 (SENER) con ajustes propios
- **Costos:** Estimaciones basadas en literatura y reportes de CENACE
- **Perfiles VRE:** Renewables.ninja (opcional) o modelo sintético
- **Catálogo de zonas:** Catálogo de NodosP v2026-02-18 (CENACE)
""")
