"""Pruebas unitarias del dominio: calcular_total(), cambiar_estado(), stock (RNF-10)."""

import pytest

from errores import Conflicto, DatosInvalidos
from models import EstadoOrden, LineaManoObra, LineaOrden, LineaPieza, OrdenReparacion, Pieza


def orden_con_mecanico() -> OrdenReparacion:
    o = OrdenReparacion("1234BCD", "Ruido al frenar")
    o.asignar_mecanico(7)
    return o


# ---- LineaOrden y polimorfismo ------------------------------------------------
def test_linea_orden_es_abstracta():
    with pytest.raises(TypeError):
        LineaOrden("algo", 1)


def test_subtotales_polimorficos():
    mano = LineaManoObra("Cambio pastillas", 1.5, 40)
    pieza = LineaPieza("PF-001", "Pastillas de freno", 2, 35.5)
    assert mano.calcular_subtotal() == 60.0
    assert pieza.calcular_subtotal() == 71.0


@pytest.mark.parametrize("horas", [0, -1, "2"])
def test_mano_obra_horas_invalidas(horas):
    with pytest.raises(DatosInvalidos):
        LineaManoObra("Trabajo", horas, 40)


def test_pieza_cantidad_debe_ser_entera_positiva():
    with pytest.raises(DatosInvalidos):
        LineaPieza("PF-001", "Pastillas", 1.5, 10)
    with pytest.raises(DatosInvalidos):
        LineaPieza("PF-001", "Pastillas", 0, 10)


# ---- calcular_total ---------------------------------------------------------------
def test_calcular_total_suma_lineas_mas_iva():
    o = orden_con_mecanico()
    o.agregar_linea(LineaManoObra("Diagnóstico", 1, 40))           # 40
    o.agregar_linea(LineaManoObra("Reparación", 2.5, 40))          # 100
    o.agregar_linea(LineaPieza("PF-001", "Pastillas", 2, 35.5))    # 71
    assert o.calcular_subtotal() == 211.0
    assert o.calcular_iva() == 44.31
    assert o.calcular_total() == 255.31


def test_total_de_orden_vacia_es_cero():
    assert OrdenReparacion("1234BCD", "Revisión").calcular_total() == 0


def test_redondeo_a_centimos():
    o = orden_con_mecanico()
    o.agregar_linea(LineaManoObra("Ajuste", 0.33, 33.33))  # 10.9989 -> 11.00
    assert o.calcular_subtotal() == 11.0
    assert o.calcular_total() == 13.31


# ---- cambiar_estado ---------------------------------------------------------------
def test_flujo_completo_de_estados():
    o = orden_con_mecanico()
    o.cambiar_estado(EstadoOrden.EN_DIAGNOSTICO)
    o.cambiar_estado("EN_REPARACION")
    o.agregar_linea(LineaManoObra("Trabajo", 1, 40))
    o.cambiar_estado(EstadoOrden.FINALIZADA)
    assert o.fecha_salida is None
    o.cambiar_estado(EstadoOrden.ENTREGADA)
    assert o.estado is EstadoOrden.ENTREGADA
    assert o.fecha_salida is not None


@pytest.mark.parametrize("destino", ["EN_REPARACION", "FINALIZADA", "ENTREGADA", "RECIBIDA"])
def test_no_se_puede_saltar_estados(destino):
    o = orden_con_mecanico()
    with pytest.raises(Conflicto):
        o.cambiar_estado(destino)


def test_estado_inexistente():
    with pytest.raises(DatosInvalidos):
        orden_con_mecanico().cambiar_estado("PERDIDA")


def test_no_empieza_sin_mecanico():
    with pytest.raises(Conflicto):
        OrdenReparacion("1234BCD", "Ruido").cambiar_estado("EN_DIAGNOSTICO")


def test_no_se_finaliza_sin_lineas():
    o = orden_con_mecanico()
    o.cambiar_estado("EN_DIAGNOSTICO")
    o.cambiar_estado("EN_REPARACION")
    with pytest.raises(Conflicto):
        o.cambiar_estado("FINALIZADA")


def test_vuelta_a_diagnostico_permitida():
    o = orden_con_mecanico()
    o.cambiar_estado("EN_DIAGNOSTICO")
    o.cambiar_estado("EN_REPARACION")
    o.cambiar_estado("EN_DIAGNOSTICO")
    assert o.estado is EstadoOrden.EN_DIAGNOSTICO


def test_no_se_anaden_lineas_a_orden_finalizada():
    o = orden_con_mecanico()
    o.cambiar_estado("EN_DIAGNOSTICO")
    o.cambiar_estado("EN_REPARACION")
    o.agregar_linea(LineaManoObra("Trabajo", 1, 40))
    o.cambiar_estado("FINALIZADA")
    with pytest.raises(Conflicto):
        o.agregar_linea(LineaManoObra("Otro", 1, 40))


def test_lineas_encapsuladas():
    o = orden_con_mecanico()
    o.lineas.append(LineaManoObra("Colada", 1, 40))  # modifica una copia
    assert o.lineas == []


# ---- Pieza ----------------------------------------------------------------------
def test_stock_de_pieza():
    p = Pieza("pf-001", "Pastillas de freno", 35.5, 3)
    assert p.referencia == "PF-001"
    assert p.hay_stock(3) and not p.hay_stock(4)
    p.descontar_stock(2)
    assert p.stock == 1
    with pytest.raises(Conflicto):
        p.descontar_stock(2)
    assert p.stock == 1  # no cambia si se rechaza


def test_pieza_precio_invalido():
    with pytest.raises(DatosInvalidos):
        Pieza("PF-001", "Pastillas", 0, 1)
