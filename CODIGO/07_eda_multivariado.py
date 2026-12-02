import os
from itertools import combinations
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS, VERDE = "#1F4E79", "#C0623F", "#8A8A8A", "#5B8C3A"
mil = FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", "."))

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["valor"] = panel["v_ref"].where(panel["v_ref"] > 0)
panel["altura"] = panel["altura"].where(panel["altura"] > 0)
ar = pd.read_csv(os.path.join(OUT, "areas_manzana.csv"), dtype={"mancodigo": str})
panel = panel.merge(ar[["mancodigo", "area_ha"]], on="mancodigo", how="left")
panel["dens_ha"] = panel["n_predios"] / panel["area_ha"].where(panel["area_ha"] > 0)

VARS = {"valor": "Valor del suelo (COP/m²)", "n_predios": "Predios",
        "altura": "Altura (pisos)", "dens_ha": "Densidad (predios/ha)"}
base = panel.dropna(subset=["valor"])

filas = []
for ano, g in base.groupby("ano"):
    for v in VARS:
        s = g[v].dropna()
        pos = s[s > 0]
        filas.append({
            "ano": ano, "variable": v, "n": len(s),
            "media": s.mean(), "mediana": s.median(),
            "p10": s.quantile(.10), "p90": s.quantile(.90),
            "cv": s.std() / s.mean() if s.mean() else np.nan,
            "asimetria": s.skew(),
            "asimetria_log": np.log10(pos).skew(),
        })
desc = pd.DataFrame(filas)
desc.round(3).to_csv(os.path.join(OUT, "tabla_descriptivos.csv"), index=False)

filas = []
for ano, g in base.groupby("ano"):
    for a, b in combinations(VARS, 2):
        d = g[[a, b]].dropna()
        if len(d) > 30:
            filas.append({"ano": ano, "var1": a, "var2": b, "n": len(d),
                          "rho": d[a].corr(d[b], method="spearman")})
sp = pd.DataFrame(filas)
sp.round(3).to_csv(os.path.join(OUT, "tabla_spearman.csv"), index=False)

ANOS = [(2012, GRIS), (2019, TERR), (2026, AZUL)]
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.4))
for ax, v in zip(axs, VARS):
    for ano, c in ANOS:
        s = base.loc[base.ano == ano, v].dropna()
        if v == "altura":
            cuenta = s.round().clip(upper=12).value_counts(normalize=True).sort_index()
            ax.plot(cuenta.index, 100 * cuenta.values, color=c, lw=1.4, marker="o", ms=2.5, label=str(ano))
            ax.set_xlabel("pisos (12 = 12 o más)")
            ax.set_xlim(.5, 12.5)
        else:
            x = np.log10(s[s > 0])
            ax.hist(x, bins=50, histtype="step", lw=1.3, color=c, density=True, label=str(ano))
            ax.set_xlabel("log$_{10}$")
    ax.set_title(VARS[v], fontsize=8.5)
    ax.tick_params(labelsize=7)
axs[0].set_ylabel("Densidad / %")
axs[0].legend(frameon=False, fontsize=7)
fig.subplots_adjust(wspace=.35)
fig.savefig(f"{FIG}/fig7_distribuciones.pdf"); plt.close(fig)

PARES = [("valor", "dens_ha", AZUL, "valor–densidad"),
         ("valor", "altura", TERR, "valor–altura"),
         ("valor", "n_predios", GRIS, "valor–predios"),
         ("altura", "dens_ha", VERDE, "altura–densidad")]
fig, ax = plt.subplots(figsize=(6.6, 2.7))
for a, b, c, lab in PARES:
    d = sp[(sp.var1 == a) & (sp.var2 == b)]
    ax.plot(d.ano, d.rho, color=c, lw=1.6, marker="o", ms=3, label=lab)
ax.axvspan(2015.5, 2022.5, color=GRIS, alpha=.12)
ax.text(2019, ax.get_ylim()[1], "tramo 2016–2022 de altura", ha="center", va="top", fontsize=7, color=GRIS)
ax.axhline(0, color="black", lw=.6)
ax.set_xlabel("Vigencia catastral"); ax.set_ylabel("ρ de Spearman")
ax.set_xticks(range(2012, 2027, 2))
ax.legend(frameon=False, fontsize=7.5, ncol=4, loc="lower center", bbox_to_anchor=(.5, -.42))
fig.savefig(f"{FIG}/fig8_correlaciones.pdf"); plt.close(fig)

g = base[base.ano == 2026]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.9, 2.8))
d = g[["valor", "dens_ha"]].dropna(); d = d[d.dens_ha > 0]
hb = a1.hexbin(np.log10(d.dens_ha), np.log10(d.valor), gridsize=45, bins="log", cmap="Blues", mincnt=1)
a1.set_xlabel("log$_{10}$ densidad (predios/ha)"); a1.set_ylabel("log$_{10}$ valor (COP/m²)")
r = sp[(sp.ano == 2026) & (sp.var1 == "valor") & (sp.var2 == "dens_ha")].rho.iloc[0]
a1.set_title(f"ρ = {r:.2f}".replace(".", ","), fontsize=9)
d = g[["valor", "altura"]].dropna()
a2.hexbin(d.altura.clip(upper=15), np.log10(d.valor), gridsize=(15, 45), bins="log", cmap="Blues", mincnt=1)
a2.set_xlabel("altura (pisos; 15 = 15 o más)")
r = sp[(sp.ano == 2026) & (sp.var1 == "valor") & (sp.var2 == "altura")].rho.iloc[0]
a2.set_title(f"ρ = {r:.2f}".replace(".", ","), fontsize=9)
for a in (a1, a2):
    a.grid(False)
fig.colorbar(hb, ax=[a1, a2], shrink=.85, label="manzanas (escala log)")
fig.savefig(f"{FIG}/fig9_dispersion.pdf"); plt.close(fig)

print("=== DESCRIPTIVOS (2012, 2019, 2026) ===")
cols = ["ano", "variable", "n", "mediana", "p10", "p90", "cv", "asimetria", "asimetria_log"]
print(desc[desc.ano.isin([2012, 2019, 2026])][cols].round(2).to_string(index=False))
print("\n=== SPEARMAN POR AÑO (filas: año) ===")
tab = sp.assign(par=sp.var1 + "–" + sp.var2).pivot(index="ano", columns="par", values="rho")
print(tab.round(2).to_string())
print("\nfiguras: fig7_distribuciones.pdf, fig8_correlaciones.pdf, fig9_dispersion.pdf")
