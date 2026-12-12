# Análisis de Empleo Informal y Brecha Salarial en el Perú (ENAHO 2025)

Proyecto end-to-end de **Ingeniería y Análisis de Datos** utilizando microdatos oficiales de la **Encuesta Nacional de Hogares (ENAHO - INEI 2025)**. El objetivo es cuantificar cómo el nivel educativo y la ubicación geográfica determinan la probabilidad de acceder a un empleo formal y la brecha de ingresos frente al sector informal.

![Dashboard Empleo Informal ENAHO 2025](dashboard/dashboard_preview.png)

---

## Pregunta de Negocio
> *¿Cómo varía la tasa de empleo informal y la brecha salarial frente al sector formal según el nivel educativo alcanzado y la macroregión del Perú (Lima Metropolitana vs. Costa, Sierra y Selva) durante el año 2025?*

---

## Hallazgos Principales (Resultados Ponderados)

1. **La paradoja de la educación superior universitaria:**
   * A mayor nivel educativo, la informalidad cae drásticamente: pasa de **93.91%** en trabajadores con *Primaria o menor* a **43.93%** en *Superior Universitaria* y **10.61%** en *Posgrado*.
   * Sin embargo, **Superior Universitaria concentra la mayor brecha salarial porcentual del país (47.28%)**: un profesional universitario formal percibe en promedio **S/ 2,941.21/mes** frente a **S/ 1,550.68/mes** de uno informal.
2. **Brecha territorial marcada (Selva y Sierra vs. Lima Metropolitana):**
   * Mientras **Lima Metropolitana** registra una tasa de informalidad de **59.31%**, la **Selva (84.68%)** y la **Sierra (81.85%)** superan por más de 22 puntos porcentuales a la capital y se ubican muy por encima del promedio nacional (**72.29%**).
   * En la **Sierra**, los trabajadores ocupados con educación primaria o menor enfrentan una informalidad del **96.82%** con ingresos informales promedio de **S/ 716.92/mes** (por debajo de la Remuneración Mínima Vital).
3. **Disparidad departamental y efecto de sectores formales:**
   * **Huancavelica (89.21%)**, **Amazonas (88.52%)** y **Puno (87.54%)** lideran el ranking de informalidad nacional.
   * En el extremo opuesto, **Callao (57.19%)**, **Moquegua (57.96%)** e **Ica (59.24%)** presentan las menores tasas de informalidad. Destaca **Moquegua** con el mayor ingreso mensual promedio del país (**S/ 2,287.63**), impulsado por la formalidad minera e industrial.

---

## Resumen Numérico por Nivel Educativo

| Nivel Educativo | PEA Ocupada | Peso PEA (%) | Tasa Informalidad (%) | Ingreso Formal (S/) | Ingreso Informal (S/) | Brecha Salarial (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Primaria o menor | 3,695,942 | 20.04% | 93.91% | 1,541.28 | 899.53 | 41.64% |
| Secundaria | 8,261,789 | 44.79% | 81.50% | 1,773.19 | 1,202.61 | 32.18% |
| Superior No Universitaria | 3,022,331 | 16.39% | 56.76% | 2,128.79 | 1,326.23 | 37.70% |
| Superior Universitaria | 3,132,377 | 16.98% | 43.93% | 2,941.21 | 1,550.68 | **47.28%** |
| Posgrado | 331,249 | 1.80% | 10.61% | 4,985.85 | 3,060.70 | 38.61% |

---

## Arquitectura y Stack Tecnológico

* **Ingesta y Limpieza (`Python` + `Pandas` + `PyArrow`):**
  * Cruce (`INNER/LEFT JOIN` validado 1:1) entre el **Módulo 300 (Educación)** y el **Módulo 500 (Empleo e Ingresos)** mediante las llaves compuestas `CONGLOME`, `VIVIENDA`, `HOGAR` y `CODPERSO`.
  * Filtrado de la PEA Ocupada (`OCU500 = 1`, **57,716 registros muestrales** equivalentes a **18,460,375 trabajadores**).
  * Reconstrucción de la condición de informalidad siguiendo los criterios metodológicos OIT/INEI (registro RUC/SUNAT `P510A1` para independientes/empleadores y contrato laboral `P511A` + afiliación a pensiones `P558A5` para asalariados).
  * Consolidación de ingresos mensuales de ocupación principal (dependientes `I524A1` + independientes `I538A1`) y compresión columnar de **346.8 MB (CSV)** a **0.52 MB (Parquet)**.
* **Analítica SQL (`DuckDB`):**
  * Consultas analíticas directamente sobre el archivo `.parquet` aplicando **CTEs**, cláusulas `FILTER` y **Window Functions** (`RANK()`, `ROW_NUMBER() OVER(PARTITION BY ...)`, `QUALIFY`) con ponderación muestral (`FAC500A`).
* **Visualización BI (`Power BI` + `DAX`):**
  * Modelo tabular con medidas DAX ponderadas (`SUMX` con `factor_expansion`) para garantizar consistencia exacta entre SQL y el dashboard ejecutivo.

---

## Estructura del Repositorio

```text
enaho-empleo-informal/
├── data/
│   ├── raw/                  # Microdatos crudos del INEI (ignorados en Git)
│   └── processed/            # Dataset limpio en formato .parquet y .csv ligero
├── src/
│   ├── inspect_columns.py    # Auditoría inicial de esquema y codificación INEI
│   ├── clean_data.py         # Pipeline ETL de limpieza, cruce y exportación a Parquet
│   ├── queries.sql           # Consultas analíticas en DuckDB (CTEs y Window Functions)
│   └── run_analysis.py       # Ejecutor Python de las consultas SQL
├── dashboard/
│   ├── reporte_enaho.pbix    # Dashboard interactivo en Power BI Desktop
│   └── dashboard_preview.png # Vista previa del reporte ejecutivo
├── requirements.txt
└── README.md