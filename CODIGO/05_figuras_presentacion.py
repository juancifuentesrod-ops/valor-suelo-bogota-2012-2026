import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")

NAVY, VERDE, GRIS, GRISC = "#0C2340", "#91DC00", "#3C3939", "#C7C7D0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 15,
    "text.color": GRIS, "axes.labelcolor": GRIS,
    "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.edgecolor": GRISC,
    "axes.grid": True, "grid.color": GRISC,
    "grid.alpha": .7, "grid.linewidth": .8,
    "figure.dpi": 150,
    "savefig.transparent": True,
})
mil = FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", "."))

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["v"] = panel["v_ref"].where(panel["v_ref"] > 0)

cob = panel.groupby("ano").agg(valor=("v", "count"),
                               predios=("n_predios", "count"),
                               altura=("altura", "count")).reset_index()
fig, ax = plt.subplots(figsize=(10.5, 4.6))
fig.subplots_adjust(left=.085, right=.985, top=.88, bottom=.22)
ax.set_axisbelow(True); ax.xaxis.grid(False)
x, w = np.arange(len(cob)), .27
ax.bar(x - w, cob["valor"],   w, label="Valor de referencia", color=NAVY)
ax.bar(x,     cob["predios"], w, label="Densidad predial",    color=VERDE)
ax.bar(x + w, cob["altura"],  w, label="Altura (pisos)",      color=GRISC)
ax.set_xticks(x); ax.set_xticklabels(cob["ano"], rotation=45, fontsize=13)
ax.set_ylabel("Manzanas con dato válido", fontsize=14)
ax.yaxis.set_major_formatter(mil)
ax.legend(frameon=False, fontsize=13, ncol=3, loc="lower center",
          bbox_to_anchor=(.5, 1.0))
fig.savefig(f"{FIG}/pres_cobertura.png", bbox_inches=None); plt.close(fig)

obs = panel.dropna(subset=["v"]).groupby("mancodigo")["ano"].nunique()
bal = obs.value_counts().sort_index()
n15 = int(bal.loc[15]); pct = 100 * n15 / obs.size
fig, ax = plt.subplots(figsize=(10.5, 4.6))
fig.subplots_adjust(left=.085, right=.985, top=.88, bottom=.22)
ax.set_axisbelow(True); ax.xaxis.grid(False)
ax.bar(bal.index, bal.values, color=[NAVY if n == 15 else GRISC for n in bal.index])
ax.set_xlabel("Vigencias en que se observa la manzana", fontsize=14)
ax.set_ylabel("Manzanas", fontsize=14)
ax.set_xticks(range(1, 16)); ax.yaxis.set_major_formatter(mil)
ax.annotate(f"{n15:,}".replace(",", ".") + f"\n{pct:.1f} %".replace(".", ","),
            xy=(15, n15), xytext=(10.6, n15 * .62), fontsize=15, color=NAVY,
            weight="bold", ha="center",
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.6))
fig.savefig(f"{FIG}/pres_balance.png", bbox_inches=None); plt.close(fig)

print("listo:", [f for f in sorted(os.listdir(FIG)) if f.startswith("pres_")])
