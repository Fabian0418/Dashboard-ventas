"""Dashboard de ventas de una bodega (Streamlit)."""
import sys
from datetime import date
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.append(str(Path(__file__).parent / "src"))
import consultas as q  # noqa: E402

st.set_page_config(page_title="Dashboard Bodega", page_icon="🛒", layout="wide")
st.title("🛒 Dashboard de ventas - Bodega")

# ---------- Filtros (barra lateral) ----------
min_f, max_f = q.rango_de_fechas()
st.sidebar.header("Filtros")
rango = st.sidebar.date_input(
    "Periodo",
    value=(date.fromisoformat(min_f), date.fromisoformat(max_f)),
    min_value=date.fromisoformat(min_f),
    max_value=date.fromisoformat(max_f),
)
cats = st.sidebar.multiselect("Categorías", q.categorias(), default=q.categorias())

if len(rango) != 2 or not cats:
    st.info("Elige un periodo (fecha inicial y final) y al menos una categoría.")
    st.stop()

df = q.detalle(rango[0].isoformat(), rango[1].isoformat(), cats)
if df.empty:
    st.warning("No hay ventas con esos filtros.")
    st.stop()

# ---------- KPIs ----------
k = q.kpis(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ventas totales", f"S/ {k['ingreso']:,.0f}")
c2.metric("Utilidad", f"S/ {k['utilidad']:,.0f}")
c3.metric("Compras (tickets)", f"{k['tickets']:,}")
c4.metric("Ticket promedio", f"S/ {k['ticket_promedio']:,.2f}")

st.divider()

# ---------- Gráficos ----------
fig = px.line(q.ventas_por_dia(df), x="fecha", y="ingreso", title="Ventas por día")
fig.update_layout(xaxis_title=None, yaxis_title="S/")
st.plotly_chart(fig, width="stretch")

izq, der = st.columns(2)

top = q.top_productos(df).sort_values("ingreso")
fig = px.bar(top, x="ingreso", y="nombre", orientation="h", title="Top 10 productos")
fig.update_layout(xaxis_title="S/", yaxis_title=None)
izq.plotly_chart(fig, width="stretch")

fig = px.pie(q.ventas_por_categoria(df), names="categoria", values="ingreso",
             title="Ventas por categoría", hole=0.4)
der.plotly_chart(fig, width="stretch")

izq, der = st.columns(2)

fig = px.bar(q.ventas_por_dia_semana(df), x="dia_semana", y="ingreso",
             title="Venta promedio por día de la semana")
fig.update_layout(xaxis_title=None, yaxis_title="S/")
izq.plotly_chart(fig, width="stretch")

fig = px.pie(q.ventas_por_metodo(df), names="metodo_pago", values="ingreso",
             title="Métodos de pago", hole=0.4)
der.plotly_chart(fig, width="stretch")

with st.expander("Ver datos detallados"):
    st.dataframe(df, width="stretch")