import os
import numpy as np, pandas as pd
from scipy.stats import chi2_contingency
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS = "#1F4E79", "#C0623F", "#8A8A8A"

def v_cramer(tabla):
    chi2, p, gl, _ = chi2_contingency(tabla)
    n = tabla.to_numpy().sum()
    v = np.sqrt(chi2 / (n * (min(tabla.shape) - 1)))
    return chi2, p, gl, v

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["valor"] = panel["v_ref"].where(panel["v_ref"] > 0)
loc = pd.read_csv(os.path.join(OUT, "manzana_localidad.csv"), dtype={"mancodigo": str, "loc_codigo": str})

val = panel.dropna(subset=["valor"])
obs = val.groupby("mancodigo")["ano"].agg(n_vig="nunique", primera="min", ultima="max")
obs["grupo"] = np.where(obs["n_vig"] == 15, "retenida", "descartada")
obs = obs.join(loc.set_index("mancodigo")[["localidad"]], how="left")

n_ret = int((obs.grupo == "retenida").sum()); n_desc = int((obs.grupo == "descartada").sum())
print(f"manzanas con valor valido: {len(obs):,}   retenidas: {n_ret:,}   descartadas: {n_desc:,}")

t = pd.crosstab(obs["localidad"], obs["grupo"])
t["total"] = t.sum(axis=1)
t["tasa_descarte_pct"] = 100 * t["descartada"] / t["total"]
t["pct_de_descartadas"] = 100 * t["descartada"] / n_desc
t["pct_de_retenidas"] = 100 * t["retenida"] / n_ret
t["diferencia_pp"] = t["pct_de_descartadas"] - t["pct_de_retenidas"]
t = t.sort_values("tasa_descarte_pct", ascending=False)
t.round(2).to_csv(os.path.join(OUT, "tabla_repr_localidad.csv"))
chi_l = v_cramer(t[["descartada", "retenida"]])

val = val.assign(pct_rank=val.groupby("ano")["valor"].rank(pct=True))
obs["posicion_valor"] = val.groupby("mancodigo")["pct_rank"].mean()
obs["quintil_valor"] = pd.qcut(obs["posicion_valor"], 5,
                               labels=["Q1 (más bajo)", "Q2", "Q3", "Q4", "Q5 (más alto)"])
q = pd.crosstab(obs["quintil_valor"], obs["grupo"])
q["total"] = q.sum(axis=1)
q["tasa_descarte_pct"] = 100 * q["descartada"] / q["total"]
q.round(2).to_csv(os.path.join(OUT, "tabla_repr_quintil.csv"))
chi_q = v_cramer(q[["descartada", "retenida"]])

con_cero = set(panel.loc[panel["v_ref"] == 0, "mancodigo"])
d = obs[obs.grupo == "descartada"].copy()
d["motivo"] = np.select(
    [d.index.isin(con_cero), d["ultima"] < 2026, d["primera"] > 2012],
    ["valor cero en algún año (suelo no edificado)",
     "sale de la malla antes de 2026",
     "entra a la malla después de 2012"],
    default="vacíos intermedios")
tip = d["motivo"].value_counts().rename_axis("motivo").reset_index(name="n_manzanas")
tip["pct"] = 100 * tip["n_manzanas"] / n_desc
tip.round(2).to_csv(os.path.join(OUT, "tabla_repr_tipologia.csv"), index=False)

ret = obs.index[obs.grupo == "retenida"]
med = pd.DataFrame({
    "mediana_todas": val.groupby("ano")["valor"].median(),
    "mediana_balanceado": val[val.mancodigo.isin(ret)].groupby("ano")["valor"].median(),
})
med["diferencia_pct"] = 100 * (med["mediana_balanceado"] / med["mediana_todas"] - 1)
med.round(2).to_csv(os.path.join(OUT, "tabla_repr_mediana.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
tl = t[t.total >= 50].sort_values("tasa_descarte_pct")
media = 100 * n_desc / len(obs)
a1.barh(tl.index.str.title(), tl["tasa_descarte_pct"],
        color=[TERR if x > media else AZUL for x in tl["tasa_descarte_pct"]])
a1.axvline(media, color=GRIS, ls="--", lw=1)
a1.text(media, len(tl) - .4, f" Bogotá {media:.1f} %".replace(".", ","), fontsize=7, color=GRIS, va="bottom")
a1.set_xlabel("% de manzanas descartadas"); a1.tick_params(axis="y", labelsize=7)
a1.grid(axis="y", visible=False)
a1.set_title(f"Por localidad (V de Cramér = {chi_l[3]:.2f})".replace(".", ","), fontsize=8.5)
a2.bar(range(5), q["tasa_descarte_pct"], color=AZUL)
a2.axhline(media, color=GRIS, ls="--", lw=1)
a2.set_xticks(range(5)); a2.set_xticklabels(["Q1\nbajo", "Q2", "Q3", "Q4", "Q5\nalto"], fontsize=7.5)
a2.set_ylabel("% descartadas"); a2.set_xlabel("Quintil de valor del suelo")
a2.set_title(f"Por nivel de valor (V = {chi_q[3]:.2f})".replace(".", ","), fontsize=8.5)
fig.subplots_adjust(wspace=.45)
fig.savefig(f"{FIG}/fig10_representatividad.pdf"); plt.close(fig)

print("\n=== POR LOCALIDAD ===")
print(t[["total", "descartada", "tasa_descarte_pct", "pct_de_descartadas", "pct_de_retenidas", "diferencia_pp"]]
      .round(2).to_string())
print(f"chi2 = {chi_l[0]:,.1f}  gl = {chi_l[2]}  p = {chi_l[1]:.2e}  V de Cramer = {chi_l[3]:.3f}")
print("\n=== POR QUINTIL DE VALOR ===")
print(q.round(2).to_string())
print(f"chi2 = {chi_q[0]:,.1f}  gl = {chi_q[2]}  p = {chi_q[1]:.2e}  V de Cramer = {chi_q[3]:.3f}")
print("\n=== MOTIVO DEL DESCARTE ===")
print(tip.round(2).to_string(index=False))
print("\n=== MEDIANA ANUAL: TODAS vs PANEL BALANCEADO ===")
print(med.round(1).to_string())
