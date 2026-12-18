-- =====================================================================
-- Consultas SQL del dashboard de la bodega (SQLite)
-- Son las mismas métricas que muestra el dashboard, escritas en SQL puro.
--
-- Tablas:
--   productos(id, nombre, categoria, precio_compra, precio_venta)
--   ventas(id, fecha, ticket, producto_id, cantidad, metodo_pago)
-- Cambia las fechas del BETWEEN para analizar otro periodo.
-- =====================================================================

-- 1. Indicadores generales
SELECT
    ROUND(SUM(v.cantidad * p.precio_venta), 2)                          AS ventas_totales,
    ROUND(SUM(v.cantidad * (p.precio_venta - p.precio_compra)), 2)      AS utilidad,
    COUNT(DISTINCT v.ticket)                                            AS tickets,
    ROUND(SUM(v.cantidad * p.precio_venta) * 1.0 / COUNT(DISTINCT v.ticket), 2) AS ticket_promedio
FROM ventas v
JOIN productos p ON p.id = v.producto_id
WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30';

-- 2. Ventas por día
SELECT
    v.fecha,
    ROUND(SUM(v.cantidad * p.precio_venta), 2) AS ventas
FROM ventas v
JOIN productos p ON p.id = v.producto_id
WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
GROUP BY v.fecha
ORDER BY v.fecha;

-- 3. Top 10 productos por ventas
SELECT
    p.nombre,
    SUM(v.cantidad)                            AS unidades,
    ROUND(SUM(v.cantidad * p.precio_venta), 2) AS ventas
FROM ventas v
JOIN productos p ON p.id = v.producto_id
WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
GROUP BY p.nombre
ORDER BY ventas DESC
LIMIT 10;

-- 4. Margen de ganancia por categoría
SELECT
    p.categoria,
    ROUND(SUM(v.cantidad * p.precio_venta), 2) AS ventas,
    ROUND(SUM(v.cantidad * (p.precio_venta - p.precio_compra)), 2) AS utilidad,
    ROUND(SUM(v.cantidad * (p.precio_venta - p.precio_compra)) * 100.0
          / SUM(v.cantidad * p.precio_venta), 1) AS margen_pct
FROM ventas v
JOIN productos p ON p.id = v.producto_id
WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
GROUP BY p.categoria
ORDER BY margen_pct DESC;

-- 5. Ventas por método de pago
SELECT
    v.metodo_pago,
    ROUND(SUM(v.cantidad * p.precio_venta), 2) AS ventas
FROM ventas v
JOIN productos p ON p.id = v.producto_id
WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
GROUP BY v.metodo_pago
ORDER BY ventas DESC;

-- 6. Venta promedio por día de la semana
-- Primero se suma cada día, luego se promedia por nombre de día.
WITH por_dia AS (
    SELECT
        v.fecha,
        strftime('%w', v.fecha)                    AS dia_num,   -- 0 = domingo
        SUM(v.cantidad * p.precio_venta)           AS ventas
    FROM ventas v
    JOIN productos p ON p.id = v.producto_id
    WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
    GROUP BY v.fecha
)
SELECT
    CASE dia_num
        WHEN '1' THEN 'Lunes'  WHEN '2' THEN 'Martes'  WHEN '3' THEN 'Miércoles'
        WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado'
        ELSE 'Domingo'
    END                          AS dia,
    ROUND(AVG(ventas), 2)        AS venta_promedio
FROM por_dia
GROUP BY dia_num
ORDER BY CASE dia_num WHEN '0' THEN 7 ELSE CAST(dia_num AS INTEGER) END;

-- 7. Análisis ABC (Pareto) con funciones de ventana
-- A: productos que forman el 80% de las ventas, B: el siguiente 15%, C: el resto.
WITH por_producto AS (
    SELECT
        p.nombre,
        SUM(v.cantidad * p.precio_venta) AS ventas
    FROM ventas v
    JOIN productos p ON p.id = v.producto_id
    WHERE v.fecha BETWEEN '2026-06-01' AND '2026-11-30'
    GROUP BY p.nombre
),
acumulado AS (
    SELECT
        nombre,
        ventas,
        ventas * 100.0 / SUM(ventas) OVER ()                          AS pct,
        SUM(ventas) OVER (ORDER BY ventas DESC) * 100.0 / SUM(ventas) OVER () AS pct_acumulado
    FROM por_producto
)
SELECT
    nombre,
    ROUND(ventas, 2)         AS ventas,
    ROUND(pct_acumulado, 1)  AS pct_acumulado,
    CASE
        WHEN pct_acumulado - pct < 80 THEN 'A'
        WHEN pct_acumulado - pct < 95 THEN 'B'
        ELSE 'C'
    END                      AS clase
FROM acumulado
ORDER BY ventas DESC;