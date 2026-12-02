import os, glob, zipfile, shutil, json
import numpy as np, pandas as pd
import geopandas as gpd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAN = os.path.join(RAIZ, "PANEL")
FIG = os.path.join(RAIZ, "FIGURAS")
TAB = os.path.join(RAIZ, "TABLERO")
for sub in ["datos", "mapa", "imagenes"]:
    os.makedirs(os.path.join(TAB, sub), exist_ok=True)

NOMBRES = {
    "USAQUEN": "Usaquén", "CHAPINERO": "Chapinero", "SANTA FE": "Santa Fe",
    "SAN CRISTOBAL": "San Cristóbal", "USME": "Usme", "TUNJUELITO": "Tunjuelito",
    "BOSA": "Bosa", "KENNEDY": "Kennedy", "FONTIBON": "Fontibón", "ENGATIVA": "Engativá",
    "SUBA": "Suba", "BARRIOS UNIDOS": "Barrios Unidos", "TEUSAQUILLO": "Teusaquillo",
    "LOS MARTIRES": "Los Mártires", "ANTONIO NARIÑO": "Antonio Nariño",
    "PUENTE ARANDA": "Puente Aranda", "CANDELARIA": "La Candelaria",
    "RAFAEL URIBE URIBE": "Rafael Uribe Uribe", "CIUDAD BOLIVAR": "Ciudad Bolívar",
    "SUMAPAZ": "Sumapaz",
}
CORTO = {
    3: "Alta valorización · suelo barato",
    1: "Densificación en altura",
    0: "Sin cambio (mayoría)",
    2: "Densificación predial",
    4: "Baja valorización · suelo caro",
}
COLOR = {3: "#1F4E79", 1: "#C0623F", 0: "#D9D9D9", 2: "#E3A72F", 4: "#7B4F9D"}
USO = {
    3: "Periferia sur que se encareció más rápido sin densificarse: vigilar asequibilidad y presión sobre hogares de bajos ingresos.",
    1: "Manzanas que ganaron pisos: renovación por altura en el sur y occidente; candidatas a seguimiento de cargas urbanísticas.",
    0: "La ciudad consolidada que se valorizó al ritmo general sin cambios físicos: línea de base para comparar.",
    2: "Subdivisión en más predios en el centro ampliado: densificación por loteo y propiedad horizontal.",
    4: "Suelo caro del nororiente que se valorizó menos: mercado maduro, con poco margen de crecimiento real.",
}

def guardar(df, nombre):
    df.to_csv(os.path.join(TAB, "datos", nombre), index=False, encoding="utf-8", lineterminator="\n")
    print(f"  {nombre:28s} {len(df):>8,} filas")

loc = pd.read_csv(os.path.join(PAN, "manzana_localidad.csv"), dtype={"mancodigo": str, "loc_codigo": str})
panel = pd.read_parquet(os.path.join(PAN, "panel_real.parquet"))
vm = pd.read_csv(os.path.join(PAN, "valorizacion_manzana.csv"), dtype={"mancodigo": str})
tip = pd.read_csv(os.path.join(PAN, "tipologia_manzana.csv"), dtype={"mancodigo": str})
base = pd.read_csv(os.path.join(PAN, "base_tipologias.csv"), dtype={"mancodigo": str})
lisa = pd.read_csv(os.path.join(PAN, "lisa_manzana.csv"), dtype={"mancodigo": str})
perfil = pd.read_csv(os.path.join(PAN, "tabla_tipologias_perfil.csv"))
estab_p = pd.read_csv(os.path.join(PAN, "tabla_estabilidad_perfiles.csv"))

dm = loc[["mancodigo", "loc_codigo", "localidad"]].copy()
dm = dm[dm.mancodigo.str.fullmatch(r"\d{9}")]
dm = dm[dm.localidad != "SUMAPAZ"]
dm["localidad"] = dm["localidad"].map(NOMBRES)
dm["panel_balanceado"] = np.where(dm.mancodigo.isin(vm.mancodigo), "Sí", "No")
dm = dm.merge(vm.drop(columns="localidad"), on="mancodigo", how="left")
dm = dm.merge(base[["mancodigo", "predios_2012", "predios_2026", "d_predios",
                    "altura_2012", "altura_2026", "d_altura"]], on="mancodigo", how="left")
dm = dm.merge(tip[["mancodigo", "grupo"]], on="mancodigo", how="left")
dm["tipologia"] = dm["grupo"].map(CORTO)
dm.loc[dm.tipologia.isna(), "tipologia"] = np.where(
    dm.loc[dm.tipologia.isna(), "panel_balanceado"] == "Sí", "Sin tipología", "Fuera del panel")
lis = lisa[["mancodigo", "cl_valor_2012", "cl_valor_2026", "cl_valorizacion", "cl_fdr_valorizacion"]].rename(columns={
    "cl_valor_2012": "lisa_valor_2012", "cl_valor_2026": "lisa_valor_2026",
    "cl_valorizacion": "lisa_valorizacion", "cl_fdr_valorizacion": "lisa_fdr_valorizacion"})
dm = dm.merge(lis, on="mancodigo", how="left")
cortes = [-np.inf, 0, 4, 6, 8, 10, 12, np.inf]
etq = ["< 0 %", "0–4 %", "4–6 %", "6–8 %", "8–10 %", "10–12 %", "≥ 12 %"]
dm["rango_tcac"] = pd.cut(dm["tcac_real"], cortes, labels=etq, right=False).astype(str).replace("nan", "")
dm["orden_rango_tcac"] = pd.cut(dm["tcac_real"], cortes, labels=False, right=False)
dm["grupo"] = dm["grupo"].astype("Int64")
dm["orden_rango_tcac"] = dm["orden_rango_tcac"].astype("Int64")
guardar(dm.round(4), "d_manzana.csv")

f = panel[panel.mancodigo.isin(dm.mancodigo)][["mancodigo", "ano", "v_ref_val", "v_real", "n_predios", "altura"]].copy()
f = f.rename(columns={"v_ref_val": "v_nominal"})
f.loc[f.altura == 0, "altura"] = np.nan
f = f.dropna(subset=["v_nominal", "n_predios", "altura"], how="all")
guardar(f.round(2), "f_manzana_anio.csv")

anos = pd.DataFrame({"ano": range(2012, 2027)})
anos["tramo_altura"] = np.select([anos.ano <= 2015, anos.ano <= 2022], ["2012–2015", "2016–2022"], "2023–2026")
anos["malla_congelada"] = np.where(anos.ano <= 2018, "Sí", "No")
notas = {2022: "El valor de 2022 replica el de 2021 (100 % de las manzanas).",
         2026: "Caída del I de Moran: posible cambio de método; pendiente de confirmar con Catastro."}
anos["nota_calidad"] = anos.ano.map(notas).fillna("")
ipc = pd.read_csv(os.path.join(PAN, "ipc_factores.csv")).rename(columns={"vigencia": "ano"})
anos = anos.merge(ipc[["ano", "factor"]].rename(columns={"factor": "factor_ipc_dic2025"}), on="ano", how="left")
guardar(anos, "d_anio.csv")

dt = perfil.rename(columns={"nombre": "nombre_tecnico"}).copy()
dt["tipologia"] = dt.grupo.map(CORTO)
dt["color"] = dt.grupo.map(COLOR)
dt["para_que_sirve"] = dt.grupo.map(USO)
dt["orden"] = dt.tcac_mediana.rank(ascending=False).astype(int)
dt = dt.merge(estab_p[["grupo", "pct_min", "pct_max", "tcac_mediana_min", "tcac_mediana_max"]], on="grupo")
dt = dt[["grupo", "orden", "tipologia", "nombre_tecnico", "color", "n", "pct", "tcac_mediana",
         "pct_aumenta_altura", "pct_aumenta_predios", "valor_2012_mediano",
         "pct_min", "pct_max", "tcac_mediana_min", "tcac_mediana_max", "para_que_sirve"]]
fila = pd.DataFrame([
    {"grupo": -1, "orden": 6, "tipologia": "Sin tipología", "color": "#EEEEEE",
     "nombre_tecnico": "Sin dato de altura en 2012 o 2026",
     "para_que_sirve": "Manzanas del panel balanceado sin altura en alguno de los extremos."},
    {"grupo": -2, "orden": 7, "tipologia": "Fuera del panel", "color": "#F7F7F7",
     "nombre_tecnico": "Manzana sin valor en alguna de las 15 vigencias",
     "para_que_sirve": "No entra en la valorización ni en las tipologías (ver representatividad)."}])
dt = pd.concat([dt, fila], ignore_index=True)
guardar(dt.round(3), "d_tipologia.csv")

tl = pd.read_csv(os.path.join(PAN, "tabla_valorizacion_localidad.csv"))
rp = pd.read_csv(os.path.join(PAN, "tabla_repr_localidad.csv"))[["localidad", "tasa_descarte_pct"]]
ll = pd.read_csv(os.path.join(PAN, "tabla_lisa_localidad.csv"))[
    ["localidad", "valorizacion: Alto-Alto", "valorizacion: Bajo-Bajo"]].rename(columns={
    "valorizacion: Alto-Alto": "pct_conglomerado_alta_valorizacion",
    "valorizacion: Bajo-Bajo": "pct_conglomerado_baja_valorizacion"})
cod = loc.drop_duplicates("localidad")[["localidad", "loc_codigo"]]
dl = cod.merge(tl, on="localidad", how="left").merge(rp, on="localidad", how="left").merge(ll, on="localidad", how="left")
dl["localidad"] = dl["localidad"].map(NOMBRES)
dl = dl[dl.localidad != "Sumapaz"].sort_values("loc_codigo")
guardar(dl.round(3), "d_localidad.csv")

des = pd.read_csv(os.path.join(PAN, "tabla_desigualdad.csv"))
mor = pd.read_csv(os.path.join(PAN, "tabla_moran.csv"))
mor = mor[(mor.serie == "valor") & (mor.k == 8)][["ano", "I"]].rename(columns={"I": "moran_I"})
ser = pd.read_csv(os.path.join(PAN, "tabla_serie_real.csv"))[["ano", "mediana_nominal", "mediana_real"]]
cob = pd.read_csv(os.path.join(PAN, "tabla_cobertura.csv")).rename(columns={
    "valor": "manzanas_con_valor", "predios": "manzanas_con_predios", "altura": "manzanas_con_altura"})
tc = ser.merge(des[["ano", "gini", "p90_p10", "theil", "pct_entre_localidades"]], on="ano") \
        .merge(mor, on="ano", how="left").merge(cob, on="ano", how="left")
tc["indice_real_2012_100"] = 100 * tc.mediana_real / tc.mediana_real.iloc[0]
guardar(tc.round(4), "t_ciudad_anio.csv")

sr = pd.read_csv(os.path.join(PAN, "tabla_serie_real.csv"))
sl = sr.melt(id_vars="ano", value_vars=[c for c in sr.columns if c.startswith("real_")],
             var_name="localidad", value_name="mediana_real_localidad")
sl["localidad"] = sl.localidad.str.replace("real_", "", regex=False).map(NOMBRES)
guardar(sl.round(0), "t_serie_localidad.csv")

al = pd.read_csv(os.path.join(PAN, "tabla_asociacion_localidad.csv"))
al["localidad"] = al.localidad.map(NOMBRES)
al["variable"] = al.variable.map({"d_predios": "Cambio en predios", "d_altura": "Cambio en altura"})
al["significativa_fdr"] = np.where(al.significativa_fdr, "Sí", "No")
guardar(al, "t_asociacion_localidad.csv")

guardar(pd.read_csv(os.path.join(PAN, "tabla_estabilidad_kmeans.csv")).round(4), "t_estabilidad.csv")

ag = pd.read_csv(os.path.join(PAN, "tabla_asociacion_global.csv")).set_index("variable")
mo = pd.read_csv(os.path.join(PAN, "tabla_moran.csv"))
er = pd.read_csv(os.path.join(PAN, "tabla_estabilidad_rangos.csv")).set_index("ano")
es = pd.read_csv(os.path.join(PAN, "tabla_estabilidad_kmeans.csv")).set_index("escenario")
ind = [
    ("rho_predios", ag.loc["d_predios", "rho"], "Spearman: cambio en predios vs. valorización real"),
    ("rho_altura", ag.loc["d_altura", "rho"], "Spearman: cambio en altura vs. valorización real"),
    ("rho_valor_inicial", ag.loc["log_v2012", "rho"], "Spearman: valor real 2012 vs. valorización real"),
    ("rho_parcial_predios", ag.loc["d_predios", "rho_parcial_valor_inicial"], "Parcial (sin valor inicial): predios"),
    ("rho_parcial_altura", ag.loc["d_altura", "rho_parcial_valor_inicial"], "Parcial (sin valor inicial): altura"),
    ("moran_valorizacion", mo[(mo.serie == "valorizacion_2012_2026") & (mo.k == 8)]["I"].iloc[0],
     "I de Moran de la valorización 2012–2026 (k = 8)"),
    ("rangos_2026_vs_2012", er.loc[2026, "rho_vs_2012"], "Correlación de rangos del valor 2026 vs. 2012"),
    ("silueta_k5", pd.read_csv(os.path.join(PAN, "tabla_kmeans_seleccion.csv")).set_index("k").loc[5, "silueta"],
     "Coeficiente de silueta con k = 5"),
    ("ari_semillas", es.loc["semillas", "ari_media"], "ARI medio con 30 semillas"),
    ("ari_sub50", es.loc["sub50", "ari_media"], "ARI medio con submuestras del 50 %"),
    ("ari_sub20", es.loc["sub20", "ari_media"], "ARI medio con submuestras del 20 %"),
    ("pct_igual_semillas", es.loc["semillas", "pct_igual_media"], "% de manzanas en el mismo grupo (30 semillas)"),
]
guardar(pd.DataFrame(ind, columns=["clave", "valor", "descripcion"]).round(4), "t_indicadores.csv")

import topojson as tp
geo = gpd.read_file(os.path.join(PAN, "manzanas_geom.gpkg"))
geo = geo.merge(loc[["mancodigo", "localidad"]], on="mancodigo")
geo = geo[geo.localidad != "SUMAPAZ"]
geo["geometry"] = geo.geometry.buffer(60)
h = geo.dissolve("localidad").reset_index()[["localidad", "geometry"]]
h["geometry"] = h.geometry.buffer(-40)
zloc = glob.glob(os.path.join(RAIZ, "DATOS_FUENTE", "Localidades", "*.zip"))[0]
with zipfile.ZipFile(zloc) as z:
    shp_loc = [n for n in z.namelist() if n.lower().endswith(".shp")][0]
lim = gpd.read_file("/vsizip/" + zloc + "/" + shp_loc)
lim = lim.to_crs(h.crs)[["LocNombre", "geometry"]].rename(columns={"LocNombre": "localidad"})
h = gpd.overlay(h, lim, how="intersection", keep_geom_type=True)
h = h[h.localidad_1 == h.localidad_2].rename(columns={"localidad_1": "localidad"})[["localidad", "geometry"]]
h = h.dissolve("localidad").reset_index()
h["geometry"] = h.geometry.simplify(25, preserve_topology=True)
h["localidad"] = h.localidad.map(NOMBRES)
h = h.to_crs(4326).set_index("localidad", drop=False)
topo = tp.Topology(h, prequantize=1e5, topology=True)
with open(os.path.join(TAB, "mapa", "localidades_urbanas.json"), "w", encoding="utf-8") as fh:
    fh.write(topo.to_json())
print(f"  localidades_urbanas.json     {len(h)} localidades, "
      f"{os.path.getsize(os.path.join(TAB, 'mapa', 'localidades_urbanas.json')) / 1e3:,.0f} kB")

for fn in ["fig14_mapa_valorizacion.png", "fig16_mapas_valor.png", "fig17_lisa.png", "fig20_mapa_tipologias.png"]:
    shutil.copy(os.path.join(FIG, fn), os.path.join(TAB, "imagenes", fn))
print("  imagenes copiadas")

def tipo_m(serie, col):
    if col in ("mancodigo", "loc_codigo") or serie.dtype == object:
        return "type text"
    if pd.api.types.is_integer_dtype(serie):
        return "Int64.Type"
    return "type number"

bloques = []
for fn in sorted(os.listdir(os.path.join(TAB, "datos"))):
    if not fn.endswith(".csv"):
        continue
    df = pd.read_csv(os.path.join(TAB, "datos", fn), dtype={"mancodigo": str, "loc_codigo": str}, nrows=50000)
    tipos = ", ".join(f'{{"{c}", {tipo_m(df[c], c)}}}' for c in df.columns)
    bloques.append(
        f"// {fn[:-4]}\n"
        "let\n"
        f'    Origen = Csv.Document(File.Contents(RutaDatos & "{fn}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
        "    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),\n"
        f'    Tipos = Table.TransformColumnTypes(Encabezados, {{{tipos}}}, "en-US")\n'
        "in\n    Tipos\n")
with open(os.path.join(TAB, "consultas_powerquery.m"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(bloques))
print("  consultas_powerquery.m generado")

assert dm.mancodigo.is_unique
assert (dm.panel_balanceado == "Sí").sum() == len(vm)
assert set(dl.localidad) == set(h.localidad)
print("controles OK")
