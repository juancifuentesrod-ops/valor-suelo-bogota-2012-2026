import os, warnings
import numpy as np, pandas as pd
import geopandas as gpd
import libpysal
from esda.moran import Moran_Local
from esda import fdr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
SEMILLA, PERM, K, ALFA = 20261116, 999, 8, 0.05

TIPOS = {1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"}
COLORES = {"Alto-Alto": "#B2182B", "Bajo-Bajo": "#2166AC", "Alto-Bajo": "#F4A582",
           "Bajo-Alto": "#92C5DE", "No significativo": "#E6E6E6"}

vm = pd.read_csv(os.path.join(OUT, "valorizacion_manzana.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
loc = pd.read_csv(os.path.join(OUT, "manzana_localidad.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
vm = vm.sort_index()
xy = loc.loc[vm.index, ["x", "y"]].to_numpy()
w = libpysal.weights.KNN.from_array(xy, k=K)
w.transform = "r"

VARIABLES = {
    "valor_2012": np.log10(vm["v_real_2012"]),
    "valor_2026": np.log10(vm["v_real_2026"]),
    "valorizacion": np.log10(vm["v_real_2026"] / vm["v_real_2012"]),
}

res = pd.DataFrame(index=vm.index)
resumen = []
for nombre, y in VARIABLES.items():
    m = Moran_Local(y.to_numpy(), w, permutations=PERM, seed=SEMILLA)
    umbral_fdr = fdr(m.p_sim, ALFA)
    tipo = pd.Series(m.q, index=vm.index).map(TIPOS)
    res[f"Ii_{nombre}"] = m.Is
    res[f"p_{nombre}"] = m.p_sim
    res[f"cl_{nombre}"] = tipo.where(m.p_sim < ALFA, "No significativo")
    res[f"cl_fdr_{nombre}"] = tipo.where(m.p_sim <= umbral_fdr, "No significativo")
    for criterio, col in (("p<0,05", f"cl_{nombre}"), ("FDR", f"cl_fdr_{nombre}")):
        c = res[col].value_counts()
        for t in COLORES:
            resumen.append({"variable": nombre, "criterio": criterio, "tipo": t,
                            "n": int(c.get(t, 0)), "pct": 100 * c.get(t, 0) / len(res)})
    print(f"  {nombre:13s} listo  (umbral FDR = {umbral_fdr:.4f})")

res = res.join(loc[["localidad"]])
res.round(5).to_csv(os.path.join(OUT, "lisa_manzana.csv"))
resumen = pd.DataFrame(resumen)
resumen.round(2).to_csv(os.path.join(OUT, "tabla_lisa_resumen.csv"), index=False)

partes = []
for nombre in VARIABLES:
    t = pd.crosstab(res["localidad"], res[f"cl_{nombre}"], normalize="index") * 100
    t.columns = [f"{nombre}: {c}" for c in t.columns]
    partes.append(t)
tloc = pd.concat(partes, axis=1).fillna(0)
tloc.round(1).to_csv(os.path.join(OUT, "tabla_lisa_localidad.csv"))

tr = pd.crosstab(res["cl_valor_2012"], res["cl_valor_2026"], margins=True, margins_name="Total")
tr.to_csv(os.path.join(OUT, "tabla_lisa_transicion.csv"))

geo = gpd.read_file(os.path.join(OUT, "manzanas_geom.gpkg"))
geo = geo.merge(res[[f"cl_{n}" for n in VARIABLES]], left_on="mancodigo", right_index=True, how="inner")
titulos = {"valor_2012": "Valor real 2012", "valor_2026": "Valor real 2026",
           "valorizacion": "Valorización 2012–2026"}
fig, axs = plt.subplots(1, 3, figsize=(7.4, 4.4))
for ax, nombre in zip(axs, VARIABLES):
    geo.plot(color=geo[f"cl_{nombre}"].map(COLORES), ax=ax, linewidth=0)
    ax.set_title(titulos[nombre], fontsize=9); ax.set_axis_off()
for t, c in COLORES.items():
    axs[2].scatter([], [], color=c, marker="s", s=35, label=t)
fig.legend(*axs[2].get_legend_handles_labels(), loc="lower center", ncol=5, frameon=False,
           fontsize=7.5, bbox_to_anchor=(.5, .08))
fig.subplots_adjust(wspace=.02)
fig.savefig(f"{FIG}/fig17_lisa.png", dpi=250); plt.close(fig)

print("\n=== MANZANAS POR TIPO DE CONGLOMERADO (%) ===")
print(resumen.pivot_table(index=["variable", "criterio"], columns="tipo", values="pct")
      [list(COLORES)].round(1).to_string())
print("\n=== TRANSICION 2012 -> 2026 (p < 0,05) ===")
print(tr.to_string())
cols = [c for c in tloc.columns if c.startswith("valorizacion: Alto-Alto") or c.startswith("valorizacion: Bajo-Bajo")]
print("\n=== VALORIZACION: % DE MANZANAS EN CONGLOMERADOS POR LOCALIDAD ===")
print(tloc[cols].sort_values(cols[0], ascending=False).round(1).to_string())
