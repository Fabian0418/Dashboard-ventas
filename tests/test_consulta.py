import pandas as pd
import pytest

import consultas as q
import generar_datos


@pytest.fixture
def ventas():
    """Datos pequeños con resultados fáciles de calcular a mano."""
    return pd.DataFrame(
        {
            "fecha": ["2026-06-01", "2026-06-01", "2026-06-01", "2026-06-05"],  # lunes, lunes, lunes, viernes
            "ticket": [1, 1, 2, 3],
            "metodo_pago": ["Efectivo", "Efectivo", "Yape", "Yape"],
            "cantidad": [2, 1, 1, 7],
            "nombre": ["Arroz", "Inca Kola", "Arroz", "Inca Kola"],
            "categoria": ["Abarrotes", "Bebidas", "Abarrotes", "Bebidas"],
            "ingreso": [10.0, 6.0, 5.0, 42.0],
            "utilidad": [2.0, 1.0, 1.0, 7.0],
        }
    )


def test_kpis(ventas):
    k = q.kpis(ventas)
    assert k["ingreso"] == 63
    assert k["utilidad"] == 11
    assert k["tickets"] == 3
    assert k["ticket_promedio"] == 21


def test_kpis_sin_datos_no_divide_por_cero(ventas):
    k = q.kpis(ventas.iloc[0:0])
    assert k["ticket_promedio"] == 0


def test_top_productos_ordenado(ventas):
    top = q.top_productos(ventas)
    assert list(top["nombre"]) == ["Inca Kola", "Arroz"]
    assert top.iloc[0]["unidades"] == 8


def test_margen_por_categoria(ventas):
    m = q.margen_por_categoria(ventas).set_index("categoria")["margen"]
    assert m["Abarrotes"] == pytest.approx(20.0)
    assert m["Bebidas"] == pytest.approx(16.667, abs=0.01)


def test_ventas_por_dia_semana(ventas):
    r = q.ventas_por_dia_semana(ventas)
    assert list(r["dia_semana"]) == ["Lunes", "Viernes"]
    assert list(r["ingreso"]) == [21.0, 42.0]


def test_analisis_abc_clasifica_en_a_b_c():
    df = pd.DataFrame({"nombre": ["X", "Y", "Z"], "ingreso": [80.0, 15.0, 5.0]})
    abc = q.analisis_abc(df)
    assert list(abc["clase"]) == ["A", "B", "C"]
    assert abc["acumulado"].iloc[-1] == pytest.approx(100.0)


def test_hallazgos_fin_de_semana(ventas):
    textos = q.hallazgos(ventas)
    assert any("100% más" in t for t in textos)


def test_base_de_datos_generada(tmp_path, monkeypatch):
    ruta = tmp_path / "prueba.db"
    monkeypatch.setattr(generar_datos, "RUTA_DB", ruta)
    monkeypatch.setattr(q, "RUTA_DB", ruta)
    generar_datos.main()

    desde, hasta = q.rango_de_fechas()
    assert (desde, hasta) == ("2026-06-01", "2026-11-30")
    df = q.detalle(desde, hasta, q.categorias())
    assert not df.empty
    assert (df["utilidad"] > 0).all()