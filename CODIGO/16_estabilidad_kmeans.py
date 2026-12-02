import os, warnings
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import adjusted_rand_score
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
SEMILLA = 20261116
K = 5
VARS = ["tcac_real", "d_predios", "d_altura"]
N_REP = 30

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5,
    "figure.dpi": 150, "savefig.bbox": "tight",
})
AZUL, TERR, GRIS = "#1F4E79", "#C0623F", "#8A8A8A"

base = pd.read_csv(os.path.join(OUT, "base_tipologias.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
d = base.dropna(subset=VARS).copy()
X = d[VARS].copy()
lims = X.quantile([.01, .99])
X = X.clip(lims.loc[.01], lims.loc[.99], axis=1)
Z = StandardScaler().fit_transform(X)
n = len(Z)

ref = KMeans(n_clusters=K, n_init=30, random_state=SEMILLA).fit(Z)
lab_ref = ref.labels_
tip = pd.read_csv(os.path.join(OUT, "tipologia_manzana.csv"), dtype={"mancodigo": str}).set_index("mancodigo")
ari_control = adjusted_rand_score(tip.loc[d.index, "grupo"], lab_ref)
print(f"manzanas: {n:,}   control frente a la rutina 15: ARI = {ari_control:.4f}")
perfil_ref = pd.read_csv(os.path.join(OUT, "tabla_tipologias_perfil.csv")).set_index("grupo")
nombres = perfil_ref["nombre"]


def perfil(labels):
    g = d.assign(g=labels).groupby("g")
    return pd.DataFrame({
        "pct": 100 * g.size() / n,
        "tcac_mediana": g["tcac_real"].median(),
        "pct_aumenta_altura": g["d_altura"].apply(lambda s: 100 * (s > 0).mean()),
        "pct_aumenta_predios": g["d_predios"].apply(lambda s: 100 * (s > 0).mean()),
        "valor_2012_mediano": g["v_real_2012"].median(),
    })


def emparejar(centros):
    fila, col = linear_sum_assignment(cdist(centros, ref.cluster_centers_))
    return dict(zip(fila, col))


rng = np.random.RandomState(SEMILLA)
filas, perfiles = [], []
ESCENARIOS = ["semillas", "sub50", "sub20", "init1"]
for escenario in ESCENARIOS:
    for r in range(N_REP):
        semilla = int(rng.randint(0, 2**31 - 1))
        if escenario in ("semillas", "init1"):
            km = KMeans(n_clusters=K, n_init=10 if escenario == "semillas" else 1,
                        random_state=semilla).fit(Z)
            frac = 1.0
        else:
            frac = .5 if escenario == "sub50" else .2
            idx = np.random.RandomState(semilla).choice(n, size=int(frac * n), replace=False)
            km = KMeans(n_clusters=K, n_init=10, random_state=semilla).fit(Z[idx])
        lab = km.predict(Z)
        inercia = ((Z - km.cluster_centers_[lab]) ** 2).sum()
        mapa = emparejar(km.cluster_centers_)
        lab_m = np.vectorize(mapa.get)(lab)
        filas.append({"escenario": escenario, "rep": r, "semilla": semilla, "fraccion": frac,
                      "ari": adjusted_rand_score(lab_ref, lab),
                      "pct_igual": 100 * (lab_m == lab_ref).mean(),
                      "inercia_rel": inercia / ref.inertia_ - 1})
        p = perfil(lab_m).assign(escenario=escenario, rep=r)
        perfiles.append(p.rename_axis("grupo").reset_index())

rep = pd.DataFrame(filas)
rep.round(5).to_csv(os.path.join(OUT, "estabilidad_repeticiones.csv"), index=False)

etiquetas = {"semillas": "30 semillas (n_init = 10)", "sub50": "30 submuestras del 50 %",
             "sub20": "30 submuestras del 20 %",
             "init1": "Diagnóstico: 30 semillas con una sola inicialización"}
res = rep.groupby("escenario", sort=False).agg(
    ari_media=("ari", "mean"), ari_min=("ari", "min"), ari_max=("ari", "max"),
    pct_igual_media=("pct_igual", "mean"), pct_igual_min=("pct_igual", "min"),
    rep_ari_mayor_090=("ari", lambda s: int((s > .90).sum())),
    inercia_rel_min_pct=("inercia_rel", lambda s: 100 * s.min()),
    inercia_rel_media_pct=("inercia_rel", lambda s: 100 * s.mean()),
).reset_index()
res.insert(1, "descripcion", res["escenario"].map(etiquetas))
res.round(4).to_csv(os.path.join(OUT, "tabla_estabilidad_kmeans.csv"), index=False)

P = pd.concat(perfiles)
pr = perfil(lab_ref)
filas = []
PRINC = ["semillas", "sub50", "sub20"]
Pp = P[P.escenario.isin(PRINC)]
for g in pr.index:
    q = Pp[Pp.grupo == g]
    fila = {"grupo": g, "nombre": nombres.get(g, str(g))}
    for c in ["pct", "tcac_mediana", "pct_aumenta_altura", "pct_aumenta_predios"]:
        fila[f"{c}_ref"] = pr.loc[g, c]
        fila[f"{c}_min"] = q[c].min()
        fila[f"{c}_max"] = q[c].max()
    filas.append(fila)
tp = pd.DataFrame(filas).sort_values("tcac_mediana_ref", ascending=False)
tp.round(2).to_csv(os.path.join(OUT, "tabla_estabilidad_perfiles.csv"), index=False)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1, 1.4]})
datos = [rep.loc[rep.escenario == e, "ari"] for e in ESCENARIOS]
bp = a1.boxplot(datos, widths=.5, patch_artist=True, medianprops={"color": "black"})
for b in bp["boxes"]:
    b.set(facecolor="#C9D7E6", edgecolor=AZUL)
a1.set_xticks([1, 2, 3, 4], ["30\nsemillas", "Muestra\n50 %", "Muestra\n20 %", "Una\ninic.*"], fontsize=6.8)
bp["boxes"][3].set(facecolor="#EEEEEE", edgecolor=GRIS)
a1.set_ylabel("ARI frente a la referencia")
a1.set_title("Coincidencia de la partición", fontsize=9)
a1.axhline(.9, color=GRIS, ls="--", lw=.8)
lo = min(.8, rep["ari"].min() - .02)
a1.set_ylim(lo, 1.005)

orden = tp["grupo"].tolist()
y = np.arange(len(orden))[::-1]
for yi, g in zip(y, orden):
    q = Pp[Pp.grupo == g]["tcac_mediana"]
    a2.plot([q.min(), q.max()], [yi, yi], color=TERR, lw=4, alpha=.45, solid_capstyle="round")
    a2.plot(pr.loc[g, "tcac_mediana"], yi, "o", color=AZUL, ms=5)
cortos = [nombres.get(g, str(g)).split(" – ")[0].capitalize() + "\n" + nombres.get(g, "").split(" – ")[-1]
          for g in orden]
a2.set_yticks(y, cortos, fontsize=6.3)
a2.set_xlabel("TCAC real mediana (%)")
a2.set_title("Perfil de valorización por tipología", fontsize=9)
a2.plot([], [], "o", color=AZUL, ms=5, label="Referencia (Tabla 9.10)")
a2.plot([], [], color=TERR, lw=4, alpha=.45, label="Rango en 90 repeticiones")
a2.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(.45, -.2), ncol=2)
a1.text(0, -.3, "* Diagnóstico: una sola inicialización por semilla", transform=a1.transAxes, fontsize=6, color=GRIS)
fig.subplots_adjust(wspace=1.0)
fig.savefig(os.path.join(FIG, "fig21_estabilidad_kmeans.pdf")); plt.close(fig)

print("\n=== ESTABILIDAD POR ESCENARIO ===")
print(res.round(3).to_string(index=False))
print("\n=== PERFILES: REFERENCIA Y RANGO ===")
print(tp.round(2).to_string(index=False))
