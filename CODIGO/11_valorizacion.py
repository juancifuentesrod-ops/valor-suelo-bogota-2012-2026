import os
import numpy as np, pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import BoundaryNorm, ListedColormap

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
mil = FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", "."))

panel = pd.read_parquet(os.path.join(OUT, "panel_real.parquet"))
loc = pd.read_csv(os.path.join(OUT, "manzana_localidad.csv"), dtype={"mancodigo": str, "loc_codigo": str})
n_vig = panel.dropna(subset=["v_real"]).groupby("mancodigo")["ano"].nunique()
bal = n_vig.index[n_vig == 15]
pb = panel[panel.mancodigo.isin(bal)].merge(loc[["mancodigo", "localidad"]], on="mancodigo", how="left")
print(f"panel balanceado: {len(bal):,} manzanas")

ancho = pb.pivot(index="mancodigo", columns="ano", values="v_real")
nom = pb.pivot(index="mancodigo", columns="ano", values="v_ref_val")
vm = pd.DataFrame({
    "v_real_2012": ancho[2012], "v_real_2026": ancho[2026],
    "var_real_pct": 100 * (ancho[2026] / ancho[2012] - 1),
    "tcac_real": 100 * ((ancho[2026] / ancho[2012]) ** (1 / 14) - 1),
    "tcac_nominal": 100 * ((nom[2026] / nom[2012]) ** (1 / 14) - 1),
    "ano_pico_real": ancho.idxmax(axis=1),
    "caida_desde_pico_pct": 100 * (ancho[2026] / ancho.max(axis=1) - 1),
}).join(loc.set_index("mancodigo")[["localidad"]])
vm.round(3).to_csv(os.path.join(OUT, "valorizacion_manzana.csv"))

serie = pb.groupby("ano").agg(mediana_nominal=("v_ref_val", "median"), mediana_real=("v_real", "median"))
serie_loc = pb.groupby(["localidad", "ano"])["v_real"].median().unstack("localidad")
pd.concat([serie, serie_loc.add_prefix("real_")], axis=1).round(0).to_csv(
    os.path.join(OUT, "tabla_serie_real.csv"))

g = vm.groupby("localidad")
tl = pd.DataFrame({
    "n_manzanas": g.size(),
    "mediana_real_2012": g["v_real_2012"].median(),
    "mediana_real_2026": g["v_real_2026"].median(),
    "tcac_real_mediana": g["tcac_real"].median(),
    "tcac_real_p25": g["tcac_real"].quantile(.25),
    "tcac_real_p75": g["tcac_real"].quantile(.75),
    "pct_manzanas_perdieron": g["var_real_pct"].apply(lambda s: 100 * (s < 0).mean()),
})
tl["var_real_de_la_mediana_pct"] = 100 * (tl.mediana_real_2026 / tl.mediana_real_2012 - 1)
tl = tl.sort_values("tcac_real_mediana", ascending=False)
tl.insert(0, "ranking", range(1, len(tl) + 1))
tl.round(2).to_csv(os.path.join(OUT, "tabla_valorizacion_localidad.csv"))

fig, ax = plt.subplots(figsize=(6.6, 2.8))
ax.plot(serie.index, serie.mediana_nominal, color=GRIS, lw=1.6, marker="o", ms=3, label="Nominal (pesos corrientes)")
ax.plot(serie.index, serie.mediana_real, color=AZUL, lw=1.8, marker="s", ms=3, label="Real (pesos de dic-2025)")
pico = serie.mediana_real.idxmax()
ax.annotate(f"máximo real {pico}", xy=(pico, serie.mediana_real.max()),
            xytext=(pico - 4.5, serie.mediana_real.max() * 1.04), fontsize=7.5, color=AZUL,
            arrowprops=dict(arrowstyle="->", color=AZUL, lw=.8))
ax.axvspan(2020.6, 2022.4, color=GRIS, alpha=.12)
ax.text(2021.5, ax.get_ylim()[0], "2022 = 2021\n(nominal)", ha="center", va="bottom", fontsize=6.5, color=GRIS)
ax.set_ylabel("Mediana COP por m²"); ax.yaxis.set_major_formatter(mil)
ax.set_xlabel("Vigencia catastral"); ax.set_xticks(range(2012, 2027, 2))
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.savefig(f"{FIG}/fig12_serie_real.pdf"); plt.close(fig)

t = tl.sort_values("tcac_real_mediana")
ciudad = vm["tcac_real"].median()
fig, ax = plt.subplots(figsize=(6.6, 3.9))
y = np.arange(len(t))
ax.hlines(y, t.tcac_real_p25, t.tcac_real_p75, color=GRIS, lw=2.2, alpha=.6, label="rango intercuartílico")
ax.scatter(t.tcac_real_mediana, y, color=AZUL, s=22, zorder=3, label="mediana")
ax.axvline(ciudad, color=TERR, ls="--", lw=1)
ax.text(ciudad, len(t) - .3, f" Bogotá {ciudad:.1f} %".replace(".", ","), color=TERR, fontsize=7.5, va="bottom")
ax.set_yticks(y); ax.set_yticklabels(t.index.str.title(), fontsize=7.5)
ax.set_xlabel("Tasa de crecimiento anual compuesta real 2012–2026 (%)")
ax.grid(axis="y", visible=False); ax.legend(frameon=False, fontsize=7.5, loc="lower right")
fig.savefig(f"{FIG}/fig13_valorizacion_localidad.pdf"); plt.close(fig)

geo = gpd.read_file(os.path.join(OUT, "manzanas_geom.gpkg"))
geo = geo.merge(vm[["tcac_real"]], left_on="mancodigo", right_index=True, how="inner")
cortes = [-np.inf, 0, 4, 6, 8, 10, 12, np.inf]
etiq = ["< 0", "0–4", "4–6", "6–8", "8–10", "10–12", "> 12"]
cmap = ListedColormap(["#B2182B", "#F4A582", "#FDDBC7", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"])
norm = BoundaryNorm([-50, 0, 4, 6, 8, 10, 12, 50], cmap.N)
fig, ax = plt.subplots(figsize=(5.2, 7.0))
geo.plot(column="tcac_real", cmap=cmap, norm=norm, ax=ax, linewidth=0)
ax.set_axis_off()
for c, e in zip(cmap.colors, etiq):
    ax.scatter([], [], color=c, marker="s", s=40, label=e)
ax.legend(title="TCAC real (%)", frameon=False, fontsize=7.5, title_fontsize=8, loc="lower right")
fig.savefig(f"{FIG}/fig14_mapa_valorizacion.png", dpi=300); plt.close(fig)

print("\n=== SERIE DE LA CIUDAD (panel balanceado, miles de pesos) ===")
print((serie / 1000).round(0).to_string())
s = serie.mediana_real
print(f"\nvalorizacion real de la mediana 2012-2026: {100*(s[2026]/s[2012]-1):.1f} %  "
      f"(TCAC {100*((s[2026]/s[2012])**(1/14)-1):.2f} %)")
print(f"mediana de la TCAC real por manzana: {ciudad:.2f} %   "
      f"manzanas con perdida real 2012-2026: {100*(vm.var_real_pct < 0).mean():.1f} %")
print(f"pico real de la serie: {pico};  caida de la mediana desde el pico: {100*(s[2026]/s.max()-1):.1f} %")
print("\n=== VALORIZACION REAL POR LOCALIDAD ===")
cols = ["ranking", "n_manzanas", "mediana_real_2012", "mediana_real_2026", "tcac_real_mediana",
        "tcac_real_p25", "tcac_real_p75", "pct_manzanas_perdieron"]
print(tl[cols].round(1).to_string())
