"""Genera una base de datos SQLite con ventas ficticias de una bodega."""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

RUTA_DB = Path(__file__).resolve().parent.parent / "data" / "bodega.db"

# (nombre, categoria, precio_compra, precio_venta)
PRODUCTOS = [
    ("Inca Kola 1.5L", "Bebidas", 5.20, 6.50),
    ("Coca Cola 1.5L", "Bebidas", 5.30, 6.50),
    ("Agua San Luis 625ml", "Bebidas", 0.90, 1.50),
    ("Cerveza Cusqueña 620ml", "Bebidas", 6.00, 8.00),
    ("Arroz Costeño 1kg", "Abarrotes", 3.80, 4.80),
    ("Azúcar Rubia 1kg", "Abarrotes", 3.20, 4.00),
    ("Aceite Primor 1L", "Abarrotes", 8.50, 10.50),
    ("Fideos Don Vittorio 500g", "Abarrotes", 2.60, 3.50),
    ("Atún Florida 170g", "Abarrotes", 4.80, 6.20),
    ("Leche Gloria 400g", "Lácteos", 3.70, 4.50),
    ("Yogurt Gloria 1L", "Lácteos", 5.50, 7.00),
    ("Huevos (unidad)", "Lácteos", 0.50, 0.70),
    ("Pan francés (unidad)", "Panadería", 0.25, 0.40),
    ("Galletas Soda Field", "Snacks", 0.80, 1.20),
    ("Papas Lays", "Snacks", 1.60, 2.50),
    ("Chizito", "Snacks", 0.90, 1.50),
    ("Papel higiénico (4 rollos)", "Limpieza", 4.50, 6.00),
    ("Detergente Bolívar 500g", "Limpieza", 5.00, 6.80),
    ("Lejía Clorox 1L", "Limpieza", 3.20, 4.50),
    ("Jabón de tocador", "Limpieza", 1.80, 2.80),
]

METODOS_PAGO = ["Efectivo", "Yape", "Plin", "Tarjeta"]
PESOS_PAGO = [55, 28, 10, 7]


def crear_tablas(con):
    con.executescript(
        """
        DROP TABLE IF EXISTS ventas;
        DROP TABLE IF EXISTS productos;

        CREATE TABLE productos (
            id            INTEGER PRIMARY KEY,
            nombre        TEXT NOT NULL,
            categoria     TEXT NOT NULL,
            precio_compra REAL NOT NULL,
            precio_venta  REAL NOT NULL
        );

        CREATE TABLE ventas (
            id          INTEGER PRIMARY KEY,
            fecha       TEXT NOT NULL,      -- formato YYYY-MM-DD
            ticket      INTEGER NOT NULL,   -- agrupa los productos de una misma compra
            producto_id INTEGER NOT NULL,
            cantidad    INTEGER NOT NULL,
            metodo_pago TEXT NOT NULL,
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        );
        """
    )


def generar_ventas(con, inicio, fin):
    random.seed(42)  # mismos datos cada vez que lo ejecutes
    ticket = 0
    dia = inicio
    while dia <= fin:
        es_fin_de_semana = dia.weekday() >= 4  # viernes, sábado, domingo
        n_tickets = random.randint(35, 55) if es_fin_de_semana else random.randint(20, 38)
        for _ in range(n_tickets):
            ticket += 1
            metodo = random.choices(METODOS_PAGO, weights=PESOS_PAGO)[0]
            n_items = random.choices([1, 2, 3, 4, 5], weights=[30, 30, 20, 12, 8])[0]
            productos = random.sample(range(1, len(PRODUCTOS) + 1), n_items)
            for pid in productos:
                cantidad = random.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0]
                con.execute(
                    "INSERT INTO ventas (fecha, ticket, producto_id, cantidad, metodo_pago) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (dia.isoformat(), ticket, pid, cantidad, metodo),
                )
        dia += timedelta(days=1)


def main():
    RUTA_DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(RUTA_DB)
    crear_tablas(con)
    con.executemany(
        "INSERT INTO productos (nombre, categoria, precio_compra, precio_venta) "
        "VALUES (?, ?, ?, ?)",
        PRODUCTOS,
    )
    generar_ventas(con, date(2026, 6, 1), date(2026, 11, 30))
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]
    con.close()
    print(f"Base de datos creada en {RUTA_DB} con {total} registros de venta.")


if __name__ == "__main__":
    main()