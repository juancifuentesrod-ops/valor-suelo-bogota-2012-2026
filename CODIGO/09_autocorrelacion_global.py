import os, warnings
import numpy as np, pandas as pd
import libpysal
from esda.moran import Moran
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
SEMILLA, PERM = 20261116, 999

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS = "#1F4E79", "#C0623F", "#8A8A8A"

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["valor"] = panel["v_ref"].where(panel["v_ref"] > 0)
ancho = panel.pivot(index="mancodigo", columns="ano", values="valor").dropna()
loc = pd.read_csv(os.path.join(OUT, "manzana_localidad.csv"), dtype={"mancodigo": str})
loc = loc.dropna(subset=["x", "y"]).set_index("mancodigo")
ancho = ancho.loc[ancho.index.intersection(loc.index)].sort_index()
xy = loc.loc[ancho.index, ["x", "y"]].to_numpy()
ANOS = list(ancho.columns)
print(f"manzanas del panel balanceado con coordenadas: {len(ancho):,}")

filas = []
for k in (4, 8, 12):
    w = libpysal.weights.KNN.from_array(xy, k=k)
    w.transform = "r"
    for ano in ANOS:
        y = np.log10(ancho[ano].to_numpy())
        np.random.seed(SEMILLA)
        m = Moran(y, w, permutations=PERM if k == 8 else 99)
        filas.append({"serie": "valor", "ano": ano, "k": k, "I": m.I, "E_I": m.EI,
                      "z_sim": m.z_sim, "p_sim": m.p_sim})
    y = np.log10(ancho[2026] / ancho[2012]).to_numpy()
    np.random.seed(SEMILLA)
    m = Moran(y, w, permutations=PERM if k == 8 else 99)
    filas.append({"serie": "valorizacion_2012_2026", "ano": None, "k": k, "I": m.I, "E_I": m.EI,
                  "z_sim": m.z_sim, "p_sim": m.p_sim})
    print(f"  k = {k:2d} listo")
mor = pd.DataFrame(filas)
mor["ano"] = mor["ano"].astype("Int64")
mor.round(4).to_csv(os.path.join(OUT, "tabla_moran.csv"), index=False)

rk = ancho.rank()
est = pd.DataFrame({
    "rho_vs_2012": [rk[2012].corr(rk[a]) for a in ANOS],
    "rho_vs_anterior": [np.nan] + [rk[ANOS[i - 1]].corr(rk[ANOS[i]]) for i in range(1, len(ANOS))],
}, index=pd.Index(ANOS, name="ano"))
est.round(4).to_csv(os.path.join(OUT, "tabla_estabilidad_rangos.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.8))
estilos = {4: (GRIS, ":"), 8: (AZUL, "-"), 12: (TERR, "--")}
for k, (c, ls) in estilos.items():
    d = mor[(mor.serie == "valor") & (mor.k == k)]
    a1.plot(d.ano, d.I, color=c, ls=ls, lw=1.6, marker="o" if k == 8 else None, ms=3, label=f"k = {k}")
a1.axvspan(2011.6, 2018.4, color=GRIS, alpha=.10)
a1.text(2015, a1.get_ylim()[0], "malla congelada", ha="center", va="bottom", fontsize=7, color=GRIS)
a1.set_title("I de Moran global, log10 del valor", fontsize=9)
a1.set_xlabel("Vigencia catastral"); a1.set_ylabel("I de Moran")
a1.set_xticks(range(2012, 2027, 3)); a1.legend(frameon=False, fontsize=7.5)
a2.plot(est.index, est.rho_vs_2012, color=AZUL, lw=1.6, marker="o", ms=3, label="frente a 2012")
a2.plot(est.index, est.rho_vs_anterior, color=TERR, lw=1.6, marker="s", ms=3, label="frente al año anterior")
a2.set_title("Estabilidad de la posición relativa", fontsize=9)
a2.set_xlabel("Vigencia catastral"); a2.set_ylabel("ρ de Spearman")
a2.set_xticks(range(2012, 2027, 3)); a2.legend(frameon=False, fontsize=7.5)
fig.subplots_adjust(wspace=.35)
fig.savefig(f"{FIG}/fig11_moran.pdf"); plt.close(fig)

print("\n=== I DE MORAN (log10 del valor, panel balanceado) ===")
tab = mor[mor.serie == "valor"].pivot(index="ano", columns="k", values="I")
tab.columns = [f"I_k{k}" for k in tab.columns]
p8 = mor[(mor.serie == "valor") & (mor.k == 8)].set_index("ano")[["z_sim", "p_sim"]]
print(tab.join(p8).round(3).to_string())
v = mor[mor.serie == "valorizacion_2012_2026"]
print("\n=== I DE MORAN DE LA VALORIZACION 2012-2026 ===")
print(v[["k", "I", "z_sim", "p_sim"]].round(3).to_string(index=False))
print("\n=== ESTABILIDAD DE RANGOS (Spearman) ===")
print(est.round(3).to_string())
