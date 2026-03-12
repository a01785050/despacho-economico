"""Escenarios predefinidos para comparación."""

SCENARIOS = {
    "Caso Base 2024": {
        "description": "Referencia con capacidades y costos actuales.",
        "lesson": "Línea base para comparar los demás escenarios.",
        "capacity_file": "data/capacity_2024_by_system.csv",
        "voll": 5000,
        "cost_overrides": None,
        "battery": None,
    },
    "Shock de Precios": {
        "description": "Gas natural +80%, diésel +80%, fuel oil +50%.",
        "lesson": "Muestra cómo un aumento en combustibles fósiles cambia el despacho y favorece renovables.",
        "capacity_file": "data/capacity_2024_by_system.csv",
        "voll": 5000,
        "cost_overrides": {"CCGT": 75, "Turbogas": 170, "Fuel_Oil": 128, "Combustion_Interna": 200},
        "battery": None,
    },
    "Boom Renovable 2026": {
        "description": "Capacidades proyectadas 2026 con más solar y eólica.",
        "lesson": "Más renovables reducen costos pero aumentan curtailment sin almacenamiento.",
        "capacity_file": "data/capacity_2026_case.csv",
        "voll": 5000,
        "cost_overrides": None,
        "battery": None,
    },
    "Falla Forzada CCGT": {
        "description": "Ciclo combinado pierde 40% de capacidad.",
        "lesson": "Demuestra vulnerabilidad ante indisponibilidad de la tecnología dominante.",
        "capacity_file": "data/capacity_2024_by_system.csv",
        "voll": 5000,
        "cost_overrides": None,
        "battery": None,
        "capacity_modifier": {"CCGT": 0.6},
    },
    "Almacenamiento": {
        "description": "Se agrega batería de 500 MW / 2000 MWh.",
        "lesson": "El almacenamiento permite arbitraje temporal y reduce picos de precio.",
        "capacity_file": "data/capacity_2024_by_system.csv",
        "voll": 5000,
        "cost_overrides": None,
        "battery": {"p_nom_mw": 500, "e_nom_mwh": 2000, "efficiency": 0.90},
    },
}
