import os
import numpy as np, pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib import colormaps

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

def gini(x):
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum())) - (n + 1) / n

def theil(x):
    m = x.mean()
    return np.mean((x / m) * np.log(x / m))

def theil_descomp(x, grupos):
    df = pd.DataFrame({"x": x, "g": grupos})
    mu, total = df.x.mean(), df.x.sum()
    entre = dentro = 0.0
    for _, d in df.groupby("g"):
        s = d.x.sum() / total
        entre += s * np.log(d.x.mean() / mu)
        dentro += s * theil(d.x.to_numpy())
    return entre, dentro

panel = pd.read_parquet(os.path.join(OUT, "panel_real.parquet"))
loc = pd.read_csv(os.path.join(OUT, "manzana_localidad.csv"), dtype={"mancodigo": str})
n_vig = panel.dropna(subset=["v_real"]).groupby("mancodigo")["ano"].nunique()
pb = panel[panel.mancodigo.isin(n_vig.index[n_vig == 15])]
pb = pb.merge(loc[["mancodigo", "localidad"]], on="mancodigo", how="left")

filas = []
for ano, d in pb.groupby("ano"):
    x = d["v_real"].to_numpy()
    q = np.quantile(x, [.10, .25, .75, .90])
    T = theil(x)
    entre, dentro = theil_descomp(x, d["localidad"].to_numpy())
    filas.append({"ano": ano, "n": len(x), "gini": gini(x),
                  "p90_p10": q[3] / q[0], "p75_p25": q[2] / q[1],
                  "cv": x.std() / x.mean(), "theil": T,
                  "theil_entre": entre, "theil_dentro": dentro,
                  "pct_entre_localidades": 100 * entre / T})
des = pd.DataFrame(filas).set_index("ano")
assert np.allclose(des.theil, des.theil_entre + des.theil_dentro)
des.round(4).to_csv(os.path.join(OUT, "tabla_desigualdad.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.8))
a1.plot(des.index, des.gini, color=AZUL, lw=1.8, marker="o", ms=3, label="Gini")
a1.set_ylabel("Gini", color=AZUL)
a1b = a1.twinx()
a1b.plot(des.index, des.p90_p10, color=TERR, lw=1.6, marker="s", ms=3, label="p90/p10")
a1b.set_ylabel("p90 / p10", color=TERR); a1b.grid(False); a1b.spines["right"].set_visible(True)
a1.set_title("Desigualdad del valor entre manzanas", fontsize=9)
a2.stackplot(des.index, des.theil_entre, des.theil_dentro, colors=[AZUL, "#9DB4CC"],
             labels=["entre localidades", "dentro de localidades"])
a2.set_title("Theil: descomposición por localidad", fontsize=9); a2.set_ylabel("Índice de Theil")
a2.legend(frameon=False, fontsize=7.5, loc="upper right")
for a in (a1, a2):
    a.set_xticks(range(2012, 2027, 3)); a.set_xlabel("Vigencia catastral")
fig.subplots_adjust(wspace=.55)
fig.savefig(f"{FIG}/fig15_desigualdad.pdf"); plt.close(fig)

geo = gpd.read_file(os.path.join(OUT, "manzanas_geom.gpkg"))
ancho = pb.pivot(index="mancodigo", columns="ano", values="v_real")[[2012, 2026]]
geo = geo.merge(ancho, left_on="mancodigo", right_index=True, how="inner")
cortes = np.quantile(np.r_[ancho[2012], ancho[2026]], [0, .2, .4, .6, .8, 1])
cortes[0], cortes[-1] = cortes[0] * .99, cortes[-1] * 1.01
cmap = colormaps["YlGnBu"].resampled(5)
norm = BoundaryNorm(cortes, cmap.N)
fig, axs = plt.subplots(1, 2, figsize=(7.0, 5.2))
for ax, ano in zip(axs, (2012, 2026)):
    geo.plot(column=ano, cmap=cmap, norm=norm, ax=ax, linewidth=0)
    ax.set_title(str(ano)); ax.set_axis_off()
etq = [f"{cortes[i]/1e6:.1f}–{cortes[i+1]/1e6:.1f}".replace(".", ",") for i in range(5)]
for i, e in enumerate(etq):
    axs[1].scatter([], [], color=cmap(i), marker="s", s=40, label=e)
axs[1].legend(title="Millones COP/m²\n(pesos dic-2025)", frameon=False, fontsize=7,
              title_fontsize=7.5, loc="lower right")
fig.savefig(f"{FIG}/fig16_mapas_valor.png", dpi=250); plt.close(fig)

print("=== DESIGUALDAD DEL VALOR REAL (panel balanceado) ===")
print(des[["gini", "p90_p10", "p75_p25", "cv", "theil", "pct_entre_localidades"]].round(3).to_string())
a, b = des.loc[2012], des.loc[2026]
print(f"\nGini: {a.gini:.3f} -> {b.gini:.3f}   p90/p10: {a.p90_p10:.2f} -> {b.p90_p10:.2f}   "
      f"% de Theil entre localidades: {a.pct_entre_localidades:.1f} -> {b.pct_entre_localidades:.1f}")
print("cortes de los mapas (millones):", np.round(cortes / 1e6, 2))
