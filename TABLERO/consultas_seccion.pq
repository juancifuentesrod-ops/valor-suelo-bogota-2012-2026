section Section1;

shared RutaDatos = "C:\ruta\al\proyecto\TABLERO\datos\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true];

shared d_anio = let
    Origen = Csv.Document(File.Contents(RutaDatos & "d_anio.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"ano", Int64.Type}, {"tramo_altura", type text}, {"malla_congelada", type text}, {"nota_calidad", type text}, {"factor_ipc_dic2025", type number}}, "en-US")
in
    Tipos;

shared d_localidad = let
    Origen = Csv.Document(File.Contents(RutaDatos & "d_localidad.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"localidad", type text}, {"loc_codigo", type text}, {"ranking", type number}, {"n_manzanas", type number}, {"mediana_real_2012", type number}, {"mediana_real_2026", type number}, {"tcac_real_mediana", type number}, {"tcac_real_p25", type number}, {"tcac_real_p75", type number}, {"pct_manzanas_perdieron", type number}, {"var_real_de_la_mediana_pct", type number}, {"tasa_descarte_pct", type number}, {"pct_conglomerado_alta_valorizacion", type number}, {"pct_conglomerado_baja_valorizacion", type number}}, "en-US")
in
    Tipos;

shared d_manzana = let
    Origen = Csv.Document(File.Contents(RutaDatos & "d_manzana.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"mancodigo", type text}, {"loc_codigo", type text}, {"localidad", type text}, {"panel_balanceado", type text}, {"v_real_2012", type number}, {"v_real_2026", type number}, {"var_real_pct", type number}, {"tcac_real", type number}, {"tcac_nominal", type number}, {"ano_pico_real", type number}, {"caida_desde_pico_pct", type number}, {"predios_2012", type number}, {"predios_2026", type number}, {"d_predios", type number}, {"altura_2012", type number}, {"altura_2026", type number}, {"d_altura", type number}, {"grupo", type number}, {"tipologia", type text}, {"lisa_valor_2012", type text}, {"lisa_valor_2026", type text}, {"lisa_valorizacion", type text}, {"lisa_fdr_valorizacion", type text}, {"rango_tcac", type text}, {"orden_rango_tcac", type number}}, "en-US")
in
    Tipos;

shared d_tipologia = let
    Origen = Csv.Document(File.Contents(RutaDatos & "d_tipologia.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"grupo", Int64.Type}, {"orden", Int64.Type}, {"tipologia", type text}, {"nombre_tecnico", type text}, {"color", type text}, {"n", type number}, {"pct", type number}, {"tcac_mediana", type number}, {"pct_aumenta_altura", type number}, {"pct_aumenta_predios", type number}, {"valor_2012_mediano", type number}, {"pct_min", type number}, {"pct_max", type number}, {"tcac_mediana_min", type number}, {"tcac_mediana_max", type number}, {"para_que_sirve", type text}}, "en-US")
in
    Tipos;

shared f_manzana_anio = let
    Origen = Csv.Document(File.Contents(RutaDatos & "f_manzana_anio.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"mancodigo", type text}, {"ano", Int64.Type}, {"v_nominal", type number}, {"v_real", type number}, {"n_predios", type number}, {"altura", type number}}, "en-US")
in
    Tipos;

shared t_asociacion_localidad = let
    Origen = Csv.Document(File.Contents(RutaDatos & "t_asociacion_localidad.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"localidad", type text}, {"variable", type text}, {"n", Int64.Type}, {"rho", type number}, {"p", type number}, {"significativa_fdr", type text}}, "en-US")
in
    Tipos;

shared t_ciudad_anio = let
    Origen = Csv.Document(File.Contents(RutaDatos & "t_ciudad_anio.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"ano", Int64.Type}, {"mediana_nominal", type number}, {"mediana_real", type number}, {"gini", type number}, {"p90_p10", type number}, {"theil", type number}, {"pct_entre_localidades", type number}, {"moran_I", type number}, {"manzanas_con_valor", Int64.Type}, {"manzanas_con_predios", Int64.Type}, {"manzanas_con_altura", Int64.Type}, {"indice_real_2012_100", type number}}, "en-US")
in
    Tipos;

shared t_estabilidad = let
    Origen = Csv.Document(File.Contents(RutaDatos & "t_estabilidad.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"escenario", type text}, {"descripcion", type text}, {"ari_media", type number}, {"ari_min", type number}, {"ari_max", type number}, {"pct_igual_media", type number}, {"pct_igual_min", type number}, {"rep_ari_mayor_090", Int64.Type}, {"inercia_rel_min_pct", type number}, {"inercia_rel_media_pct", type number}}, "en-US")
in
    Tipos;

shared t_indicadores = let
    Origen = Csv.Document(File.Contents(RutaDatos & "t_indicadores.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"clave", type text}, {"valor", type number}, {"descripcion", type text}}, "en-US")
in
    Tipos;

shared t_serie_localidad = let
    Origen = Csv.Document(File.Contents(RutaDatos & "t_serie_localidad.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"ano", Int64.Type}, {"localidad", type text}, {"mediana_real_localidad", type number}}, "en-US")
in
    Tipos;
