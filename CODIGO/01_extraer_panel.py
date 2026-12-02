import os, glob, zipfile, re, warnings
import pandas as pd
import pyogrio

warnings.filterwarnings("ignore")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "DATOS_FUENTE")
OUT  = os.path.join(RAIZ, "PANEL")
os.makedirs(OUT, exist_ok=True)

CAPAS = {
    "valor_ref": "Mediana del valor comercial por metro cuadrado de terreno por manzana – Valor de referencia",
    "densidad":  "Densidad predial por manzana. Bogotá D.C",
    "pisos":     "PISOS CONSTRUIDOS",
}

SINONIMOS = {
    "mancodigo":  ["mancodigo"],
    "v_ref":      ["v_ref", "valref", "valor_refe", "valor_referencia"],
    "n_predios":  ["n_predios", "npredios"],
    "altura":     ["altura", "pisos", "pisos_pond"],
    "ano":        ["ano", "vigencia", "año"],
}

def ruta_vsi(path):
    if path.lower().endswith(".gpkg"):
        return path
    with zipfile.ZipFile(path) as z:
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")]
    return "/vsizip/" + path + "/" + shp[0] if shp else None

def ano_del_nombre(nombre):
    m = re.findall(r"(20\d{2})", nombre)
    return int(m[0]) if m else None

def normalizar(df, archivo, capa, trazas):
    ren = {}
    for canon, alias in SINONIMOS.items():
        for col in df.columns:
            if col.strip().lower() in alias:
                ren[col] = canon
                trazas.append({"capa": capa, "archivo": archivo,
                               "campo_original": col, "campo_normalizado": canon})
                break
    return df.rename(columns=ren)

trozos, cobertura, trazas = [], [], []

for capa, carpeta in CAPAS.items():
    for f in sorted(glob.glob(os.path.join(BASE, carpeta, "*"))):
        if not f.lower().endswith((".zip", ".gpkg")):
            continue
        vsi = ruta_vsi(f)
        if vsi is None:
            continue
        nombre = os.path.basename(f)
        df = pyogrio.read_dataframe(vsi, read_geometry=False)
        df = normalizar(df, nombre, capa, trazas)

        ano_arch = ano_del_nombre(nombre)
        ano_campo = None
        if "ano" in df.columns:
            vals = pd.to_numeric(df["ano"], errors="coerce").dropna().unique()
            if len(vals) == 1:
                ano_campo = int(vals[0])
        df["ano"] = ano_arch

        medidas = [c for c in ("v_ref", "n_predios", "altura") if c in df.columns]
        if "mancodigo" not in df.columns or not medidas:
            print(f"  !! {nombre}: sin llave o sin medida -> {list(df.columns)}")
            continue

        df["mancodigo"] = df["mancodigo"].astype(str).str.strip()
        sub = df[["mancodigo", "ano"] + medidas].copy()

        cobertura.append({
            "capa": capa, "archivo": nombre, "ano_archivo": ano_arch,
            "ano_campo_fuente": ano_campo,
            "coincide_ano": (ano_campo == ano_arch) if ano_campo else None,
            "n_registros": len(sub),
            "n_manzanas_unicas": sub["mancodigo"].nunique(),
            "n_duplicados": len(sub) - sub["mancodigo"].nunique(),
            "n_nulos_medida": int(sub[medidas].isna().sum().sum()),
        })
        trozos.append(sub)
        print(f"{capa:10s} {ano_arch} n={len(sub):>6} unicas={sub['mancodigo'].nunique():>6}")

largos = {}
for capa in CAPAS:
    cols = {"valor_ref": "v_ref", "densidad": "n_predios", "pisos": "altura"}[capa]
    ps = [t for t in trozos if cols in t.columns]
    if not ps:
        continue
    d = pd.concat(ps, ignore_index=True)
    d = d.groupby(["mancodigo", "ano"], as_index=False)[cols].median()
    largos[capa] = d

panel = largos["valor_ref"]
for capa in ("densidad", "pisos"):
    if capa in largos:
        panel = panel.merge(largos[capa], on=["mancodigo", "ano"], how="outer")

panel = panel.sort_values(["mancodigo", "ano"]).reset_index(drop=True)
panel.to_parquet(os.path.join(OUT, "panel_largo.parquet"), index=False)
pd.DataFrame(cobertura).to_csv(os.path.join(OUT, "cobertura_vigencias.csv"), index=False)
pd.DataFrame(trazas).drop_duplicates().to_csv(os.path.join(OUT, "mapeo_campos.csv"), index=False)

print("\n=== PANEL ===")
print(f"filas: {len(panel):,}   manzanas unicas: {panel['mancodigo'].nunique():,}   vigencias: {panel['ano'].nunique()}")
print(panel.head(8).to_string())
print("\nnulos por columna:")
print(panel.isna().sum().to_string())
