# Valor del suelo y densificación en Bogotá, 2012–2026

Código para reproducir el panel manzana-año y los análisis del artículo *Valorización del suelo urbano y densificación en Bogotá, 2012–2026: un análisis espacial a escala de manzana catastral con datos abiertos* (J. J. Cifuentes Rodríguez, CUN).

El repositorio contiene solo código y la definición del tablero de Power BI. Los datos de entrada son públicos y se descargan de sus fuentes oficiales; los datos derivados, las figuras y las tablas se generan al correr las rutinas.

## Estructura

```
CODIGO/        19 rutinas de Python (00 a 18), se corren en orden
TABLERO/       modelo semántico (TMDL), medidas DAX, consultas M, tema y proyecto .pbip
DATOS_FUENTE/  datos de entrada (no incluidos, ver abajo)
PANEL/         salidas tabulares (se crea al correr)
FIGURAS/       figuras (se crea al correr)
```

## Requisitos

Python 3.10–3.12.

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

## Datos de entrada

Descargar los archivos y ubicarlos en `DATOS_FUENTE/` con estos nombres de carpeta (las rutinas los buscan así):

| Carpeta | Contenido | Fuente |
|---|---|---|
| `Mediana del valor comercial por metro cuadrado de terreno por manzana – Valor de referencia/` | 15 vigencias, 2012–2026 (`.zip` con shapefile o `.gpkg`) | [Datos Abiertos Bogotá – UAECD](https://datosabiertos.bogota.gov.co/dataset/valor-de-referencia-por-metro-cuadrado-de-terreno) |
| `Densidad predial por manzana. Bogotá D.C/` | 15 vigencias, 2012–2026 | [Datos Abiertos Bogotá – UAECD](https://datosabiertos.bogota.gov.co/dataset/cantidad-de-predios-por-manzana) |
| `PISOS CONSTRUIDOS/` | 15 vigencias, 2012–2026 | [Datos Abiertos Bogotá – UAECD](https://datosabiertos.bogota.gov.co/dataset/numero-de-pisos-ponderado-por-manzana) |
| `Localidades/` | límites de localidad (`.zip`) | [Datos Abiertos Bogotá – UAECD](https://datosabiertos.bogota.gov.co/dataset/localidad-bogota-d-c) |
| `sector catastral/` | sectores catastrales (`.zip`) | [Datos Abiertos Bogotá – UAECD](https://datosabiertos.bogota.gov.co) |
| `IPC DANE/` | anexo de índices del IPC (`*Indices*.xlsx`) | [DANE – IPC](https://www.dane.gov.co/index.php/estadisticas-por-tema/precios-y-costos/indice-de-precios-al-consumidor-ipc) |

Notas:

- El nombre de cada archivo debe contener el año de la vigencia (por ejemplo `valor_ref_m_2015.zip`); de ahí se toma el año.
- La carpeta del valor de referencia lleva una raya (–), no un guion.
- El total descargado ronda 1,4 GB. Las rutinas leen las tablas de atributos directamente de los `.zip`, sin descomprimir.

## Ejecución

Desde la raíz del repositorio:

```
python CODIGO/00_inspeccionar_esquemas.py
python CODIGO/01_extraer_panel.py
...
python CODIGO/16_estabilidad_kmeans.py
```

| Rutinas | Etapa |
|---|---|
| 00–02 | Inspección de esquemas, integración del panel y diagnóstico de calidad |
| 03–05 | Análisis exploratorio y cifras de control |
| 06 | Asignación de cada manzana a su localidad |
| 07–09 | Análisis multivariado, representatividad del panel balanceado y I de Moran |
| 10 | Deflactación a pesos de diciembre de 2025 |
| 11–12 | Valorización real y desigualdad (Gini, p90/p10, Theil) |
| 13 | Conglomerados LISA (p < 0,05 y FDR) |
| 14 | Asociación entre densificación y valorización (Spearman) |
| 15–16 | Tipologías por k-medias y prueba de estabilidad |
| 17–18 | Insumos y páginas del tablero de Power BI |

Las semillas aleatorias están fijas, de modo que los resultados se repiten entre ejecuciones.

## Tablero de Power BI

1. Correr `CODIGO/17_datos_tablero.py` (genera `TABLERO/datos`, `TABLERO/mapa` y `TABLERO/imagenes`).
2. Abrir `TABLERO/pbip/tablero_valor_suelo_bogota.pbip` en Power BI Desktop y cambiar el parámetro `RutaDatos` por la ruta local de `TABLERO\datos\` (terminada en barra invertida).
3. Correr `CODIGO/18_paginas_tablero.py` para escribir las seis páginas y aplicar los cambios externos en Power BI.

El detalle del modelo, las páginas y una construcción manual alternativa está en [`TABLERO/LEEME.md`](TABLERO/LEEME.md).

## Cita

Cifuentes Rodríguez, J. J. (2026). *Valorización del suelo urbano y densificación en Bogotá, 2012–2026: un análisis espacial a escala de manzana catastral con datos abiertos*. Corporación Unificada Nacional de Educación Superior (CUN).
