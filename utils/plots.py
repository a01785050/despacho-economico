"""Visualizaciones Plotly para el simulador."""
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

TECH_COLORS = {
    "Nuclear": "#7B2D8E",
    "Geotermica": "#D4380D",
    "Hidroelectrica": "#1890FF",
    "Solar": "#FAAD14",
    "Eolica": "#52C41A",
    "Cogeneracion": "#722ED1",
    "CCGT": "#FA8C16",
    "Termoelectrica": "#8C8C8C",
    "Turbogas": "#CF1322",
    "Combustion_Interna": "#531DAB",
    "Fuel_Oil": "#434343",
    "Bateria_descarga": "#13C2C2",
    "Bateria_carga": "#B7EB8F",
    "Load_Shedding": "#FF4D4F",
}

LAYOUT = dict(
    font=dict(family="Georgia, serif", size=13),
    paper_bgcolor="#FAFAFA",
    plot_bgcolor="#FAFAFA",
    margin=dict(l=60, r=30, t=50, b=50),
)


def plot_dispatch_stack(dispatch_df, title="Despacho por tecnologia"):
    fig = go.Figure()
    for col in dispatch_df.columns:
        if dispatch_df[col].abs().sum() > 0.1:
            color = TECH_COLORS.get(col, "#888888")
            fig.add_trace(go.Scatter(
                x=dispatch_df.index, y=dispatch_df[col],
                mode="lines", stackgroup="pos" if dispatch_df[col].mean() >= 0 else "neg",
                name=col.replace("_", " "),
                line=dict(width=0.5, color=color),
                fillcolor=color,
            ))
    fig.update_layout(title=title, xaxis_title="Hora", yaxis_title="MW",
                      legend=dict(orientation="h", y=-0.2), **LAYOUT)
    return fig


def plot_marginal_price(price_series, title="Precio marginal del sistema"):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=price_series.index, y=price_series.values,
        mode="lines", name="Precio marginal",
        line=dict(color="#2D5F8A", width=2),
    ))
    fig.update_layout(title=title, xaxis_title="Hora",
                      yaxis_title="USD/MWh", **LAYOUT)
    return fig


def plot_merit_order(capacity_df, title="Curva de orden de merito"):
    """
    Curva de orden de merito: barras horizontales escalonadas.
    Eje X = capacidad acumulada (MW), Eje Y = costo marginal (USD/MWh).
    Cada barra tiene ancho = capacidad de esa tecnologia.
    """
    df = capacity_df.sort_values("marginal_cost_usd_mwh").reset_index(drop=True)

    fig = go.Figure()
    x_pos = 0  # posicion acumulada en el eje X

    for _, row in df.iterrows():
        tech = row["technology"]
        cap = row["p_nom_mw"]
        mc = row["marginal_cost_usd_mwh"]
        color = TECH_COLORS.get(tech, "#888888")

        # Cada tecnologia es un rectangulo: de x_pos a x_pos+cap, de 0 a mc
        fig.add_trace(go.Bar(
            x=[cap],
            y=[mc],
            name=tech.replace("_", " "),
            marker_color=color,
            marker_line=dict(width=1, color="white"),
            width=cap * 0.98,
            offset=x_pos - cap/2,  # no funciona bien, mejor usar shapes
            showlegend=True,
            hovertemplate=(
                f"<b>{tech.replace('_',' ')}</b><br>"
                f"Capacidad: {cap:,.0f} MW<br>"
                f"Costo marginal: {mc} USD/MWh<br>"
                "<extra></extra>"
            ),
        ))

        # Usar shapes para dibujar el rectangulo correctamente
        fig.add_shape(
            type="rect",
            x0=x_pos, x1=x_pos + cap,
            y0=0, y1=mc,
            fillcolor=color,
            opacity=0.85,
            line=dict(width=1, color="white"),
            layer="below",
        )

        # Etiqueta encima de cada barra
        fig.add_annotation(
            x=x_pos + cap / 2,
            y=mc,
            text=tech.replace("_", " "),
            showarrow=False,
            yshift=12,
            font=dict(size=9, color="#333"),
        )

        x_pos += cap

    # Limpiar las barras de go.Bar (solo usar shapes + legend)
    # Hacemos las barras invisibles pero mantenemos la leyenda
    for trace in fig.data:
        trace.marker.opacity = 0
        trace.width = 0

    fig.update_layout(
        title=title,
        xaxis_title="Capacidad acumulada (MW)",
        yaxis_title="Costo marginal (USD/MWh)",
        barmode="overlay",
        xaxis=dict(range=[0, x_pos * 1.02]),
        yaxis=dict(range=[0, df["marginal_cost_usd_mwh"].max() * 1.2]),
        showlegend=True,
        legend=dict(orientation="h", y=-0.15),
        **LAYOUT,
    )
    return fig


def plot_battery_soc(soc_series, title="Estado de carga de bateria"):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=soc_series.index, y=soc_series.values,
        mode="lines", fill="tozeroy",
        line=dict(color="#13C2C2", width=2),
        fillcolor="rgba(19,194,194,0.2)",
    ))
    fig.update_layout(title=title, xaxis_title="Hora",
                      yaxis_title="MWh", **LAYOUT)
    return fig


def plot_scenario_comparison(results_dict):
    data = []
    for name, r in results_dict.items():
        if r.get("status") == "ok":
            d = r["dispatch_by_tech"]
            total_gen = d.sum().sum()
            cost = r["total_cost"]
            shed = r["shedding"].sum() if "shedding" in r else 0
            data.append({
                "Escenario": name,
                "Costo total (MUSD)": round(cost / 1e6, 2),
                "Generacion total (GWh)": round(total_gen / 1e3, 1),
                "Shedding (MWh)": round(shed, 0),
            })
    df = pd.DataFrame(data)
    fig = px.bar(df, x="Escenario", y="Costo total (MUSD)",
                 title="Comparacion de escenarios", color="Escenario")
    fig.update_layout(**LAYOUT)
    return fig, df
