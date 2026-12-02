import os, glob
import numpy as np, pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "DATOS_FUENTE")
OUT  = os.path.join(RAIZ, "PANEL")

MES_REF   = "Diciembre"
DESFASE   = 1
VIG_BASE  = 2026

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

f = glob.glob(os.path.join(BASE, "IPC DANE", "*Indices*.xlsx"))[0]
crudo = pd.read_excel(f, header=None)
fila_mes = crudo.index[crudo[0].astype(str).str.strip() == "Mes"][0]
anos = crudo.loc[fila_mes, 1:].tolist()
tabla = crudo.loc[fila_mes + 1: fila_mes + 12, :].copy()
tabla.columns = ["mes"] + [int(a) for a in anos]
tabla["mes"] = tabla["mes"].astype(str).str.strip()
assert tabla["mes"].tolist() == MESES, "la estructura del archivo del IPC cambio"
ipc = tabla.melt(id_vars="mes", var_name="ano", value_name="ipc").dropna()
ipc["ipc"] = ipc["ipc"].astype(float)
ipc = ipc.set_index(["ano", "mes"])["ipc"]
print(f"IPC leido: {ipc.index.get_level_values(0).min()}-{ipc.index.get_level_values(0).max()}, "
      f"{len(ipc)} meses")

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
vigencias = sorted(panel["ano"].unique())
ipc_base = ipc.loc[(VIG_BASE - DESFASE, MES_REF)]
ipc_base_ene = ipc.loc[(VIG_BASE, "Enero")]
fac = pd.DataFrame({"vigencia": vigencias})
fac["ipc_ref"] = [ipc.loc[(t - DESFASE, MES_REF)] for t in vigencias]
fac["factor"] = ipc_base / fac["ipc_ref"]
fac["ipc_enero_t"] = [ipc.loc[(t, "Enero")] for t in vigencias]
fac["factor_ene"] = ipc_base_ene / fac["ipc_enero_t"]
fac["inflacion_acum_pct"] = 100 * (fac["factor"] - 1)
fac.round(4).to_csv(os.path.join(OUT, "ipc_factores.csv"), index=False)

panel["v_ref_val"] = panel["v_ref"].where(panel["v_ref"] > 0)
panel = panel.merge(fac[["vigencia", "factor", "factor_ene"]], left_on="ano",
                    right_on="vigencia", how="left").drop(columns="vigencia")
panel["v_real"] = panel["v_ref_val"] * panel["factor"]
panel["v_real_ene"] = panel["v_ref_val"] * panel["factor_ene"]
panel = panel.drop(columns=["factor", "factor_ene"])
panel.to_parquet(os.path.join(OUT, "panel_real.parquet"), index=False)

med = panel.groupby("ano")[["v_ref_val", "v_real", "v_real_ene"]].median()
def tcac(s):
    return 100 * ((s.loc[2026] / s.loc[2012]) ** (1 / 14) - 1)
print(f"\nbase: pesos de {MES_REF.lower()} {VIG_BASE - DESFASE} (vigencia {VIG_BASE}); "
      f"IPC base = {ipc_base:.2f}")
print("\n=== FACTORES DE DEFLACTACION ===")
print(fac[["vigencia", "ipc_ref", "factor", "factor_ene"]].round(3).to_string(index=False))
print("\n=== MEDIANA DEL VALOR (todas las manzanas con valor valido) ===")
print((med / 1000).round(0).rename(columns={"v_ref_val": "nominal_miles", "v_real": "real_miles",
                                            "v_real_ene": "real_ene_miles"}).to_string())
for col, lab in [("v_ref_val", "nominal"), ("v_real", "real (dic t-1)"), ("v_real_ene", "real (ene t)")]:
    s = med[col]
    print(f"{lab:16s}: factor {s.loc[2026]/s.loc[2012]:.2f}   variacion {100*(s.loc[2026]/s.loc[2012]-1):6.1f} %"
          f"   TCAC {tcac(s):.2f} %")
