"""Consultas SQL que alimentan el dashboard."""
import sqlite3
from pathlib import Path

import pandas as pd

RUTA_DB = Path(__file__).resolve().parent.parent / "data" / "bodega.db"

# Base común: cada fila de venta con su producto y sus importes ya calculados.
BASE = """
    SELECT
        v.fecha,
        v.ticket,
        v.metodo_pago,
        v.cantidad,
        p.nombre,
        p.categoria,
        v.cantidad * p.precio_venta                      AS ingreso,
        v.cantidad * (p.precio_venta - p.precio_compra)  AS utilidad
    FROM ventas v
    JOIN productos p ON p.id = v.producto_id
    WHERE v.fecha BETWEEN :desde AND :hasta
"""


def _leer(sql, params):
    con = sqlite3.connect(RUTA_DB)
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


def rango_de_fechas():
    con = sqlite3.connect(RUTA_DB)
    try:
        return con.execute("SELECT MIN(fecha), MAX(fecha) FROM ventas").fetchone()
    finally:
        con.close()


def categorias():
    con = sqlite3.connect(RUTA_DB)
    try:
        filas = con.execute("SELECT DISTINCT categoria FROM productos ORDER BY 1").fetchall()
        return [f[0] for f in filas]
    finally:
        con.close()


def detalle(desde, hasta, cats):
    """Todas las líneas de venta del periodo, filtradas por categoría."""
    df = _leer(BASE, {"desde": desde, "hasta": hasta})
    return df[df["categoria"].isin(cats)]


def kpis(df):
    ingreso = df["ingreso"].sum()
    tickets = df["ticket"].nunique()
    return {
        "ingreso": ingreso,
        "utilidad": df["utilidad"].sum(),
        "tickets": tickets,
        "ticket_promedio": ingreso / tickets if tickets else 0,
    }


def ventas_por_dia(df):
    return df.groupby("fecha", as_index=False)["ingreso"].sum()


def top_productos(df, n=10):
    return (
        df.groupby("nombre", as_index=False)
        .agg(ingreso=("ingreso", "sum"), unidades=("cantidad", "sum"))
        .sort_values("ingreso", ascending=False)
        .head(n)
    )


def ventas_por_categoria(df):
    return df.groupby("categoria", as_index=False)["ingreso"].sum()


def ventas_por_metodo(df):
    return df.groupby("metodo_pago", as_index=False)["ingreso"].sum()


def ventas_por_dia_semana(df):
    orden = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    d = df.copy()
    d["dia_semana"] = pd.to_datetime(d["fecha"]).dt.dayofweek.map(dict(enumerate(orden)))
    por_dia = d.groupby(["fecha", "dia_semana"], as_index=False)["ingreso"].sum()
    prom = por_dia.groupby("dia_semana", as_index=False)["ingreso"].mean()
    prom["dia_semana"] = pd.Categorical(prom["dia_semana"], categories=orden, ordered=True)
    return prom.sort_values("dia_semana")
def margen_por_categoria(df):
    g = df.groupby("categoria", as_index=False).agg(
        ingreso=("ingreso", "sum"), utilidad=("utilidad", "sum")
    )
    g["margen"] = g["utilidad"] / g["ingreso"] * 100
    return g.sort_values("margen")