import os, glob, zipfile, json, sys
import pandas as pd
import pyogrio

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "DATOS_FUENTE")
OUT  = os.path.join(RAIZ, "PANEL")

CAPAS = {
    "valor_ref":  "Mediana del valor comercial por metro cuadrado de terreno por manzana – Valor de referencia",
    "densidad":   "Densidad predial por manzana. Bogotá D.C",
    "pisos":      "PISOS CONSTRUIDOS",
}

def ruta_vsi(path):
    if path.lower().endswith(".gpkg"):
        return path
    with zipfile.ZipFile(path) as z:
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")]
    if not shp:
        return None
    return "/vsizip/" + path + "/" + shp[0]

filas = []
for capa, carpeta in CAPAS.items():
    patron = os.path.join(BASE, carpeta, "*")
    for f in sorted(glob.glob(patron)):
        if not f.lower().endswith((".zip", ".gpkg")):
            continue
        vsi = ruta_vsi(f)
        if vsi is None:
            continue
        try:
            info = pyogrio.read_info(vsi)
        except Exception as e:
            filas.append({"capa": capa, "archivo": os.path.basename(f), "error": str(e)[:120]})
            continue
        filas.append({
            "capa": capa,
            "archivo": os.path.basename(f),
            "n_registros": info["features"],
            "crs": (info["crs"] or "")[:40],
            "geometria": info["geometry_type"],
            "n_campos": len(info["fields"]),
            "campos": "|".join(info["fields"]),
            "tipos": "|".join(str(d) for d in info["dtypes"]),
        })
        print(f"{capa:10s} {os.path.basename(f):35s} n={info['features']:>7} crs={(info['crs'] or '')[:22]:22s} campos={list(info['fields'])}")

df = pd.DataFrame(filas)
os.makedirs(OUT, exist_ok=True)
df.to_csv(os.path.join(OUT, "esquemas.csv"), index=False, encoding="utf-8")
print("\n-> PANEL/esquemas.csv")
