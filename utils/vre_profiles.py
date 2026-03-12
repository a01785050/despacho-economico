"""
Perfiles VRE (Solar/Eolica).
Fuente primaria: Renewables.ninja API (https://www.renewables.ninja/)
Fallback: perfil sintetico basado en fisica solar/eolica.

Para usar Renewables.ninja se necesita un API token gratuito.
Registrarse en: https://www.renewables.ninja/register
"""
import numpy as np
import pandas as pd
import requests

# Coordenadas por sistema (punto representativo)
COORDS = {
    "SIN": {"lat": 19.43, "lon": -99.13},   # CDMX
    "BCA": {"lat": 32.62, "lon": -115.45},   # Mexicali
    "BCS": {"lat": 24.14, "lon": -110.31},   # La Paz
}

NINJA_SOLAR_URL = "https://www.renewables.ninja/api/data/pv"
NINJA_WIND_URL = "https://www.renewables.ninja/api/data/wind"


def fetch_ninja_solar(timestamps, system="SIN", token=None):
    """Descarga perfil solar de Renewables.ninja."""
    if token is None:
        return None
    coords = COORDS.get(system, COORDS["SIN"])
    params = {
        "lat": coords["lat"], "lon": coords["lon"],
        "date_from": timestamps.min().strftime("%Y-%m-%d"),
        "date_to": timestamps.max().strftime("%Y-%m-%d"),
        "dataset": "merra2",
        "capacity": 1.0, "system_loss": 0.1,
        "tracking": 0, "tilt": 20, "azim": 180,
        "format": "json",
    }
    headers = {"Authorization": f"Token {token}"}
    try:
        r = requests.get(NINJA_SOLAR_URL, params=params, headers=headers, timeout=30)
        if r.status_code == 200:
            data = r.json()
            df = pd.DataFrame(data["data"]).T
            df.index = pd.to_datetime(df.index)
            profile = df.iloc[:, 0].reindex(timestamps).fillna(0).values
            return np.clip(profile, 0, 1)
    except Exception as e:
        print(f"  Renewables.ninja solar error: {e}")
    return None


def fetch_ninja_wind(timestamps, system="SIN", token=None):
    """Descarga perfil eolico de Renewables.ninja."""
    if token is None:
        return None
    coords = COORDS.get(system, COORDS["SIN"])
    params = {
        "lat": coords["lat"], "lon": coords["lon"],
        "date_from": timestamps.min().strftime("%Y-%m-%d"),
        "date_to": timestamps.max().strftime("%Y-%m-%d"),
        "dataset": "merra2",
        "capacity": 1.0, "height": 80,
        "turbine": "Vestas V80 2000",
        "format": "json",
    }
    headers = {"Authorization": f"Token {token}"}
    try:
        r = requests.get(NINJA_WIND_URL, params=params, headers=headers, timeout=30)
        if r.status_code == 200:
            data = r.json()
            df = pd.DataFrame(data["data"]).T
            df.index = pd.to_datetime(df.index)
            profile = df.iloc[:, 0].reindex(timestamps).fillna(0).values
            return np.clip(profile, 0, 1)
    except Exception as e:
        print(f"  Renewables.ninja wind error: {e}")
    return None


def generate_solar_profile(timestamps, system="SIN"):
    """Perfil solar sintetico basado en posicion solar simplificada."""
    coords = COORDS.get(system, COORDS["SIN"])
    lat_rad = np.radians(coords["lat"])
    profile = []
    for ts in timestamps:
        doy = ts.dayofyear
        hour = ts.hour + ts.minute / 60.0
        decl = 23.45 * np.sin(np.radians(360 / 365 * (doy - 81)))
        decl_rad = np.radians(decl)
        ha = (hour - 12) * 15
        ha_rad = np.radians(ha)
        sin_alt = (np.sin(lat_rad) * np.sin(decl_rad) +
                   np.cos(lat_rad) * np.cos(decl_rad) * np.cos(ha_rad))
        alt = max(0, sin_alt)
        cf = alt * 0.85  # peak ~0.85
        profile.append(cf)
    return np.array(profile)


def generate_wind_profile(timestamps, system="SIN"):
    """Perfil eolico sintetico con patron diurno y ruido."""
    np.random.seed(hash(system) % 2**31)
    n = len(timestamps)
    base = 0.30
    diurnal = 0.08 * np.sin(2 * np.pi * np.arange(n) / 24 + np.pi)
    noise = 0.12 * np.random.randn(n)
    slow = 0.10 * np.sin(2 * np.pi * np.arange(n) / (24 * 7))
    profile = base + diurnal + noise + slow
    return np.clip(profile, 0.02, 0.85)


def get_vre_profiles(timestamps, system="SIN", ninja_token=None):
    """
    Obtiene perfiles VRE. Intenta Renewables.ninja primero, fallback a sintetico.
    Retorna dict con 'solar' y 'wind' como arrays.
    """
    solar = None
    wind = None
    source_solar = "sintetico"
    source_wind = "sintetico"

    if ninja_token:
        solar = fetch_ninja_solar(timestamps, system, ninja_token)
        if solar is not None:
            source_solar = "renewables.ninja"
        wind = fetch_ninja_wind(timestamps, system, ninja_token)
        if wind is not None:
            source_wind = "renewables.ninja"

    if solar is None:
        solar = generate_solar_profile(timestamps, system)
    if wind is None:
        wind = generate_wind_profile(timestamps, system)

    return {
        "solar": solar,
        "wind": wind,
        "source_solar": source_solar,
        "source_wind": source_wind,
    }
