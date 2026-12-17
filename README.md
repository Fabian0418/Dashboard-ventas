# 🛒 Dashboard de ventas - Bodega

Dashboard interactivo que analiza las ventas de una bodega peruana (datos ficticios, junio-noviembre 2026): ventas por día, productos más vendidos, utilidad, métodos de pago (Yape, Plin, efectivo, tarjeta) y comportamiento por día de la semana.


## Tecnologías
Python · SQL (SQLite) · pandas · Plotly · Streamlit

## Cómo ejecutarlo
```bash
git clone https://github.com/TU-USUARIO/dashboard-bodega.git
cd dashboard-bodega
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python src/generar_datos.py  # crea la base de datos
streamlit run app.py
```

## Qué demuestra
- Modelado de una base relacional (productos y ventas) y consultas SQL con JOIN
- Cálculo de indicadores: ingresos, utilidad, ticket promedio
- Filtros interactivos por fechas y categorías

## Enlace donde se subio el proyecto para demo: 

https://dashboard-ventas-qlkljpmam8skrecpjpcx4p.streamlit.app/ 