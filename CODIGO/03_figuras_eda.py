import os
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
AZUL, TERR, GRIS = "#1F4E79", "#C0623F", "#8A8A8A"
mil = FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", "."))

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
panel["v_ref_val"] = panel["v_ref"].where(panel["v_ref"] > 0)

cob = panel.groupby("ano").agg(
    valor=("v_ref_val", "count"), predios=("n_predios", "count"), altura=("altura", "count")
).reset_index()
cob.to_csv(os.path.join(OUT, "tabla_cobertura.csv"), index=False)

fig, ax = plt.subplots(figsize=(6.6, 2.9))
w = .27
x = np.arange(len(cob))
ax.bar(x - w, cob["valor"],   w, label="Valor de referencia", color=AZUL)
ax.bar(x,     cob["predios"], w, label="Densidad predial",    color=TERR)
ax.bar(x + w, cob["altura"],  w, label="Altura (pisos)",      color=GRIS)
ax.set_xticks(x); ax.set_xticklabels(cob["ano"], rotation=45)
ax.set_ylabel("Manzanas con dato válido"); ax.yaxis.set_major_formatter(mil)
ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.42))
fig.savefig(f"{FIG}/fig1_cobertura.pdf"); plt.close(fig)

_obs = panel.dropna(subset=["v_ref_val"]).groupby("mancodigo")["ano"].nunique()
bal = (_obs.value_counts().sort_index()
            .rename_axis("n_vigencias_observadas").reset_index(name="n_manzanas"))
bal["pct"] = (100 * bal["n_manzanas"] / bal["n_manzanas"].sum()).round(2)
bal.to_csv(os.path.join(OUT, "balance_panel_depurado.csv"), index=False)
_n15 = int(bal.loc[bal.n_vigencias_observadas == 15, "n_manzanas"].iloc[0])
_pct = float(bal.loc[bal.n_vigencias_observadas == 15, "pct"].iloc[0])
fig, ax = plt.subplots(figsize=(6.6, 2.6))
col = [AZUL if n == 15 else GRIS for n in bal["n_vigencias_observadas"]]
ax.bar(bal["n_vigencias_observadas"], bal["n_manzanas"], color=col)
ax.set_xlabel("Número de vigencias en que se observa la manzana")
ax.set_ylabel("Manzanas"); ax.yaxis.set_major_formatter(mil)
ax.set_xticks(range(1, 16))
_et = f"{_n15:,} manzanas".replace(",", ".") + f"\n({_pct:.1f} %)".replace(".", ",")
ax.annotate(_et, xy=(15, _n15), xytext=(11.0, _n15*0.72),
            fontsize=8, color=AZUL, arrowprops=dict(arrowstyle="->", color=AZUL, lw=.8))
fig.savefig(f"{FIG}/fig2_balance.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.6, 2.9))
for ano, c, lab in [(2012, GRIS, "2012"), (2026, AZUL, "2026")]:
    v = panel.loc[panel.ano == ano, "v_ref_val"].dropna()
    ax.hist(np.log10(v), bins=70, alpha=.72, color=c, label=f"{lab} (n={len(v):,})".replace(",", "."))
ax.set_xlabel("log$_{10}$ del valor de referencia (COP corrientes por m² de terreno)")
ax.set_ylabel("Manzanas"); ax.yaxis.set_major_formatter(mil)
ax.legend(frameon=False, fontsize=8)
fig.savefig(f"{FIG}/fig3_distribucion.pdf"); plt.close(fig)

q = panel.groupby("ano")["v_ref_val"].quantile([.10, .50, .90]).unstack()
q.columns = ["p10", "p50", "p90"]
q["razon_p90_p10"] = (q.p90 / q.p10).round(2)
RED = {"p10": 0, "p50": 0, "p90": 0, "razon_p90_p10": 2}
q.round(RED).to_csv(os.path.join(OUT, "tabla_percentiles.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.9, 2.7))
a1.fill_between(q.index, q.p10, q.p90, color=AZUL, alpha=.16, label="p10–p90")
a1.plot(q.index, q.p50, color=AZUL, lw=1.8, marker="o", ms=3, label="Mediana")
a1.set_ylabel("COP corrientes por m²"); a1.yaxis.set_major_formatter(mil)
a1.legend(frameon=False, fontsize=8); a1.set_title("Valor nominal del suelo")
a2.plot(q.index, q.razon_p90_p10, color=TERR, lw=1.8, marker="s", ms=3)
a2.set_ylabel("p90 / p10"); a2.set_title("Brecha entre manzanas caras y baratas")
for a in (a1, a2):
    a.set_xlabel("Vigencia catastral")
    a.set_xticks(range(2012, 2027, 3))
    a.tick_params(axis="x", labelrotation=0, labelsize=8)
fig.subplots_adjust(wspace=.42)
fig.savefig(f"{FIG}/fig4_series.pdf"); plt.close(fig)

alt = panel.dropna(subset=["altura"]).groupby("ano")["altura"].agg(
    count="count", median="median", p99=lambda s: s.quantile(.99), max="max")
alt.to_csv(os.path.join(OUT, "tabla_altura.csv"))
fig, ax = plt.subplots(figsize=(6.6, 2.7))
ax.plot(alt.index, alt["max"],    color=TERR, lw=1.8, marker="o", ms=4, label="Altura máxima")
ax.plot(alt.index, alt["p99"],    color=GRIS, lw=1.8, marker="^", ms=4, label="Percentil 99")
ax.plot(alt.index, alt["median"], color=AZUL, lw=1.8, marker="s", ms=4, label="Altura mediana")
for x0 in (2015.5, 2022.5):
    ax.axvspan(x0, x0 + 1, color=GRIS, alpha=.18)
_t = alt.loc[2016:2022]
_d = f'{alt["count"].loc[2016] - alt["count"].loc[2015]:,}'.replace(",", ".")
ax.annotate(f"tramo 2016–2022:\nmáximo {_t['max'].min():.0f}–{_t['max'].max():.0f} pisos, "
            f"p99 {_t['p99'].min():.0f}–{_t['p99'].max():.0f}\n"
            f"(en 2016 entran {_d} manzanas)",
            xy=(2016.7, 36), fontsize=7.5, color=GRIS)
ax.set_xlabel("Vigencia catastral"); ax.set_ylabel("Pisos")
ax.legend(frameon=False, fontsize=8, loc="center right")
ax.set_xticks(range(alt.index.min(), alt.index.max() + 1, 2))
fig.savefig(f"{FIG}/fig5_quiebre_altura.pdf"); plt.close(fig)

ar = pd.read_csv(os.path.join(OUT, "areas_manzana.csv"), dtype={"mancodigo": str})
fig, ax = plt.subplots(figsize=(6.6, 2.6))
ax.hist(np.log10(ar.loc[ar.area_m2 > 0, "area_m2"]), bins=70, color=AZUL, alpha=.8)
ax.set_xlabel("log$_{10}$ del área de la manzana (m², EPSG:3116)")
ax.set_ylabel("Manzanas"); ax.yaxis.set_major_formatter(mil)
ax.axvline(np.log10(ar.area_m2.median()), color=TERR, lw=1.2, ls="--")
ax.annotate(f"mediana = {ar.area_m2.median():,.0f} m²".replace(",", "."),
            xy=(np.log10(ar.area_m2.median()), ax.get_ylim()[1]*.86),
            xytext=(5, 0), textcoords="offset points", fontsize=8, color=TERR)
fig.savefig(f"{FIG}/fig6_areas.pdf"); plt.close(fig)

print("=== TABLA COBERTURA ==="); print(cob.to_string(index=False))
print("\n=== PERCENTILES ==="); print(q.round(RED).to_string())
print("\n=== ALTURA ==="); print(alt.to_string())
print("\nfiguras:", sorted(os.listdir(FIG)))
