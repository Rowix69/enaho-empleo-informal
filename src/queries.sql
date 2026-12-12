-- === QUERY: 01_resumen_macroregion ===
-- Tasa de informalidad ponderada e ingreso mensual Formal vs Informal por macroregión
SELECT
    macroregion,
    COUNT(*) AS muestra_encuestados,
    ROUND(SUM(factor_expansion), 0) AS pea_ocupada,
    ROUND(
        100.0 * SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal')
        / NULLIF(SUM(factor_expansion), 0),
        2
    ) AS tasa_informalidad_pct,
    ROUND(
        SUM(ingreso_mensual * factor_expansion) FILTER (WHERE condicion_empleo = 'Formal' AND ingreso_mensual IS NOT NULL)
        / NULLIF(SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Formal' AND ingreso_mensual IS NOT NULL), 0),
        2
    ) AS ingreso_formal_soles,
    ROUND(
        SUM(ingreso_mensual * factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL)
        / NULLIF(SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL), 0),
        2
    ) AS ingreso_informal_soles
FROM 'data/processed/enaho_empleo_educacion_2025.parquet'
GROUP BY macroregion
ORDER BY tasa_informalidad_pct DESC;


-- === QUERY: 02_educacion_y_brecha_salarial ===
-- Impacto del nivel educativo en la informalidad y brecha salarial porcentual (CTE + Window Function)
WITH metricas_educacion AS (
    SELECT
        nivel_educativo,
        nivel_educativo_orden,
        SUM(factor_expansion) AS pea_ocupada,
        100.0 * SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal')
            / NULLIF(SUM(factor_expansion), 0) AS tasa_informalidad_pct,
        SUM(ingreso_mensual * factor_expansion) FILTER (WHERE condicion_empleo = 'Formal' AND ingreso_mensual IS NOT NULL)
            / NULLIF(SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Formal' AND ingreso_mensual IS NOT NULL), 0) AS ing_formal,
        SUM(ingreso_mensual * factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL)
            / NULLIF(SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL), 0) AS ing_informal
    FROM 'data/processed/enaho_empleo_educacion_2025.parquet'
    WHERE nivel_educativo <> 'Sin dato'
    GROUP BY nivel_educativo, nivel_educativo_orden
)
SELECT
    nivel_educativo,
    ROUND(pea_ocupada, 0) AS pea_ocupada,
    ROUND(100.0 * pea_ocupada / SUM(pea_ocupada) OVER (), 2) AS peso_pea_pct,
    ROUND(tasa_informalidad_pct, 2) AS tasa_informalidad_pct,
    ROUND(ing_formal, 2) AS ingreso_formal_soles,
    ROUND(ing_informal, 2) AS ingreso_informal_soles,
    ROUND(100.0 * (ing_formal - ing_informal) / NULLIF(ing_formal, 0), 2) AS brecha_salarial_pct
FROM metricas_educacion
ORDER BY nivel_educativo_orden;


-- === QUERY: 03_ranking_departamentos ===
-- Ranking de departamentos por informalidad y desviación en puntos porcentuales vs media departamental
WITH dept_stats AS (
    SELECT
        departamento,
        ROUND(SUM(factor_expansion), 0) AS pea_ocupada,
        ROUND(
            100.0 * SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal')
            / NULLIF(SUM(factor_expansion), 0),
            2
        ) AS tasa_informalidad_pct,
        ROUND(
            SUM(ingreso_mensual * factor_expansion) FILTER (WHERE ingreso_mensual IS NOT NULL)
            / NULLIF(SUM(factor_expansion) FILTER (WHERE ingreso_mensual IS NOT NULL), 0),
            2
        ) AS ingreso_promedio_soles
    FROM 'data/processed/enaho_empleo_educacion_2025.parquet'
    WHERE departamento <> 'Desconocido'
    GROUP BY departamento
)
SELECT
    RANK() OVER (ORDER BY tasa_informalidad_pct DESC) AS ranking_informalidad,
    departamento,
    pea_ocupada,
    tasa_informalidad_pct,
    ROUND(tasa_informalidad_pct - AVG(tasa_informalidad_pct) OVER (), 2) AS diff_vs_promedio_dept_pp,
    ingreso_promedio_soles
FROM dept_stats
ORDER BY ranking_informalidad;


-- === QUERY: 04_criticos_por_macroregion ===
-- Top 2 niveles educativos con mayor tasa de informalidad dentro de cada macroregión (PARTITION BY + QUALIFY)
WITH region_edu AS (
    SELECT
        macroregion,
        nivel_educativo,
        ROUND(SUM(factor_expansion), 0) AS pea_ocupada,
        ROUND(
            100.0 * SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal')
            / NULLIF(SUM(factor_expansion), 0),
            2
        ) AS tasa_informalidad_pct,
        ROUND(
            SUM(ingreso_mensual * factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL)
            / NULLIF(SUM(factor_expansion) FILTER (WHERE condicion_empleo = 'Informal' AND ingreso_mensual IS NOT NULL), 0),
            2
        ) AS ingreso_informal_soles
    FROM 'data/processed/enaho_empleo_educacion_2025.parquet'
    WHERE nivel_educativo <> 'Sin dato'
    GROUP BY macroregion, nivel_educativo
)
SELECT
    macroregion,
    ROW_NUMBER() OVER (PARTITION BY macroregion ORDER BY tasa_informalidad_pct DESC) AS puesto_en_region,
    nivel_educativo,
    pea_ocupada,
    tasa_informalidad_pct,
    ingreso_informal_soles
FROM region_edu
QUALIFY puesto_en_region <= 2
ORDER BY macroregion, puesto_en_region;