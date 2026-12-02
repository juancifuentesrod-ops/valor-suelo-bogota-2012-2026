# Tablero de Power BI — Valor del suelo y densificación en Bogotá, 2012–2026

Producto del **objetivo específico 4**. Archivo final: `tablero_valor_suelo_bogota.pbix`.
Todos los insumos se generan con `CODIGO/17_datos_tablero.py`; si se vuelve a correr la cadena, basta con **Actualizar** en Power BI.

## Contenido de la carpeta

| Ruta | Contenido |
|---|---|
| `datos/` | 10 tablas CSV (UTF-8, punto decimal) |
| `mapa/localidades_urbanas.json` | TopoJSON de la huella urbana de las 19 localidades (sin Sumapaz). Clave: `localidad` |
| `imagenes/` | Mapas por manzana (valorización, valor, LISA, tipologías) |
| `consultas_powerquery.m` | Una consulta M por tabla, con tipos y cultura `en-US` |
| `medidas.dax` | Las medidas, para pegar en la vista de consultas DAX |
| `tema_cun.json` | Tema con la paleta institucional CUN |

## Modelo (estrella)

| Tabla | Grano | Filas |
|---|---|---|
| `f_manzana_anio` | manzana × vigencia | 642.842 |
| `d_manzana` | manzana (valorización, densificación, tipología, LISA) | 44.310 |
| `d_localidad` | localidad urbana | 19 |
| `d_anio` | vigencia (tramo de altura, notas de calidad, factor IPC) | 15 |
| `d_tipologia` | tipología (perfil, color, estabilidad, para qué sirve) | 7 |
| `t_ciudad_anio` | año (mediana, Gini, Theil, p90/p10, Moran, cobertura) | 15 |
| `t_serie_localidad` | localidad × año (mediana real) | 285 |
| `t_asociacion_localidad` | localidad × variable (Spearman) | 38 |
| `t_estabilidad` | escenario de la prueba de estabilidad | 4 |
| `t_indicadores` | indicador global (clave, valor) | 12 |

Relaciones (todas de uno a varios, filtro en una dirección):

```
d_manzana[mancodigo]     1 ── * f_manzana_anio[mancodigo]
d_anio[ano]              1 ── * f_manzana_anio[ano]
d_anio[ano]              1 ── 1 t_ciudad_anio[ano]
d_anio[ano]              1 ── * t_serie_localidad[ano]
d_localidad[localidad]   1 ── * d_manzana[localidad]
d_localidad[localidad]   1 ── * t_serie_localidad[localidad]
d_localidad[localidad]   1 ── * t_asociacion_localidad[localidad]
d_tipologia[tipologia]   1 ── * d_manzana[tipologia]
```

## Páginas

| # | Página | Visuales | Pregunta que responde |
|---|---|---|---|
| 1 | Resumen | Tarjetas (manzanas, valorización real de la mediana, TCAC, Gini 2012→2026, % con pérdida), mapa de formas por TCAC, índice real vs. nominal | ¿Cuánto se valorizó el suelo y dónde? |
| 2 | Valorización | Barras de TCAC por localidad, líneas de la mediana real por localidad, distribución por rango de TCAC, tabla por localidad | ¿Qué localidades se valorizaron más? |
| 3 | Desigualdad | Líneas de Gini y Theil, p90/p10, % de Theil entre localidades, mapas de valor 2012 y 2026 | ¿Se redujo la brecha de valor? |
| 4 | Conglomerados | I de Moran por año, % de conglomerados alto-alto y bajo-bajo por localidad, mapa LISA | ¿La valorización se agrupa en el territorio? |
| 5 | Densificación y tipologías | Spearman global, tipologías por localidad (barras 100 %), perfil y uso de cada tipología, estabilidad (ARI), mapa de tipologías | ¿Densificar se asocia con valorizar? ¿Qué grupos hay? |
| 6 | Calidad del dato | Cobertura por vigencia, notas por año, tasa de descarte por localidad | ¿Qué tan confiable y representativo es el panel? |

Filtros de sincronización en todas las páginas: **localidad**, **tipología** y **vigencia** (esta solo afecta la mediana del año seleccionado).
Los indicadores de ciudad (Gini, Theil, Moran) se calcularon sobre toda la ciudad y no cambian con el filtro de localidad; el tablero lo indica.

## Construcción reproducible (la que se usó)

1. `python CODIGO/17_datos_tablero.py` → `datos/`, `mapa/`, `imagenes/`, `consultas_powerquery.m`.
2. Power BI Desktop > **Vista TMDL** > pegar `modelo.tmdl` > **Aplicar** > **Aplicar cambios**: crea el parámetro `RutaDatos`, las 10 tablas, las 8 relaciones y las medidas. Las medidas `% que aumentó altura`, `% que aumentó predios` y `Título filtro` se agregan desde la vista de consultas DAX (`medidas.dax`).
3. **Guardar como** proyecto `.pbip` en `pbip/` y correr `python CODIGO/18_paginas_tablero.py`: escribe las 6 páginas, el mapa de formas, las imágenes y el tema CUN en formato PBIR. Power BI ofrece **Aplicar cambios externos**.
4. **Guardar como** `tablero_valor_suelo_bogota.pbix`.

## Construcción manual alternativa (Power BI Desktop)

1. **Archivo > Opciones > Características en versión preliminar**: activar *Objeto visual de mapa de formas* y reiniciar.
2. **Inicio > Transformar datos > Nuevo parámetro**: `RutaDatos`, texto, valor `<ruta del proyecto>\TABLERO\datos\`.
3. Por cada bloque de `consultas_powerquery.m`: **Nuevo origen > Consulta en blanco > Editor avanzado**, pegar, nombrar la consulta igual que el comentario. **Cerrar y aplicar**.
4. **Vista de modelo**: crear las relaciones de la tabla anterior.
5. **Vista de consultas DAX**: pegar `medidas.dax`, ejecutar y elegir **Actualizar modelo con cambios**.
6. **Vista > Temas > Buscar temas**: `tema_cun.json`.
7. Mapa de formas: **Formato > Configuración del mapa > Mapa personalizado** → `mapa/localidades_urbanas.json`; Ubicación = `d_localidad[localidad]`, Saturación de color = `[TCAC real mediana]`.
8. Ordenar `d_tipologia[tipologia]` por `d_tipologia[orden]` y `d_manzana[rango_tcac]` por `d_manzana[orden_rango_tcac]`.

## Valores de control (sin filtros)

| Medida | Valor esperado |
|---|---|
| Manzanas panel | 40.300 |
| Valor real 2012 / 2026 | $899.350 / $2.661.000 por m² |
| Valorización real de la mediana | +195,9 % |
| TCAC real mediana | 7,51 % |
| % con pérdida real | 2,8 % |
| Gini 2012 / 2026 | 0,397 / 0,307 |
| Ciudad Bolívar: TCAC / % conglomerado alta valorización | 10,13 % / 56,8 % |
| Chapinero: % conglomerado baja valorización | 61,7 % |
