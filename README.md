# 🛒 Dashboard de ventas - Bodega

![Tests](https://github.com/Fabian0418/dashboard-bodega/actions/workflows/tests.yml/badge.svg)

🔗 **Demo del dashboard:** https://dashboard-ventas-qlkljpmam8skrecpjpcx4p.streamlit.app/

Dashboard interactivo que analiza seis meses de ventas de una bodega peruana (datos ficticios): indicadores, productos más vendidos, márgenes, métodos de pago (Yape, Plin, efectivo, tarjeta) y análisis ABC.

![Captura del dashboard](docs/Dashboard.png)

## 💡 Hallazgos (con los datos de ejemplo)

- De viernes a domingo se vende en promedio **60% más por día** que de lunes a jueves, así que conviene reforzar el stock el jueves.
- 12 de 20 productos (60%) generan alrededor del **80% de las ventas** (análisis ABC).
- **Yape y Plin** ya representan el 38% de las ventas.
- Panadería tiene el mayor margen (37.5%) y Lácteos el menor (20.5%).

Estos textos se calculan automáticamente en el dashboard según el periodo y las categorías que elijas.

## ✨ Qué incluye

- Indicadores con comparación contra el periodo anterior
- Filtros por fechas y categorías
- Gráficos de ventas por día, top de productos, margen por categoría y métodos de pago
- Análisis ABC (Pareto) de productos
- Descarga de datos en CSV y posibilidad de **subir tu propio CSV**
- Pruebas automáticas con `pytest` y verificación en GitHub Actions

## 🧰 Tecnologías

Python · SQL (SQLite) · pandas · Plotly · Streamlit · pytest · GitHub Actions

## 🗄️ Modelo de datos

```mermaid
erDiagram
    PRODUCTOS ||--o{ VENTAS : "se vende en"
    PRODUCTOS {
        int id PK
        string nombre
        string categoria
        float precio_compra
        float precio_venta
    }
    VENTAS {
        int id PK
        string fecha
        int ticket
        int producto_id FK
        int cantidad
        string metodo_pago
    }
```

Las consultas están escritas en SQL puro en [`sql/consultas.sql`](sql/consultas.sql), incluyendo funciones de ventana para el análisis ABC.

## 🚀 Cómo ejecutarlo

```bash
git clone https://github.com/Fabian0418/dashboard-bodega.git
cd dashboard-bodega
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python src/generar_datos.py  # crea la base de datos
streamlit run app.py
```

## ✅ Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```

## 📁 Estructura

```
├── app.py               # dashboard (Streamlit)
├── src/
│   ├── generar_datos.py # crea la base SQLite con datos ficticios
│   └── consultas.py     # consultas y cálculos
├── sql/consultas.sql    # las mismas métricas en SQL puro
├── tests/               # pruebas con pytest
└── .github/workflows/   # ejecución automática de pruebas
```

## 📄 Licencia

MIT
