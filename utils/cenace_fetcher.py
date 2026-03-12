"""
Demanda horaria real de CENACE via SW-CAEZC.
URL: https://ws01.cenace.gob.mx:8082/SWCAEZC/SIM/{sistema}/MDA/{zonas}/AAAA/MM/DD/AAAA/MM/DD/JSON
Restricciones: max 7 dias, max 10 zonas, verify=False (SSL).
Zonas: Catalogo NodosP v2026-02-18.
"""
import hashlib, time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import pandas as pd, numpy as np, requests, urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CENACE_URL = "https://ws01.cenace.gob.mx:8082/SWCAEZC/SIM/{sistema}/MDA/{zonas}/{y1}/{m1}/{d1}/{y2}/{m2}/{d2}/JSON"

ZONES_SIN = [
    "ACAPULCO","AGUASCALIENTES","APATZINGAN","CABORCA","CAMARGO",
    "CAMPECHE","CANCUN","CARMEN","CASAS-GRANDES","CELAYA",
    "CENTRO-ORIENTE","CENTRO-SUR","CHETUMAL","CHIHUAHUA","CHILPANCINGO",
    "CHONTALPA","CIENEGA","COATZACOALCOS","COLIMA","CORDOBA",
    "CUAUHTEMOC","CUAUTLA","CUERNAVACA","CULIACAN","DURANGO",
    "FRESNILLO","GUADALAJARA","GUASAVE","GUAYMAS","HERMOSILLO",
    "HUAJUAPAN","HUASTECA","HUATULCO","HUEJUTLA","IGUALA",
    "IRAPUATO","IXMIQUILPAN","IZUCAR","JIQUILPAN","JUAREZ",
    "LAGUNA","LAZARO-CARDENAS","LEON","LOS-ALTOS","LOS-MOCHIS",
    "LOS-RIOS","LOS-TUXTLAS","MANZANILLO","MATAMOROS","MATEHUALA",
    "MAZATLAN","MERIDA","MINAS","MONCLOVA","MONTEMORELOS",
    "MONTERREY","MORELIA","MORELOS","MOTUL-TIZIMIN","NAVOJOA",
    "NOGALES","NUEVO-LAREDO","OAXACA","OBREGON","ORIZABA",
    "PIEDRAS-NEGRAS","POZA-RICA","PUEBLA","QUERETARO","REYNOSA",
    "RIVIERA-MAYA","SABINAS","SALTILLO","SALVATIERRA","SAN-CRISTOBAL",
    "SAN-JUAN-DEL-RIO","SAN-LUIS-POTOSI","SAN-MARTIN","TAMPICO","TAPACHULA",
    "TECAMACHALCO","TEHUACAN","TEHUANTEPEC","TEPIC-VALLARTA","TEZIUTLAN",
    "TICUL","TLAXCALA","TUXTLA","URUAPAN","VDM-CENTRO",
    "VDM-NORTE","VDM-SUR","VERACRUZ","VICTORIA","VILLAHERMOSA",
    "XALAPA","ZACAPU","ZACATECAS","ZAMORA","ZAPOTLAN","ZIHUATANEJO",
]
ZONES_BCA = ["ENSENADA","MEXICALI","SANLUIS","TIJUANA"]
ZONES_BCS = ["CONSTITUCION","LA-PAZ","LOS-CABOS"]
SYSTEM_ZONES = {"SIN": ZONES_SIN, "BCA": ZONES_BCA, "BCS": ZONES_BCS}

CACHE_DIR = Path("data/cache_cenace")
MAX_BATCH_DAYS = 7
MAX_ZONES = 10
MAX_RETRIES = 3
RETRY_DELAY = 2

def _cache_path(sys, ds, de):
    h = hashlib.md5(f"{sys}_{ds}_{de}".encode()).hexdigest()[:10]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{sys}_{ds}_{de}_{h}.parquet"

def _save(df, p):
    try: df.to_parquet(p, index=False)
    except: pass

def _load(p):
    if p.exists():
        try: return pd.read_parquet(p)
        except: pass
    return None

def _fetch_zones(sistema, zonas, ds, de):
    d1, d2 = datetime.strptime(ds,"%Y-%m-%d"), datetime.strptime(de,"%Y-%m-%d")
    url = CENACE_URL.format(sistema=sistema, zonas=",".join(zonas),
        y1=d1.strftime("%Y"),m1=d1.strftime("%m"),d1=d1.strftime("%d"),
        y2=d2.strftime("%Y"),m2=d2.strftime("%m"),d2=d2.strftime("%d"))
    for att in range(MAX_RETRIES):
        try:
            r = requests.get(url, timeout=60, verify=False)
            if r.status_code == 200:
                data = r.json()
                res = data.get("Resultados", data.get("resultados",[]))
                if not res: return None
                rows = []
                for zd in res:
                    for v in zd.get("Valores", zd.get("valores",[])):
                        try:
                            ts = pd.to_datetime(f"{v['fecha']} {int(v['hora'])-1}:00:00")
                            rows.append({"timestamp":ts,"demand_mw":float(v.get("total_cargas",0))})
                        except: pass
                if not rows: return None
                df = pd.DataFrame(rows)
                agg = df.groupby("timestamp")["demand_mw"].sum().reset_index()
                agg["system"] = sistema
                return agg
            elif r.status_code == 204: return None
            else: time.sleep(RETRY_DELAY*(att+1))
        except requests.exceptions.RequestException:
            if att < MAX_RETRIES-1: time.sleep(RETRY_DELAY*(att+1))
    return None

def _fetch_system(sistema, ds, de):
    zones = SYSTEM_ZONES[sistema]
    groups = [zones[i:i+MAX_ZONES] for i in range(0,len(zones),MAX_ZONES)]
    dfs = []
    for gi,g in enumerate(groups):
        print(f"    Grupo {gi+1}/{len(groups)}: {g[0]}...{g[-1]}")
        df = _fetch_zones(sistema, g, ds, de)
        if df is not None and len(df)>0: dfs.append(df)
    if not dfs: return None
    c = pd.concat(dfs, ignore_index=True)
    return c.groupby(["timestamp","system"])["demand_mw"].sum().reset_index()

def fetch_demand(system, start_date, end_date, use_cache=True, progress_callback=None):
    if system not in SYSTEM_ZONES:
        raise ValueError(f"Sistema invalido: {system}")
    start = datetime.strptime(start_date,"%Y-%m-%d")
    end = datetime.strptime(end_date,"%Y-%m-%d")
    batches = []
    cur = start
    while cur <= end:
        be = min(cur+timedelta(days=MAX_BATCH_DAYS-1), end)
        batches.append((cur.strftime("%Y-%m-%d"), be.strftime("%Y-%m-%d")))
        cur = be + timedelta(days=1)
    dfs = []
    for i,(bs,be) in enumerate(batches):
        if progress_callback: progress_callback(int(i/len(batches)*100))
        cp = _cache_path(system,bs,be)
        if use_cache:
            c = _load(cp)
            if c is not None: dfs.append(c); continue
        print(f"  Descargando {system} {bs} -> {be}...")
        df = _fetch_system(system,bs,be)
        if df is not None and len(df)>0:
            if use_cache: _save(df,cp)
            dfs.append(df)
        else:
            c = _load(cp)
            if c is not None: dfs.append(c)
    if progress_callback: progress_callback(100)
    if not dfs: return pd.DataFrame(columns=["timestamp","demand_mw","system"])
    r = pd.concat(dfs, ignore_index=True)
    return r.sort_values("timestamp").drop_duplicates(subset=["timestamp"]).reset_index(drop=True)

def generate_synthetic_demand(system, start_date, end_date):
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date) + pd.Timedelta(hours=23)
    ts = pd.date_range(start, end, freq="h")
    base = {"SIN":33000,"BCA":2200,"BCS":550}.get(system,1000)
    np.random.seed(42)
    h = {0:.78,1:.73,2:.70,3:.68,4:.69,5:.73,6:.79,7:.87,8:.94,9:.98,10:1.01,11:1.03,12:1.02,13:1.03,14:1.05,15:1.06,16:1.04,17:1.01,18:1.0,19:1.05,20:1.1,21:1.08,22:1.0,23:.88}
    s = {1:.9,2:.88,3:.92,4:.96,5:1.05,6:1.12,7:1.15,8:1.13,9:1.08,10:1.0,11:.92,12:.89}
    d = [base*h[t.hour]*s[t.month]*(0.92 if t.dayofweek>=5 else 1)*(1+np.random.uniform(-.02,.02)) for t in ts]
    return pd.DataFrame({"timestamp":ts,"demand_mw":d,"system":system})

def validate_demand(df):
    r = {"total_rows":len(df),"nan_count":int(df["demand_mw"].isna().sum()),
         "negative_count":int((df["demand_mw"]<0).sum()),"zero_count":int((df["demand_mw"]==0).sum()),
         "duplicated_timestamps":int(df["timestamp"].duplicated().sum()),
         "min_demand":float(df["demand_mw"].min()) if len(df)>0 else None,
         "max_demand":float(df["demand_mw"].max()) if len(df)>0 else None,
         "mean_demand":float(df["demand_mw"].mean()) if len(df)>0 else None}
    if len(df)>1:
        diffs = df.sort_values("timestamp")["timestamp"].diff().dropna()
        r["temporal_gaps"] = len(diffs[diffs>pd.Timedelta(hours=1)])
    else: r["temporal_gaps"] = 0
    r["gap_details"] = []
    return r
