import os, warnings
import numpy as np, pandas as pd
import geopandas as gpd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
SEMILLA = 20261116
K_ELEGIDO = 5
VARS = ["tcac_real", "d_predios", "d_altura"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS = "#1F4E79", "#C0623F", "#8A8A8A"

base = pd.read_csv(os.path.join(OUT, "base_tipologias.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
d = base.dropna(subset=VARS).copy()
print(f"manzanas con las tres variables: {len(d):,} de {len(base):,}")
X = d[VARS].copy()
lims = X.quantile([.01, .99])
X = X.clip(lims.loc[.01], lims.loc[.99], axis=1)
Z = StandardScaler().fit_transform(X)

rng = np.random.RandomState(SEMILLA)
muestra = rng.choice(len(Z), size=min(10_000, len(Z)), replace=False)
filas = []
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=10, random_state=SEMILLA).fit(Z)
    sil = silhouette_score(Z[muestra], km.labels_[muestra])
    filas.append({"k": k, "inercia": km.inertia_, "silueta": sil})
    print(f"  k = {k}: inercia = {km.inertia_:,.0f}   silueta = {sil:.3f}")
sel = pd.DataFrame(filas)
sel.round(4).to_csv(os.path.join(OUT, "tabla_kmeans_seleccion.csv"), index=False)
k = K_ELEGIDO or int(sel.loc[sel.k >= 3].sort_values("silueta", ascending=False).k.iloc[0])
print(f"k elegido: {k}")

km = KMeans(n_clusters=k, n_init=30, random_state=SEMILLA).fit(Z)
d["grupo"] = km.labels_

med_ciudad = d["tcac_real"].median()
med_v12 = d["v_real_2012"].median()
perfil = d.groupby("grupo").agg(
    n=("tcac_real", "size"),
    tcac_mediana=("tcac_real", "median"),
    d_predios_mediana=("d_predios", "median"), d_predios_media=("d_predios", "mean"),
    pct_aumenta_predios=("d_predios", lambda s: 100 * (s > 0).mean()),
    d_altura_media=("d_altura", "mean"),
    pct_aumenta_altura=("d_altura", lambda s: 100 * (s > 0).mean()),
    valor_2012_mediano=("v_real_2012", "median"),
)
perfil["pct"] = 100 * perfil["n"] / perfil["n"].sum()

def nombrar(r):
    if r.tcac_mediana >= med_ciudad + 1.5:
        v = "valorización alta"
    elif r.tcac_mediana <= med_ciudad - 1.5:
        v = "valorización baja"
    else:
        v = "valorización media"
    if r.pct_aumenta_altura >= 50:
        dn = "densificación en altura"
    elif r.pct_aumenta_predios >= 50 and r.d_predios_media > 0.2:
        dn = "densificación predial"
    elif r.d_predios_media < -0.2:
        dn = "pérdida de predios"
    else:
        dn = "sin densificación"
    if r.valor_2012_mediano >= 1.5 * med_v12:
        dn += ", suelo de valor alto"
    elif r.valor_2012_mediano <= 0.5 * med_v12:
        dn += ", suelo de valor bajo"
    return f"{v} – {dn}"

perfil["nombre"] = perfil.apply(nombrar, axis=1)
dup = perfil["nombre"].duplicated(keep=False)
perfil.loc[dup, "nombre"] = perfil.loc[dup, "nombre"] + " (" + perfil.index[dup].astype(str) + ")"
perfil = perfil.sort_values("tcac_mediana", ascending=False)
perfil.round(3).to_csv(os.path.join(OUT, "tabla_tipologias_perfil.csv"))
d["tipologia"] = d["grupo"].map(perfil["nombre"])
d[["localidad", "grupo", "tipologia"] + VARS].to_csv(os.path.join(OUT, "tipologia_manzana.csv"))

tloc = pd.crosstab(d["localidad"], d["tipologia"], normalize="index") * 100
tloc.round(1).to_csv(os.path.join(OUT, "tabla_tipologias_localidad.csv"))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 2.5))
a1.plot(sel.k, sel.inercia, color=AZUL, marker="o", ms=4); a1.set_title("Método del codo", fontsize=9)
a1.set_xlabel("k"); a1.set_ylabel("Inercia")
a2.plot(sel.k, sel.silueta, color=TERR, marker="s", ms=4); a2.set_title("Coeficiente de silueta", fontsize=9)
a2.set_xlabel("k"); a2.set_ylabel("Silueta")
for a in (a1, a2):
    a.axvline(k, color=GRIS, ls="--", lw=1)
fig.subplots_adjust(wspace=.4)
fig.savefig(f"{FIG}/fig19_seleccion_k.pdf"); plt.close(fig)

geo = gpd.read_file(os.path.join(OUT, "manzanas_geom.gpkg"))
geo = geo.merge(d[["tipologia"]], left_on="mancodigo", right_index=True, how="inner")
mayor = perfil["n"].idxmax()
otros = iter(["#1F4E79", "#C0623F", "#E3A72F", "#7B4F9D", "#5B8C3A", "#3A9AB2", "#A23B5D"])
colores = {r.nombre: ("#D9D9D9" if g == mayor else next(otros)) for g, r in perfil.iterrows()}
fig, ax = plt.subplots(figsize=(5.4, 7.2))
geo.plot(color=geo["tipologia"].map(colores), ax=ax, linewidth=0)
ax.set_axis_off()
for n, c in colores.items():
    pct = perfil.loc[perfil.nombre == n, "pct"].iloc[0]
    ax.scatter([], [], color=c, marker="s", s=40, label=f"{n} ({pct:.0f} %)".replace(".", ","))
ax.legend(frameon=False, fontsize=6.8, loc="upper left", bbox_to_anchor=(-.05, .02), ncol=1)
fig.savefig(f"{FIG}/fig20_mapa_tipologias.png", dpi=250); plt.close(fig)

print("\n=== PERFIL DE LAS TIPOLOGIAS ===")
cols = ["nombre", "n", "pct", "tcac_mediana", "pct_aumenta_predios", "d_predios_media",
        "pct_aumenta_altura", "d_altura_media", "valor_2012_mediano"]
print(perfil[cols].round(2).to_string())
print("\n=== TIPOLOGIA PREDOMINANTE POR LOCALIDAD (%) ===")
print(tloc.round(1).to_string())
