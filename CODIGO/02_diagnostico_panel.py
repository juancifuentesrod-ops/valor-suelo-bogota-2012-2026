import os, glob
import numpy as np
import pandas as pd
import geopandas as gpd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "DATOS_FUENTE")
OUT  = os.path.join(RAIZ, "PANEL")

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))

obs = panel.dropna(subset=["v_ref"]).groupby("mancodigo")["ano"].nunique()
bal = obs.value_counts().sort_index().rename_axis("n_vigencias_observadas").reset_index(name="n_manzanas")
bal["pct"] = (100 * bal["n_manzanas"] / bal["n_manzanas"].sum()).round(2)
bal.to_csv(os.path.join(OUT, "balance_panel.csv"), index=False)

n_bal = int((obs == 15).sum())
print("=== BALANCE DEL PANEL (valor de referencia) ===")
print(bal.to_string(index=False))
print(f"\nmanzanas con las 15 vigencias: {n_bal:,} de {obs.size:,} ({100*n_bal/obs.size:.1f} %)")

filas = []
for ano, g in panel.groupby("ano"):
    v = g["v_ref"].dropna()
    filas.append({
        "ano": ano,
        "n_manzanas": len(g),
        "v_ref_nulos": int(g["v_ref"].isna().sum()),
        "v_ref_ceros": int((v == 0).sum()),
        "v_ref_negativos": int((v < 0).sum()),
        "v_ref_p1": round(v.quantile(.01), 0) if len(v) else np.nan,
        "v_ref_mediana": round(v.median(), 0) if len(v) else np.nan,
        "v_ref_p99": round(v.quantile(.99), 0) if len(v) else np.nan,
        "v_ref_max": round(v.max(), 0) if len(v) else np.nan,
        "n_predios_nulos": int(g["n_predios"].isna().sum()),
        "n_predios_ceros": int((g["n_predios"].dropna() == 0).sum()),
        "altura_nulos": int(g["altura"].isna().sum()),
        "altura_max": g["altura"].max(),
    })
anom = pd.DataFrame(filas)
anom.to_csv(os.path.join(OUT, "anomalias.csv"), index=False)
print("\n=== ANOMALIAS POR VIGENCIA ===")
print(anom.to_string(index=False))

gp = glob.glob(os.path.join(BASE, "Mediana del valor comercial por metro cuadrado de terreno por manzana – Valor de referencia", "*2026*.gpkg"))[0]
g26 = gpd.read_file(gp, columns=["MANCODIGO"])
print(f"\ngeometrias 2026 leidas: {len(g26):,}  crs origen: {g26.crs}")
g26 = g26.to_crs(3116)
g26["area_m2"] = g26.geometry.area
ar = (g26.rename(columns={"MANCODIGO": "mancodigo"})
         .groupby("mancodigo", as_index=False)["area_m2"].sum())
ar["mancodigo"] = ar["mancodigo"].astype(str).str.strip()
ar["area_ha"] = ar["area_m2"] / 10_000
ar.to_csv(os.path.join(OUT, "areas_manzana.csv"), index=False)
print(f"areas calculadas: {len(ar):,}  mediana={ar['area_m2'].median():,.0f} m2  "
      f"p1={ar['area_m2'].quantile(.01):,.0f}  p99={ar['area_m2'].quantile(.99):,.0f}")
