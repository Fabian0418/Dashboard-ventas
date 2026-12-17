"""Dashboard de ventas de una bodega (Streamlit)."""
import sys
from datetime import date, timedelta
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.append(str(Path(__file__).parent / "src"))
import consultas as q  # noqa: E402
import generar_datos  # noqa: E402

# Si la base de datos no existe (por ejemplo, al desplegar en la nube), se crea sola.
if not q.RUTA_DB.exists():
    generar_datos.main()

# Estilo común de los gráficos
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = [
    "#0F766E", "#F59E0B", "#3B82F6", "#EF4444", "#8B5CF6", "#64748B",
]

st.set_page_config(page_title="Dashboard Bodega", page_icon="🛒", layout="wide")
st.title("🛒 Dashboard de ventas - Bodega")
st.caption("Datos ficticios de una bodega peruana · Python, SQL, pandas y Plotly")


@st.cache_data
def cargar(desde, hasta, cats):
    return q.detalle(desde, hasta, list(cats))


def variacion(actual, anterior):
    """Texto de variación porcentual respecto al periodo anterior."""
    if not anterior:
        return None
    return f"{(actual - anterior) / anterior * 100:+.1f}%"


# ---------- Filtros (barra lateral) ----------
min_f, max_f = q.rango_de_fechas()
min_d, max_d = date.fromisoformat(min_f), date.fromisoformat(max_f)

st.sidebar.header("Filtros")
rango = st.sidebar.date_input(
    "Periodo", value=(min_d, max_d), min_value=min_d, max_value=max_d
)
cats = st.sidebar.multiselect("Categorías", q.categorias(), default=q.categorias())

if len(rango) != 2 or not cats:
    st.info("Elige un periodo (fecha inicial y final) y al menos una categoría.")
    st.stop()

df = cargar(rango[0].isoformat(), rango[1].isoformat(), tuple(cats))
if df.empty:
    st.warning("No hay ventas con esos filtros.")
    st.stop()

# ---------- Periodo anterior (misma duración) para comparar ----------
dias = (rango[1] - rango[0]).days + 1
prev_fin = rango[0] - timedelta(days=1)
prev_ini = prev_fin - timedelta(days=dias - 1)
k_prev = None
if prev_ini >= min_d:
    df_prev = cargar(prev_ini.isoformat(), prev_fin.isoformat(), tuple(cats))
    if not df_prev.empty:
        k_prev = q.kpis(df_prev)

# ---------- KPIs ----------
k = q.kpis(df)
margen = k["utilidad"] / k["ingreso"] * 100
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Ventas totales", f"S/ {k['ingreso']:,.0f}",
          variacion(k["ingreso"], k_prev["ingreso"]) if k_prev else None)
c2.metric("Utilidad", f"S/ {k['utilidad']:,.0f}",
          variacion(k["utilidad"], k_prev["utilidad"]) if k_prev else None)
c3.metric("Margen", f"{margen:.1f}%")
c4.metric("Compras (tickets)", f"{k['tickets']:,}",
          variacion(k["tickets"], k_prev["tickets"]) if k_prev else None)
c5.metric("Ticket promedio", f"S/ {k['ticket_promedio']:,.2f}",
          variacion(k["ticket_promedio"], k_prev["ticket_promedio"]) if k_prev else None)
if k_prev:
    st.caption("Las variaciones comparan con el periodo anterior de la misma duración.")

st.divider()

# ---------- Pestañas ----------
tab1, tab2, tab3 = st.tabs(["📈 Resumen", "📦 Productos", "💳 Clientes y pagos"])

with tab1:
    fig = px.line(q.ventas_por_dia(df), x="fecha", y="ingreso", title="Ventas por día")
    fig.update_layout(xaxis_title=None, yaxis_title="S/")
    st.plotly_chart(fig, width="stretch")

    fig = px.bar(q.ventas_por_dia_semana(df), x="dia_semana", y="ingreso",
                 title="Venta promedio por día de la semana")
    fig.update_layout(xaxis_title=None, yaxis_title="S/")
    st.plotly_chart(fig, width="stretch")

with tab2:
    izq, der = st.columns(2)

    top = q.top_productos(df).sort_values("ingreso")
    fig = px.bar(top, x="ingreso", y="nombre", orientation="h", title="Top 10 productos")
    fig.update_layout(xaxis_title="S/", yaxis_title=None)
    izq.plotly_chart(fig, width="stretch")

    fig = px.pie(q.ventas_por_categoria(df), names="categoria", values="ingreso", color="categoria",
                 title="Ventas por categoría", hole=0.4)
    der.plotly_chart(fig, width="stretch")

    fig = px.bar(q.margen_por_categoria(df), x="margen", y="categoria", orientation="h",
                 title="Margen de ganancia por categoría (%)", text_auto=".1f")
    fig.update_layout(xaxis_title="%", yaxis_title=None)
    st.plotly_chart(fig, width="stretch")

with tab3:
    fig = px.pie(q.ventas_por_metodo(df), names="metodo_pago", values="ingreso", color="metodo_pago",
                 title="Métodos de pago", hole=0.4)
    st.plotly_chart(fig, width="stretch")

# ---------- Datos y descarga ----------
with st.expander("Ver datos detallados"):
    st.dataframe(df, width="stretch")
    st.download_button("⬇️ Descargar CSV", df.to_csv(index=False).encode("utf-8"),
                       "ventas_bodega.csv", "text/csv")