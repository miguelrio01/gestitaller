import pytest

from errores import Conflicto, DatosInvalidos
from models import Cliente, Vehiculo
from validators import normalizar_matricula, validar_dni


@pytest.mark.parametrize("dni", ["12345678Z", "12345678-z", "X1234567L"])
def test_dni_validos(dni):
    assert validar_dni(dni)


@pytest.mark.parametrize("dni", ["12345678A", "1234567Z", "ABCDEFGHZ", 12345678])
def test_dni_invalidos(dni):
    with pytest.raises(DatosInvalidos):
        validar_dni(dni)


@pytest.mark.parametrize("entrada,esperada", [("1234 BCD", "1234BCD"), ("1234-bcd", "1234BCD")])
def test_matricula_se_normaliza(entrada, esperada):
    assert normalizar_matricula(entrada) == esperada


@pytest.mark.parametrize("matricula", ["1234ABC", "123BCD", "M-1234-AB", "1234BCDF"])
def test_matricula_invalida(matricula):
    with pytest.raises(DatosInvalidos):
        normalizar_matricula(matricula)


def _vehiculo(**kw):
    datos = {"matricula": "1234BCD", "marca": "Seat", "modelo": "Ibiza", "anio": 2018, "kilometraje": 1000}
    datos.update(kw)
    return Vehiculo(**datos)


def test_km_no_retrocede():
    v = _vehiculo()
    v.actualizar_km(1500)
    assert v.kilometraje == 1500
    with pytest.raises(DatosInvalidos):
        v.actualizar_km(100)


def test_km_negativo_y_anio_futuro():
    with pytest.raises(DatosInvalidos):
        _vehiculo(kilometraje=-5)
    with pytest.raises(DatosInvalidos):
        _vehiculo(anio=2999)


def test_cliente_agrega_vehiculos_y_no_expone_lista():
    c = Cliente("Marta Pérez", "12345678Z", "600123456", "marta@correo.es", id=7)
    v = _vehiculo()
    c.agregar_vehiculo(v)
    assert v.id_cliente == 7
    c.listar_vehiculos().clear()  # modificar la copia no afecta al cliente
    assert len(c.listar_vehiculos()) == 1
    with pytest.raises(Conflicto):
        c.agregar_vehiculo(_vehiculo())


def test_cambio_de_propietario():
    v = _vehiculo(id_cliente=1)
    v.cambiar_propietario(2)
    assert v.id_cliente == 2
