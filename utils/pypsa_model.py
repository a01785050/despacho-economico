"""
Motor de optimizacion de despacho economico usando PyPSA.
Soporta 11 tecnologias + bateria + load shedding.
Modelo simplificado y robusto (sin infactibilidades).
"""
import pypsa
import pandas as pd
import numpy as np
from utils.vre_profiles import get_vre_profiles

VRE_TECHS = {"Solar", "Eolica"}

# Factor de planta maximo para baseload (no se usa p_min_pu para evitar infactibilidad)
BASELOAD_MAX_PU = {
    "Nuclear": 0.90,
    "Geotermica": 0.85,
}

# Hidro: factor de planta max (limitado por agua disponible)
HYDRO_MAX_PU = 0.35


def build_network(system, demand_df, capacity_df, voll=5000,
                  battery_params=None, cost_overrides=None,
                  ninja_token=None):
    """Construye red PyPSA para un sistema."""
    n = pypsa.Network()
    snapshots = pd.DatetimeIndex(demand_df["timestamp"].values)
    n.set_snapshots(snapshots)
    n.snapshot_weightings.loc[:, "objective"] = 1.0

    n.add("Bus", f"{system}_bus")

    # Carga
    n.add("Load", f"{system}_load",
          bus=f"{system}_bus",
          p_set=demand_df["demand_mw"].values)

    # Perfiles VRE
    vre = get_vre_profiles(snapshots, system, ninja_token)

    for _, row in capacity_df.iterrows():
        tech = row["technology"]
        p_nom = float(row["p_nom_mw"])
        mc = float(row["marginal_cost_usd_mwh"])

        if cost_overrides and tech in cost_overrides:
            mc = float(cost_overrides[tech])

        name = f"{system}_{tech}"

        if tech in VRE_TECHS:
            profile_key = "solar" if tech == "Solar" else "wind"
            profile = vre[profile_key]
            n.add("Generator", name,
                  bus=f"{system}_bus", carrier=tech,
                  p_nom=p_nom, marginal_cost=mc,
                  p_max_pu=profile)

        elif tech in BASELOAD_MAX_PU:
            # Baseload: costo bajo, opera hasta su factor de planta
            # NO usamos p_min_pu para evitar infactibilidad
            n.add("Generator", name,
                  bus=f"{system}_bus", carrier=tech,
                  p_nom=p_nom, marginal_cost=mc,
                  p_max_pu=BASELOAD_MAX_PU[tech])

        elif tech == "Hidroelectrica":
            # Hidro: despachable pero limitada por factor de planta
            n.add("Generator", name,
                  bus=f"{system}_bus", carrier=tech,
                  p_nom=p_nom, marginal_cost=mc,
                  p_max_pu=HYDRO_MAX_PU)

        elif tech == "Cogeneracion":
            # Cogeneracion: opera flexible (no forzar must-run)
            n.add("Generator", name,
                  bus=f"{system}_bus", carrier=tech,
                  p_nom=p_nom, marginal_cost=mc)

        else:
            # Termicas convencionales: despachables libremente
            n.add("Generator", name,
                  bus=f"{system}_bus", carrier=tech,
                  p_nom=p_nom, marginal_cost=mc)

    # Load shedding
    n.add("Generator", f"{system}_shedding",
          bus=f"{system}_bus", carrier="Load_Shedding",
          p_nom=1e6, marginal_cost=voll)

    # Bateria
    if battery_params:
        p = float(battery_params.get("p_nom_mw", 500))
        e = float(battery_params.get("e_nom_mwh", 2000))
        eff = float(battery_params.get("efficiency", 0.9))
        n.add("StorageUnit", f"{system}_battery",
              bus=f"{system}_bus", carrier="Bateria",
              p_nom=p, max_hours=e / max(p, 1),
              efficiency_store=eff ** 0.5,
              efficiency_dispatch=eff ** 0.5,
              cyclic_state_of_charge=True)

    return n


def solve_network(n):
    """Resuelve el despacho."""
    try:
        status = n.optimize(solver_name="highs",
                           solver_options={"output_flag": False})
        # PyPSA retorna tupla (condition, termination_condition)
        if isinstance(status, tuple):
            ok = str(status[0]).lower() in ("ok", "optimal")
        elif isinstance(status, str):
            ok = status.lower() in ("ok", "optimal")
        else:
            ok = True
        return {"status": "ok" if ok else "infeasible", "network": n}
    except Exception as e:
        return {"status": "error", "message": str(e), "network": n}


def extract_results(n, system):
    """Extrae resultados del despacho."""
    gen = n.generators_t.p
    sys_cols = [c for c in gen.columns if c.startswith(f"{system}_")]

    dispatch = pd.DataFrame(index=gen.index)
    for col in sys_cols:
        tech = col.replace(f"{system}_", "")
        if tech != "shedding":
            dispatch[tech] = gen[col]

    shed_col = f"{system}_shedding"
    shedding = gen[shed_col] if shed_col in gen.columns else pd.Series(0, index=gen.index)

    # Storage
    battery_soc = None
    su = n.storage_units_t
    if f"{system}_battery" in n.storage_units.index:
        if "state_of_charge" in dir(su) and f"{system}_battery" in su.state_of_charge.columns:
            battery_soc = su.state_of_charge[f"{system}_battery"]
        if hasattr(su, "p_dispatch") and f"{system}_battery" in su.p_dispatch.columns:
            dispatch["Bateria_descarga"] = su.p_dispatch[f"{system}_battery"]
        if hasattr(su, "p_store") and f"{system}_battery" in su.p_store.columns:
            dispatch["Bateria_carga"] = -su.p_store[f"{system}_battery"]

    # Precio marginal: usar el de PyPSA si existe, sino calcular desde despacho
    bus_name = f"{system}_bus"
    marginal_price = None
    try:
        mp = n.buses_t.marginal_price[bus_name]
        # Verificar que no sea plano (todos iguales)
        if mp.std() > 0.01:
            marginal_price = mp
    except (KeyError, AttributeError):
        pass

    if marginal_price is None:
        # Calcular precio marginal como el costo de la tecnologia mas cara
        # que esta generando en cada hora (> 1% de su capacidad)
        gen_costs = {}
        for col in sys_cols:
            tech = col.replace(f"{system}_", "")
            if tech != "shedding" and col in n.generators.index:
                gen_costs[col] = float(n.generators.loc[col, "marginal_cost"])
        
        mp_values = []
        for t in gen.index:
            max_cost = 0
            for col, cost in gen_costs.items():
                if col in gen.columns and gen.loc[t, col] > 1.0:
                    max_cost = max(max_cost, cost)
            mp_values.append(max_cost)
        marginal_price = pd.Series(mp_values, index=gen.index)

    total_cost = float(n.objective) if hasattr(n, "objective") else 0.0

    return {
        "dispatch_by_tech": dispatch,
        "generation": gen[sys_cols],
        "shedding": shedding,
        "marginal_price": marginal_price,
        "total_cost": total_cost,
        "battery_soc": battery_soc,
    }


def run_dispatch(system, demand_df, capacity_df, voll=5000,
                 battery_params=None, cost_overrides=None,
                 ninja_token=None):
    """Pipeline completo."""
    try:
        n = build_network(system, demand_df, capacity_df, voll,
                          battery_params, cost_overrides, ninja_token)
        result = solve_network(n)
        if result["status"] != "ok":
            return result
        extracted = extract_results(n, system)
        extracted["status"] = "ok"
        return extracted
    except Exception as e:
        return {"status": "error", "message": str(e)}
