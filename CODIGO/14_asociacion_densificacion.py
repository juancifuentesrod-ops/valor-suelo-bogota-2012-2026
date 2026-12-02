import os, warnings
import numpy as np, pandas as pd
from scipy.stats import spearmanr, kruskal, rankdata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS, VERDE = "#1F4E79", "#C0623F", "#8A8A8A", "#5B8C3A"

def spearman_parcial(x, y, z):
    rx, ry, rz = rankdata(x), rankdata(y), rankdata(z)
    ex = rx - np.polyval(np.polyfit(rz, rx, 1), rz)
    ey = ry - np.polyval(np.polyfit(rz, ry, 1), rz)
    return np.corrcoef(ex, ey)[0, 1]

def umbral_bh(p, alfa=0.05):
    p = np.sort(np.asarray(p)); m = len(p)
    ok = p <= alfa * np.arange(1, m + 1) / m
    return p[ok].max() if ok.any() else 0.0

panel = pd.read_parquet(os.path.join(OUT, "panel_real.parquet"))
panel["altura"] = panel["altura"].where(panel["altura"] > 0)
vm = pd.read_csv(os.path.join(OUT, "valorizacion_manzana.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
pr = panel.pivot(index="mancodigo", columns="ano", values="n_predios")
al = panel.pivot(index="mancodigo", columns="ano", values="altura")

base = vm[["localidad", "tcac_real", "v_real_2012"]].copy()
base["log_v2012"] = np.log10(base["v_real_2012"])
p12, p26 = pr[2012].reindex(base.index), pr[2026].reindex(base.index)
base["predios_2012"], base["predios_2026"] = p12, p26
base["d_predios"] = np.log(p26.where(p26 > 0) / p12.where(p12 > 0))
base["altura_2012"], base["altura_2026"] = al[2012].reindex(base.index), al[2026].reindex(base.index)
base["d_altura"] = base["altura_2026"] - base["altura_2012"]
base.round(5).to_csv(os.path.join(OUT, "base_tipologias.csv"))
print(f"manzanas del panel balanceado: {len(base):,}   con d_predios: {base.d_predios.notna().sum():,}"
      f"   con d_altura: {base.d_altura.notna().sum():,}")

PARES = [("d_predios", "cambio en predios (log)"), ("d_altura", "cambio en altura (pisos)"),
         ("log_v2012", "valor real inicial (log)")]
filas = []
for v, lab in PARES:
    d = base[list(dict.fromkeys(["tcac_real", v, "log_v2012"]))].dropna()
    rho, p = spearmanr(d["tcac_real"], d[v])
    parcial = spearman_parcial(d[v], d["tcac_real"], d["log_v2012"]) if v != "log_v2012" else np.nan
    filas.append({"variable": v, "descripcion": lab, "n": len(d), "rho": rho, "p": p,
                  "rho_parcial_valor_inicial": parcial})
glob_ = pd.DataFrame(filas)
glob_.to_csv(os.path.join(OUT, "tabla_asociacion_global.csv"), index=False)

filas = []
for nom, g in base.groupby("localidad"):
    for v in ("d_predios", "d_altura"):
        d = g[["tcac_real", v]].dropna()
        if len(d) < 30 or d[v].nunique() < 3:
            continue
        rho, p = spearmanr(d["tcac_real"], d[v])
        filas.append({"localidad": nom, "variable": v, "n": len(d), "rho": rho, "p": p})
tl = pd.DataFrame(filas)
u = umbral_bh(tl["p"])
tl["significativa_fdr"] = tl["p"] <= u
tl.round(4).to_csv(os.path.join(OUT, "tabla_asociacion_localidad.csv"), index=False)

d = base.dropna(subset=["d_predios", "d_altura"]).copy()
mas_predios, mas_altura = d["d_predios"] > 0, d["d_altura"] > 0
d["grupo"] = np.select([mas_predios & mas_altura, mas_predios, mas_altura],
                       ["predios y altura", "solo predios", "solo altura"], default="sin densificación")
orden = ["sin densificación", "solo predios", "solo altura", "predios y altura"]
gv = d.groupby("grupo").agg(n=("tcac_real", "size"), tcac_mediana=("tcac_real", "median"),
                            tcac_p25=("tcac_real", lambda s: s.quantile(.25)),
                            tcac_p75=("tcac_real", lambda s: s.quantile(.75)),
                            valor_2012_mediano=("v_real_2012", "median")).reindex(orden)
gv["pct"] = 100 * gv["n"] / gv["n"].sum()
H, p_kw = kruskal(*[d.loc[d.grupo == g, "tcac_real"] for g in orden])
gv.round(2).to_csv(os.path.join(OUT, "tabla_densifica_vs_no.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw={"width_ratios": [1, 1.3]})
datos = [d.loc[d.grupo == g, "tcac_real"].clip(-5, 25) for g in orden]
bp = a1.boxplot(datos, showfliers=False, patch_artist=True, widths=.55)
for b, c in zip(bp["boxes"], [GRIS, AZUL, TERR, VERDE]):
    b.set_facecolor(c); b.set_alpha(.55)
for m in bp["medians"]:
    m.set_color("black")
a1.set_xticks(range(1, 5)); a1.set_xticklabels(["sin\ndensif.", "solo\npredios", "solo\naltura", "predios\ny altura"], fontsize=7.5)
a1.set_ylabel("TCAC real 2012–2026 (%)")
a1.set_title("Valorización según densificación", fontsize=9)
pv = tl.pivot(index="localidad", columns="variable", values="rho").sort_values("d_predios")
y = np.arange(len(pv))
a2.barh(y - .2, pv["d_predios"], .4, color=AZUL, label="cambio en predios")
a2.barh(y + .2, pv["d_altura"], .4, color=TERR, label="cambio en altura")
a2.axvline(0, color="black", lw=.6)
a2.set_yticks(y); a2.set_yticklabels(pv.index.str.title(), fontsize=6.8)
a2.set_xlabel("ρ de Spearman con la TCAC real"); a2.grid(axis="y", visible=False)
a2.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(.5, -.16))
a2.set_title("Asociación por localidad", fontsize=9)
fig.subplots_adjust(wspace=.55)
fig.savefig(f"{FIG}/fig18_asociacion.pdf"); plt.close(fig)

print("\n=== ASOCIACION GLOBAL CON LA TCAC REAL (Spearman) ===")
print(glob_.round(3).to_string(index=False))
print("\n=== VALORIZACION SEGUN DENSIFICACION ===")
print(gv.round(2).to_string())
print(f"Kruskal-Wallis: H = {H:,.1f}  p = {p_kw:.2e}")
print(f"\n=== POR LOCALIDAD (umbral FDR = {u:.4f}) ===")
print(tl.pivot(index="localidad", columns="variable", values="rho").round(2)
      .join(tl[tl.variable == "d_predios"].set_index("localidad")["significativa_fdr"].rename("sig_predios"))
      .join(tl[tl.variable == "d_altura"].set_index("localidad")["significativa_fdr"].rename("sig_altura"))
      .sort_values("d_predios").to_string())
