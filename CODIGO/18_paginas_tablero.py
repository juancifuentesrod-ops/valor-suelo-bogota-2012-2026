import os, json, shutil, hashlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(RAIZ, "TABLERO", "pbip", "tablero_valor_suelo_bogota.Report")
DEF = os.path.join(REP, "definition")
IMG_SRC = os.path.join(RAIZ, "TABLERO", "imagenes")
RES = os.path.join(REP, "StaticResources", "RegisteredResources")
SCH_VIS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"
SCH_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
MARINO, AZUL, CIAN, VERDE, MAGENTA, NARANJA = "#0C2340", "#3553C8", "#39C4F5", "#91DC00", "#CE0058", "#FF9E1B"
COLOR_TIP = {"Alta valorización · suelo barato": "#1F4E79", "Densificación en altura": "#C0623F",
             "Sin cambio (mayoría)": "#D9D9D9", "Densificación predial": "#E3A72F",
             "Baja valorización · suelo caro": "#7B4F9D", "Sin tipología": "#EEEEEE", "Fuera del panel": "#F7F7F7"}

def uid(*partes):
    return hashlib.md5("|".join(map(str, partes)).encode()).hexdigest()[:20]

def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": f"'{v}'"}}}

def col(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}

def med(m, t="d_manzana"):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}

def agg(t, c, f=4):
    return {"Aggregation": {"Expression": col(t, c), "Function": f}}

def proy(campo, nombre=None):
    if "Measure" in campo:
        t, p = campo["Measure"]["Expression"]["SourceRef"]["Entity"], campo["Measure"]["Property"]
        ref = f"{t}.{p}"
    elif "Column" in campo:
        t, p = campo["Column"]["Expression"]["SourceRef"]["Entity"], campo["Column"]["Property"]
        ref = f"{t}.{p}"
    else:
        c = campo["Aggregation"]["Expression"]["Column"]
        t, p = c["Expression"]["SourceRef"]["Entity"], c["Property"]
        fn = {0: "Sum", 1: "Avg", 3: "Min", 4: "Max"}[campo["Aggregation"]["Function"]]
        ref = f"{fn}({t}.{p})"
    d = {"field": campo, "queryRef": ref, "nativeQueryRef": nombre or p}
    if nombre:
        d["displayName"] = nombre
    return d

def contenedor(titulo=None, borde=True):
    o = {}
    if titulo:
        o["title"] = [{"properties": {"show": lit(True), "text": lit(titulo), "fontColor": {"solid": {"color": lit(MARINO)}},
                                       "fontSize": lit(13), "bold": lit(True)}}]
    else:
        o["title"] = [{"properties": {"show": lit(False)}}]
    o["border"] = [{"properties": {"show": lit(borde), "color": {"solid": {"color": lit("#E3E7EE")}}, "radius": lit(8)}}]
    o["background"] = [{"properties": {"show": lit(True), "color": {"solid": {"color": lit("#FFFFFF")}}}}]
    return o

class Pagina:
    def __init__(self, nombre, carpeta=None):
        self.nombre = nombre
        self.id = carpeta or uid("pagina", nombre)
        self.visuales = []
        self.z = 0

    def _add(self, x, y, w, h, visual, titulo=None, borde=True, nombre=None):
        n = nombre or uid(self.id, len(self.visuales), visual["visualType"])
        v = {"$schema": SCH_VIS, "name": n,
             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
             "visual": visual}
        v["visual"]["visualContainerObjects"] = contenedor(titulo, borde)
        self.visuales.append(v)
        self.z += 1
        return v

    def texto(self, x, y, w, h, parrafos, nombre=None):
        ps = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{s}pt", "fontWeight": "bold" if b else "normal",
                                                        "color": c, "fontFamily": "Segoe UI"}}]} for t, s, b, c in parrafos]
        vis = {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]}}
        v = self._add(x, y, w, h, vis, borde=False, nombre=nombre)
        v["visual"]["visualContainerObjects"]["background"] = [{"properties": {"show": lit(False)}}]
        return v

    def tarjeta(self, x, y, w, h, medida, etiqueta, t="d_manzana", fuente=26, etq=11):
        vis = {"visualType": "card",
               "query": {"queryState": {"Values": {"projections": [proy(med(medida, t), etiqueta)]}}},
               "objects": {"labels": [{"properties": {"color": {"solid": {"color": lit(MARINO)}}, "fontSize": lit(fuente),
                                                   "labelDisplayUnits": lit(1)}}],
                           "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(etq)}}],
                           "wordWrap": [{"properties": {"show": lit(True)}}]}}
        return self._add(x, y, w, h, vis)

    def segmentador(self, x, y, w, h, campo, titulo, grupo):
        vis = {"visualType": "slicer",
               "query": {"queryState": {"Values": {"projections": [proy(campo)]}}},
               "objects": {"data": [{"properties": {"mode": lit("Dropdown")}}],
                           "header": [{"properties": {"show": lit(True), "text": lit(titulo)}}]},
               "syncGroup": {"groupName": grupo, "fieldChanges": True, "filterChanges": True}}
        return self._add(x, y, w, h, vis, borde=False)

    def barras(self, x, y, w, h, cat, valores, titulo, tipo="clusteredBarChart", serie=None, orden=None, colores=None):
        qs = {"Category": {"projections": [proy(cat)]},
              "Y": {"projections": [proy(v, n) for v, n in valores]}}
        if serie:
            qs["Series"] = {"projections": [proy(serie)]}
        q = {"queryState": qs}
        if orden:
            q["sortDefinition"] = {"sort": [{"field": orden, "direction": "Descending"}], "isDefaultSort": False}
        objs = {"labels": [{"properties": {"show": lit(True), "fontSize": lit(9)}}]}
        if colores:
            objs["dataPoint"] = colores
        vis = {"visualType": tipo, "query": q, "objects": objs, "drillFilterOtherVisuals": True}
        return self._add(x, y, w, h, vis, titulo)

    def lineas(self, x, y, w, h, cat, valores, titulo, serie=None):
        qs = {"Category": {"projections": [proy(cat)]},
              "Y": {"projections": [proy(v, n) for v, n in valores]}}
        if serie:
            qs["Series"] = {"projections": [proy(serie)]}
        vis = {"visualType": "lineChart", "query": {"queryState": qs},
               "objects": {"categoryAxis": [{"properties": {"axisType": lit("Categorical")}}],
                           "lineStyles": [{"properties": {"showMarker": lit(True)}}]},
               "drillFilterOtherVisuals": True}
        return self._add(x, y, w, h, vis, titulo)

    def tabla(self, x, y, w, h, campos, titulo, totales=False):
        vis = {"visualType": "tableEx",
               "query": {"queryState": {"Values": {"projections": [proy(c, n) for c, n in campos]}}},
               "objects": {"total": [{"properties": {"totals": lit(totales)}}],
                           "values": [{"properties": {"wordWrap": lit(True), "fontSize": lit(10)}}],
                           "columnHeaders": [{"properties": {"wordWrap": lit(True), "fontSize": lit(10)}}]},
               "drillFilterOtherVisuals": True}
        return self._add(x, y, w, h, vis, titulo)

    def imagen(self, x, y, w, h, archivo, titulo):
        vis = {"visualType": "image",
               "objects": {"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {
                   "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": archivo}}}}}],
                           "imageScaling": [{"properties": {"imageScalingType": lit("Fit")}}]}}
        return self._add(x, y, w, h, vis, titulo)

    def mapa_formas(self, x, y, w, h, ubicacion, valor, titulo, recurso):
        vis = {"visualType": "shapeMap",
               "query": {"queryState": {"Category": {"projections": [proy(ubicacion)]},
                                        "Value": {"projections": [proy(valor[0], valor[1])]}}},
               "objects": {
                   "shape": [{"properties": {
                       "datasourceType": lit("file_upload"),
                       "map": {"geoJson": {"type": lit("packaged"), "name": lit("localidades_urbanas.json"),
                                           "content": {"expr": {"ResourcePackageItem": {
                                               "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": recurso}}}}},
                       "projectionEnum": lit("mercator")}}],
                   "dataPoint": [{"properties": {"fillRule": {"linearGradient2": {
                       "min": {"color": lit("#DCEFFA")}, "max": {"color": lit(MARINO)},
                       "nullColoringStrategy": {"strategy": lit("asZero")}}}}}]},
               "drillFilterOtherVisuals": True}
        return self._add(x, y, w, h, vis, titulo)

    def escribir(self):
        d = os.path.join(DEF, "pages", self.id)
        os.makedirs(os.path.join(d, "visuals"), exist_ok=True)
        json.dump({"$schema": SCH_PAGE, "name": self.id, "displayName": self.nombre,
                   "displayOption": "FitToPage", "height": 1080, "width": 1920,
                   "objects": {"background": [{"properties": {"color": {"solid": {"color": lit("#F4F6FA")}},
                                                               "transparency": lit(0)}}]}},
                  open(os.path.join(d, "page.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        vigentes = {v["name"] for v in self.visuales}
        retiro = os.path.join(RAIZ, "TABLERO", "_visuales_retirados", self.id)
        for viejo in os.listdir(os.path.join(d, "visuals")):
            if viejo not in vigentes:
                os.makedirs(retiro, exist_ok=True)
                shutil.move(os.path.join(d, "visuals", viejo), os.path.join(retiro, viejo))
        for v in self.visuales:
            vd = os.path.join(d, "visuals", v["name"])
            os.makedirs(vd, exist_ok=True)
            json.dump(v, open(os.path.join(vd, "visual.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def encabezado(p, titulo, pregunta):
    p.texto(30, 14, 1180, 56, [(titulo, 24, True, MARINO)])
    p.texto(30, 62, 1180, 40, [(pregunta, 13, False, "#4A5568")])
    p.segmentador(1240, 18, 210, 84, col("d_localidad", "localidad"), "Localidad", "localidad")
    p.segmentador(1460, 18, 250, 84, col("d_tipologia", "tipologia"), "Tipología", "tipologia")
    p.segmentador(1720, 18, 170, 84, col("d_anio", "ano"), "Vigencia", "vigencia")
    p.texto(30, 1040, 1860, 34, [("Fuente: UAECD, datos abiertos 2012–2026; IPC del DANE. Pesos constantes de diciembre de 2025. "
                                  "Panel balanceado de 40.300 manzanas. Elaboración propia — J. J. Cifuentes Rodríguez, CUN 2026.",
                                  9, False, "#718096")])

def colores_tipologia():
    out = []
    for t, c in COLOR_TIP.items():
        out.append({"properties": {"fill": {"solid": {"color": lit(c)}}},
                    "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                 "Left": col("d_tipologia", "tipologia"), "Right": {"Literal": {"Value": f"'{t}'"}}}}}]}})
    return out

paginas = []
anio = col("d_anio", "ano")
loc = col("d_localidad", "localidad")

existentes = [d for d in os.listdir(os.path.join(DEF, "pages")) if os.path.isdir(os.path.join(DEF, "pages", d))]
p = Pagina("1. Resumen", existentes[0] if existentes else None)
encabezado(p, "Valor del suelo y densificación en Bogotá, 2012–2026",
           "¿Cuánto se valorizó el suelo y dónde? Panel de 40.300 manzanas catastrales en pesos constantes.")
viejos = sorted(os.listdir(os.path.join(DEF, "pages", p.id, "visuals"))) if existentes else []
kpis = [("Manzanas panel", "Manzanas del panel"), ("Valor real 2012", "Mediana 2012 ($/m²)"),
        ("Valor real 2026", "Mediana 2026 ($/m²)"), ("Valorización real de la mediana", "Valorización real"),
        ("TCAC real mediana", "Tasa anual real (TCAC)"), ("% con pérdida real", "Manzanas con pérdida real"),
        ("Gini 2012", "Gini 2012"), ("Gini 2026", "Gini 2026")]
for i, (m, e) in enumerate(kpis):
    p.tarjeta(30 + i * 233, 120, 220, 140, m, e)
p.mapa_formas(30, 280, 900, 750, loc, (med("TCAC real mediana"), "TCAC real mediana"),
              "Tasa anual de valorización real por localidad (huella urbana)", "localidades_urbanas.json")
p.lineas(960, 280, 930, 370, anio, [(med("Mediana valor real"), "Real (dic-2025)"), (med("Mediana valor nominal"), "Nominal")],
         "Mediana del valor del suelo por m², real frente a nominal")
p.barras(960, 670, 930, 360, loc, [(med("TCAC real mediana"), "TCAC real mediana")],
         "Tasa anual de valorización real por localidad", orden=med("TCAC real mediana"))
paginas.append(p)

p = Pagina("2. Valorización")
encabezado(p, "Valorización real por localidad", "¿Qué localidades se valorizaron más? El suelo barato del sur creció más rápido.")
p.barras(30, 120, 620, 910, loc, [(med("TCAC real mediana"), "TCAC real mediana")],
         "TCAC real mediana por localidad", orden=med("TCAC real mediana"))
p.lineas(680, 120, 1210, 440, col("t_serie_localidad", "ano"),
         [(agg("t_serie_localidad", "mediana_real_localidad", 4), "Mediana real ($/m²)")],
         "Mediana real del valor por localidad (filtre una o varias localidades)", serie=col("t_serie_localidad", "localidad"))
p.barras(680, 580, 580, 450, col("d_manzana", "rango_tcac"), [(med("Manzanas panel"), "Manzanas")],
         "Manzanas por rango de valorización anual real", tipo="clusteredColumnChart")
p.tabla(1280, 580, 610, 450, [(loc, "Localidad"), (med("Valor real 2012"), "Mediana 2012"),
                              (med("Valor real 2026"), "Mediana 2026"), (med("Valorización real de la mediana"), "Valorización"),
                              (med("TCAC real mediana"), "TCAC"), (med("% con pérdida real"), "% con pérdida")],
        "Resumen por localidad", totales=True)
paginas.append(p)

p = Pagina("3. Desigualdad")
encabezado(p, "Desigualdad espacial del valor", "¿Se redujo la brecha? Indicadores de toda la ciudad: no cambian con el filtro de localidad.")
for i, (m, e) in enumerate([("Gini 2012", "Gini 2012"), ("Gini 2026", "Gini 2026"),
                            ("p90/p10 2012", "p90/p10 2012"), ("p90/p10 2026", "p90/p10 2026")]):
    p.tarjeta(30 + i * 228, 120, 215, 140, m, e)
p.lineas(30, 280, 900, 370, anio, [(med("Gini"), "Gini"), (med("Theil"), "Theil")], "Gini y Theil del valor real, por vigencia")
p.lineas(30, 670, 440, 360, anio, [(med("p90/p10"), "p90/p10")], "Brecha p90/p10")
p.lineas(490, 670, 440, 360, anio, [(med("% de Theil entre localidades"), "% entre localidades")],
         "Parte de la desigualdad entre localidades")
p.imagen(960, 120, 930, 910, "fig16_mapas_valor.png", "Valor real del suelo por manzana, 2012 y 2026")
paginas.append(p)

p = Pagina("4. Conglomerados")
encabezado(p, "Autocorrelación y conglomerados espaciales", "¿La valorización se agrupa en el territorio? Alta en el sur, baja en el nororiente.")
for i, (m, e) in enumerate([("Moran 2012", "I de Moran 2012"), ("Moran 2026", "I de Moran 2026"),
                            ("Moran valorización", "Moran de la valorización"), ("Rangos 2026 vs 2012", "Rangos 2026 vs 2012")]):
    p.tarjeta(30 + i * 228, 120, 215, 140, m, e)
p.lineas(30, 280, 900, 330, anio, [(med("I de Moran"), "I de Moran")], "I de Moran global del valor real (k = 8)")
p.barras(30, 630, 900, 400, loc, [(med("% conglomerado alta valorización"), "Alta valorización (alto-alto)"),
                                  (med("% conglomerado baja valorización"), "Baja valorización (bajo-bajo)")],
         "Manzanas en conglomerados LISA de valorización (p < 0,05)", orden=med("% conglomerado alta valorización"))
p.imagen(960, 120, 930, 910, "fig17_lisa.png", "Conglomerados locales (LISA): valor 2012, valor 2026 y valorización")
paginas.append(p)

p = Pagina("5. Densificación y tipologías")
encabezado(p, "Densificación, valorización y tipologías", "¿Densificar se asocia con valorizar? Lo que pesa es el punto de partida (ρ = −0,53).")
for i, (m, e) in enumerate([("ρ valor inicial", "ρ valor inicial"), ("ρ cambio en predios", "ρ cambio en predios"),
                            ("ρ cambio en altura", "ρ cambio en altura"), ("Silueta k=5", "Silueta (k = 5)"),
                            ("ARI 30 semillas", "Estabilidad (ARI)"), ("% mismo grupo (semillas)", "Mismo grupo, 30 semillas")]):
    p.tarjeta(30 + i * 152, 120, 145, 140, m, e, fuente=22, etq=9)
p.barras(30, 280, 900, 430, loc, [(med("Manzanas panel"), "Manzanas")], "Tipologías por localidad (% de manzanas del panel)",
         tipo="hundredPercentStackedBarChart", serie=col("d_tipologia", "tipologia"), colores=colores_tipologia())
p.tabla(30, 730, 900, 300, [(col("d_tipologia", "tipologia"), "Tipología"), (agg("d_tipologia", "pct", 4), "% manzanas"),
                            (agg("d_tipologia", "tcac_mediana", 4), "TCAC real"), (col("d_tipologia", "para_que_sirve"), "Para qué sirve")],
        "Perfil y uso de cada tipología")
p.imagen(960, 120, 930, 910, "fig20_mapa_tipologias.png", "Tipologías de manzanas (k-medias, k = 5)")
paginas.append(p)

p = Pagina("6. Calidad del dato")
encabezado(p, "Calidad y representatividad del panel", "¿Qué tan confiable es el panel? Cobertura, quiebres de la fuente y descarte por localidad.")
p.barras(30, 120, 900, 420, anio, [(med("Cobertura valor"), "Manzanas con valor"), (med("Cobertura altura"), "Manzanas con altura")],
         "Cobertura de la fuente por vigencia", tipo="clusteredColumnChart")
p.tabla(30, 560, 900, 470, [(anio, "Vigencia"), (col("d_anio", "tramo_altura"), "Tramo de altura"),
                            (col("d_anio", "malla_congelada"), "Malla congelada"), (col("d_anio", "nota_calidad"), "Nota de calidad")],
        "Notas de calidad por vigencia")
p.barras(960, 120, 930, 640, loc, [(agg("d_localidad", "tasa_descarte_pct", 4), "% descartado")],
         "Manzanas excluidas del panel balanceado (%)", orden=agg("d_localidad", "tasa_descarte_pct", 4))
p.texto(960, 780, 930, 250, [
    ("Lectura", 13, True, MARINO),
    ("• El cero del valor opera como dato faltante (suelo no edificado).", 11, False, "#2D3748"),
    ("• La altura tiene dos quiebres metodológicos: 2016 y 2023.", 11, False, "#2D3748"),
    ("• La vigencia 2022 del valor replica la de 2021.", 11, False, "#2D3748"),
    ("• El panel representa la ciudad construida y subrepresenta la periferia de bajo valor.", 11, False, "#2D3748")])
paginas.append(p)

for p in paginas:
    p.escribir()
json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
           "pageOrder": [p.id for p in paginas], "activePageName": paginas[0].id},
          open(os.path.join(DEF, "pages", "pages.json"), "w", encoding="utf-8"), indent=2)

os.makedirs(RES, exist_ok=True)
imgs = ["fig16_mapas_valor.png", "fig17_lisa.png", "fig20_mapa_tipologias.png"]
for f in imgs:
    shutil.copy(os.path.join(IMG_SRC, f), os.path.join(RES, f))
shutil.copy(os.path.join(RAIZ, "TABLERO", "mapa", "localidades_urbanas.json"), os.path.join(RES, "localidades_urbanas.json"))
shutil.copy(os.path.join(RAIZ, "TABLERO", "tema_cun.json"), os.path.join(RES, "tema_cun.json"))
rep = json.load(open(os.path.join(DEF, "report.json"), encoding="utf-8"))
paquetes = [r for r in rep.get("resourcePackages", []) if r["name"] != "RegisteredResources"]
paquetes.append({"name": "RegisteredResources", "type": "RegisteredResources",
                 "items": [{"name": f, "path": f, "type": "Image"} for f in imgs] +
                          [{"name": "localidades_urbanas.json", "path": "localidades_urbanas.json", "type": "ShapeMap"},
                           {"name": "tema_cun.json", "path": "tema_cun.json", "type": "CustomTheme"}]})
rep["resourcePackages"] = paquetes
base = rep["themeCollection"]["baseTheme"]
rep["themeCollection"]["customTheme"] = {"name": "tema_cun.json",
                                         "reportVersionAtImport": base["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
json.dump(rep, open(os.path.join(DEF, "report.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("paginas:", [(p.nombre, len(p.visuales)) for p in paginas])
print("visuales viejos reemplazables:", viejos)
