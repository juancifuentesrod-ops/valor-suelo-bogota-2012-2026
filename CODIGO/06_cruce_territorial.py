import os, glob, zipfile, re, warnings
import pandas as pd
import geopandas as gpd

warnings.filterwarnings("ignore", category=RuntimeWarning)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "DATOS_FUENTE")
OUT  = os.path.join(RAIZ, "PANEL")
CRS_M = 3116

CAPAS = [
    "Mediana del valor comercial por metro cuadrado de terreno por manzana – Valor de referencia",
    "Densidad predial por manzana. Bogotá D.C",
    "PISOS CONSTRUIDOS",
]

def ruta_vsi(path):
    if path.lower().endswith(".gpkg"):
        return path
    with zipfile.ZipFile(path) as z:
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")]
    return "/vsizip/" + path + "/" + shp[0] if shp else None

def ano_del_nombre(nombre):
    m = re.findall(r"(20\d{2})", nombre)
    return int(m[0]) if m else None

def codigo_valido(c):
    return isinstance(c, str) and len(c) == 9 and c.isdigit()

panel = pd.read_parquet(os.path.join(OUT, "panel_largo.parquet"))
codigos = pd.Series(panel["mancodigo"].unique())
invalidos = codigos[~codigos.map(codigo_valido)]
codigos = set(codigos[codigos.map(codigo_valido)])
print(f"manzanas en el panel: {len(codigos) + len(invalidos):,}  "
      f"codigos invalidos (se excluyen): {list(invalidos)}")

archivos = []
for carpeta in CAPAS:
    fs = [f for f in glob.glob(os.path.join(BASE, carpeta, "*"))
          if f.lower().endswith((".zip", ".gpkg"))]
    archivos += sorted(fs, key=ano_del_nombre, reverse=True)

trozos, faltan = [], set(codigos)
for f in archivos:
    if not faltan:
        break
    vsi = ruta_vsi(f)
    g = gpd.read_file(vsi)
    llave = [c for c in g.columns if c.strip().lower() == "mancodigo"][0]
    g["mancodigo"] = g[llave].astype(str).str.strip()
    g = g.loc[g["mancodigo"].isin(faltan), ["mancodigo", "geometry"]]
    if g.empty:
        continue
    g = g.to_crs(CRS_M)
    g["vig_geom"] = ano_del_nombre(os.path.basename(f))
    trozos.append(g)
    faltan -= set(g["mancodigo"])
    print(f"  {os.path.basename(f):32s} aporta {g['mancodigo'].nunique():>6,} manzanas   faltan {len(faltan):>6,}")

geom = pd.concat(trozos, ignore_index=True)
geom = geom.dissolve(by="mancodigo", aggfunc={"vig_geom": "max"}).reset_index()
geom = gpd.GeoDataFrame(geom, geometry="geometry", crs=CRS_M)
geom.to_file(os.path.join(OUT, "manzanas_geom.gpkg"), driver="GPKG")

pts = geom[["mancodigo", "vig_geom"]].copy()
pts = gpd.GeoDataFrame(pts, geometry=geom.representative_point(), crs=CRS_M)

f_loc = glob.glob(os.path.join(BASE, "Localidades", "*.zip"))[0]
loc = gpd.read_file(ruta_vsi(f_loc)).to_crs(CRS_M)
loc = loc[["LocCodigo", "LocNombre", "geometry"]].rename(
    columns={"LocCodigo": "loc_codigo", "LocNombre": "localidad"})

a = gpd.sjoin(pts, loc, how="left", predicate="within").drop(columns="index_right")
a["metodo"] = "geometria"

fuera = a["loc_codigo"].isna()
if fuera.any():
    cerca = gpd.sjoin_nearest(a.loc[fuera, ["mancodigo", "vig_geom", "geometry"]], loc,
                              how="left", max_distance=500, distance_col="dist_m")
    cerca = cerca.drop_duplicates("mancodigo").drop(columns="index_right")
    a = a.set_index("mancodigo")
    cerca = cerca.set_index("mancodigo")
    a.loc[cerca.index, ["loc_codigo", "localidad"]] = cerca[["loc_codigo", "localidad"]]
    a.loc[cerca.index, "metodo"] = "cercana"
    a = a.reset_index()

f_sec = glob.glob(os.path.join(BASE, "sector catastral", "*.zip"))[0]
sec = gpd.read_file(ruta_vsi(f_sec)).to_crs(CRS_M)
sec_pt = gpd.GeoDataFrame(sec[["SCACODIGO"]], geometry=sec.representative_point(), crs=CRS_M)
sec_loc = gpd.sjoin(sec_pt, loc, how="left", predicate="within")[["SCACODIGO", "loc_codigo", "localidad"]]
sec_loc = sec_loc.rename(columns={"SCACODIGO": "sector"})

sin_geom = sorted(codigos - set(a["mancodigo"]))
b = pd.DataFrame({"mancodigo": pd.Series(sin_geom, dtype=str)})
b["sector"] = b["mancodigo"].str[:6]
b = b.merge(sec_loc, on="sector", how="left")
b["metodo"] = "sector"

v = a[a["metodo"] == "geometria"].assign(sector=lambda d: d["mancodigo"].str[:6])
v = v.merge(sec_loc.rename(columns={"loc_codigo": "loc_sector"})[["sector", "loc_sector"]],
            on="sector", how="inner")
concord = (v["loc_codigo"] == v["loc_sector"]).mean()

a["x"] = a.geometry.x.round(1)
a["y"] = a.geometry.y.round(1)
res = pd.concat([pd.DataFrame(a.drop(columns="geometry")), b.drop(columns="sector")],
                ignore_index=True)
res.loc[res["loc_codigo"].isna(), "metodo"] = "sin_asignar"
res["vig_geom"] = res["vig_geom"].astype("Int64")
res = res[["mancodigo", "loc_codigo", "localidad", "metodo", "vig_geom", "x", "y"]]
res = res.sort_values("mancodigo").reset_index(drop=True)
res.to_csv(os.path.join(OUT, "manzana_localidad.csv"), index=False, encoding="utf-8")

print("\n=== RESULTADO DEL CRUCE ===")
print(res["metodo"].value_counts().to_string())
print(f"\nconcordancia sector vs geometria: {100*concord:.2f} % de {len(v):,} manzanas")
print(f"manzanas sin localidad: {int((res['metodo']=='sin_asignar').sum())}")
print("\nmanzanas por localidad:")
print(res["localidad"].value_counts().to_string())
