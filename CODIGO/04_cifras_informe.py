import os, json
import numpy as np, pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["v_ref_val"] = panel["v_ref"].where(panel["v_ref"] > 0)

c = {}
c["panel_filas"] = len(panel)
c["panel_manzanas"] = panel["mancodigo"].nunique()
c["panel_vigencias"] = panel["ano"].nunique()

obs = panel.dropna(subset=["v_ref_val"]).groupby("mancodigo")["ano"].nunique()
c["manzanas_con_valor"] = obs.size
c["manzanas_15_vigencias"] = int((obs == 15).sum())
c["pct_balanceado"] = round(100 * (obs == 15).sum() / obs.size, 1)
c["manzanas_descartadas_balance"] = int(obs.size - (obs == 15).sum())

z = panel.assign(cero=panel["v_ref"] == 0).groupby("ano")["cero"].sum()
c["ceros_2012"] = int(z.loc[2012]); c["ceros_2019"] = int(z.loc[2019])
c["ceros_2021"] = int(z.loc[2021]); c["ceros_2025"] = int(z.loc[2025])
c["ceros_total"] = int(z.sum())
c["pct_ceros_total"] = round(100 * z.sum() / len(panel), 2)

c["mediana_2012_con_ceros"] = float(panel.loc[panel.ano == 2012, "v_ref"].median())
c["mediana_2012_sin_ceros"] = float(panel.loc[panel.ano == 2012, "v_ref_val"].median())

med = panel.groupby("ano")["v_ref_val"].median()
c["mediana_2012"] = float(med.loc[2012]); c["mediana_2026"] = float(med.loc[2026])
c["factor_nominal"] = round(med.loc[2026] / med.loc[2012], 2)
c["var_nominal_acum_pct"] = round(100 * (med.loc[2026] / med.loc[2012] - 1), 1)
c["tcac_nominal_pct"] = round(100 * ((med.loc[2026] / med.loc[2012]) ** (1 / 14) - 1), 2)

q = panel.groupby("ano")["v_ref_val"].quantile([.10, .90]).unstack()
c["p90_p10_2012"] = round(q.loc[2012, .90] / q.loc[2012, .10], 2)
c["p90_p10_2026"] = round(q.loc[2026, .90] / q.loc[2026, .10], 2)

alt = panel.dropna(subset=["altura"]).groupby("ano")["altura"].agg(["count", "max", "median"])
c["altura_n_2015"] = int(alt.loc[2015, "count"]); c["altura_n_2016"] = int(alt.loc[2016, "count"])
c["altura_nuevas_2016"] = int(alt.loc[2016, "count"] - alt.loc[2015, "count"])
c["altura_max_2015"] = float(alt.loc[2015, "max"]); c["altura_max_2016"] = float(alt.loc[2016, "max"])
c["altura_vigencias_disponibles"] = int(alt.shape[0])
c["altura_celdas_faltantes"] = int(panel["altura"].isna().sum())

ar = pd.read_csv(os.path.join(OUT, "areas_manzana.csv"), dtype={"mancodigo": str})
c["area_n"] = len(ar)
c["area_mediana_m2"] = round(float(ar.area_m2.median()))
c["area_p1_m2"] = round(float(ar.area_m2.quantile(.01)))
c["area_p99_m2"] = round(float(ar.area_m2.quantile(.99)))

cov = pd.read_csv(os.path.join(OUT, "cobertura_vigencias.csv"))
cv = cov[cov.capa == "valor_ref"]
c["dup_max_valor_ref"] = int(cv.n_duplicados.max())
c["dup_ano_max"] = int(cv.loc[cv.n_duplicados.idxmax(), "ano_archivo"])
c["dup_total_valor_ref"] = int(cv.n_duplicados.sum())
estable = cv[(cv.ano_archivo >= 2012) & (cv.ano_archivo <= 2018)]["n_manzanas_unicas"]
c["malla_congelada_n"] = int(estable.iloc[0])
c["malla_congelada_vigencias"] = int(len(estable))
c["manzanas_min_vigencia"] = int(cov.n_manzanas_unicas.min())
c["manzanas_max_vigencia"] = int(cov.n_manzanas_unicas.max())
c["n_archivos_procesados"] = int(len(cov))

df = pd.DataFrame(sorted(c.items()), columns=["indicador", "valor"])
df.to_csv(os.path.join(OUT, "cifras_informe.csv"), index=False)
print(df.to_string(index=False))
