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
    d["dia_semana"] = pd.to_datetime(d["fecha"]).dt.day_of_week.map(dict(enumerate(orden)))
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

def analisis_abc(df):
    """Clasifica productos: A forman el 80% de las ventas, B el siguiente 15%, C el resto."""
    p = (
        df.groupby("nombre", as_index=False)["ingreso"].sum()
        .sort_values("ingreso", ascending=False)
        .reset_index(drop=True)
    )
    participacion = p["ingreso"] / p["ingreso"].sum() * 100
    p["acumulado"] = participacion.cumsum()
    previo = p["acumulado"] - participacion  # % acumulado ANTES de sumar este producto
    p["clase"] = previo.apply(lambda x: "A" if x < 80 else ("B" if x < 95 else "C"))
    return p


def hallazgos(df):
    """Conclusiones automáticas en texto, calculadas con los datos filtrados."""
    textos = []

    # 1. Fin de semana vs entre semana
    d = ventas_por_dia(df)
    d["dow"] = pd.to_datetime(d["fecha"]).dt.day_of_week
    fin = d.loc[d["dow"] >= 4, "ingreso"].mean()    # viernes a domingo
    semana = d.loc[d["dow"] < 4, "ingreso"].mean()  # lunes a jueves
    if pd.notna(fin) and pd.notna(semana) and semana > 0:
        dif = (fin / semana - 1) * 100
        palabra = "más" if dif >= 0 else "menos"
        textos.append(
            f"De viernes a domingo se vende en promedio {abs(dif):.0f}% {palabra} por día "
            "que de lunes a jueves."
        )

    # 2. Margen por categoría
    m = margen_por_categoria(df)
    if len(m) >= 2:
        mejor, peor = m.iloc[-1], m.iloc[0]
        textos.append(
            f"{mejor['categoria']} es la categoría con mayor margen ({mejor['margen']:.1f}%) "
            f"y {peor['categoria']} la de menor margen ({peor['margen']:.1f}%)."
        )

    # 3. Concentración de ventas (ABC)
    abc = analisis_abc(df)
    n_a = int((abc["clase"] == "A").sum())
    textos.append(
        f"{n_a} de {len(abc)} productos ({n_a / len(abc) * 100:.0f}%) generan "
        "alrededor del 80% de las ventas."
    )

    # 4. Pagos digitales
    pagos = ventas_por_metodo(df)
    total = pagos["ingreso"].sum()
    digital = pagos.loc[pagos["metodo_pago"].isin(["Yape", "Plin"]), "ingreso"].sum()
    if digital > 0:
        textos.append(f"Yape y Plin ya representan el {digital / total * 100:.0f}% de las ventas.")

    return textos