"""Dashboard de ventas de una bodega (Streamlit)."""
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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

st.set_page_config(page_title="Dashboard de ventas", page_icon="🛒", layout="wide")

COLUMNAS = ["fecha", "ticket", "metodo_pago", "cantidad", "nombre", "categoria", "ingreso", "utilidad"]


@st.cache_data
def datos_de_ejemplo():
    desde, hasta = q.rango_de_fechas()
    return q.detalle(desde, hasta, q.categorias())


def leer_csv(archivo):
    """Lee un CSV subido por el usuario. Devuelve (datos, mensaje_de_error)."""
    try:
        df = pd.read_csv(archivo)
        faltan = [c for c in COLUMNAS if c not in df.columns]
        if faltan:
            return None, "Faltan columnas: " + ", ".join(faltan)
        df = df[COLUMNAS].copy()
        if df.empty:
            return None, "El CSV está vacío."
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.strftime("%Y-%m-%d")
        for col in ["ticket", "cantidad", "ingreso", "utilidad"]:
            df[col] = pd.to_numeric(df[col])
        return df, None
    except Exception:
        return None, "No pude leer el archivo. Revisa que tenga el formato correcto."


def nombre_desde_archivo(nombre_archivo):
    """'ventas_videojuegos.csv' -> 'Videojuegos'."""
    palabras = Path(nombre_archivo).stem.replace("_", " ").replace("-", " ").split()
    palabras = [p for p in palabras if p.lower() not in ("ventas", "venta", "datos", "csv")]
    return " ".join(palabras).title() or "Mi negocio"


def filtrar(datos, desde, hasta, cats):
    mascara = datos["fecha"].between(desde.isoformat(), hasta.isoformat()) & datos["categoria"].isin(cats)
    return datos[mascara]


def variacion(actual, anterior):
    """Texto de variación porcentual respecto al periodo anterior."""
    if not anterior:
        return None
    return f"{(actual - anterior) / anterior * 100:+.1f}%"


# ---------- Origen de los datos ----------
st.sidebar.header("Datos")
archivo = st.sidebar.file_uploader(
    "Sube tu propio CSV de ventas (opcional)",
    type="csv",
    help="Usa el mismo formato del CSV que se descarga en 'Ver datos detallados'.",
)
datos = datos_de_ejemplo()
negocio = "Bodega"
descripcion = "Datos ficticios de una bodega peruana"
if archivo is not None:
    subidos, error = leer_csv(archivo)
    if error:
        st.sidebar.error(error)
    else:
        datos = subidos
        negocio = nombre_desde_archivo(archivo.name)
        descripcion = (f"Archivo: {archivo.name} · {len(datos):,} registros · "
                       f"del {datos['fecha'].min()} al {datos['fecha'].max()}")
        st.sidebar.success("Usando tu archivo CSV.")

# El nombre se puede cambiar a mano; se reinicia cuando cambia el archivo.
negocio = st.sidebar.text_input("Nombre del negocio", value=negocio, key=f"negocio_{negocio}")
negocio = negocio.strip() or "Mi negocio"

st.title(f"🛒 Dashboard de ventas - {negocio}")
st.caption(f"{descripcion} · Python, SQL, pandas y Plotly")

# ---------- Filtros (barra lateral) ----------
min_d = date.fromisoformat(datos["fecha"].min())
max_d = date.fromisoformat(datos["fecha"].max())
todas = sorted(datos["categoria"].unique())

st.sidebar.header("Filtros")
rango = st.sidebar.date_input(
    "Periodo", value=(min_d, max_d), min_value=min_d, max_value=max_d
)
cats = st.sidebar.multiselect("Categorías", todas, default=todas)

if len(rango) != 2 or not cats:
    st.info("Elige un periodo (fecha inicial y final) y al menos una categoría.")
    st.stop()

df = filtrar(datos, rango[0], rango[1], cats)
if df.empty:
    st.warning("No hay ventas con esos filtros.")
    st.stop()

# ---------- Periodo anterior (misma duración) para comparar ----------
dias = (rango[1] - rango[0]).days + 1
prev_fin = rango[0] - timedelta(days=1)
prev_ini = prev_fin - timedelta(days=dias - 1)
k_prev = None
if prev_ini >= min_d:
    df_prev = filtrar(datos, prev_ini, prev_fin, cats)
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
    st.subheader("💡 Hallazgos")
    for texto in q.hallazgos(df):
        st.markdown(f"- {texto}")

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

    # Análisis ABC (Pareto)
    abc = q.analisis_abc(df)
    colores = {"A": "#0F766E", "B": "#F59E0B", "C": "#94A3B8"}
    fig = go.Figure()
    fig.add_bar(x=abc["nombre"], y=abc["ingreso"], name="Ventas (S/)",
                marker_color=abc["clase"].map(colores).tolist())
    fig.add_scatter(x=abc["nombre"], y=abc["acumulado"], name="% acumulado", yaxis="y2",
                    mode="lines+markers", line=dict(color="#0F172A"))
    fig.update_layout(
        title="Análisis ABC (Pareto) de productos",
        yaxis=dict(title="S/"),
        yaxis2=dict(title="% acumulado", overlaying="y", side="right", range=[0, 105]),
        xaxis_tickangle=-45,
        legend=dict(orientation="h", y=1.15),
    )
    st.plotly_chart(fig, width="stretch")
    st.caption("A (verde): productos que forman el 80% de las ventas · "
               "B (amarillo): el siguiente 15% · C (gris): el último 5%.")

with tab3:
    fig = px.pie(q.ventas_por_metodo(df), names="metodo_pago", values="ingreso", color="metodo_pago",
                 title="Métodos de pago", hole=0.4)
    st.plotly_chart(fig, width="stretch")

# ---------- Datos y descarga ----------
with st.expander("Ver datos detallados"):
    st.dataframe(df, width="stretch")
    st.download_button("⬇️ Descargar CSV", df.to_csv(index=False).encode("utf-8"),
                       f"ventas_{negocio.lower().replace(' ', '_')}.csv", "text/csv")