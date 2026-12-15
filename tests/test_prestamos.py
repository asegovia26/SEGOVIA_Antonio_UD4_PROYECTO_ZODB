"""Pruebas unitarias del servicio de préstamos utilizando repositorios falsos y FakeUoW."""

from datetime import date

import pytest

from app.excepciones import (
    EjemplarNoDisponible,
    PrestamoYaDevuelto,
    SocioInactivo,
)
from app.modelos import ESTADO_DISPONIBLE, ESTADO_PRESTADO
from app.servicios import ServicioCatalogo, ServicioPrestamos, ServicioSocios
from tests.fakes import crear_fabrica_fake_uow


def _preparar_escenario():
    fabrica, almacen = crear_fabrica_fake_uow()
    catalogo = ServicioCatalogo(fabrica)
    socios = ServicioSocios(fabrica)
    prestamos = ServicioPrestamos(fabrica)

    catalogo.crear_autor("Gabriel García Márquez", "ggm")
    catalogo.crear_libro("978-0-06-088328-7", "Cien años de soledad", 19.95, "ggm")
    catalogo.anadir_ejemplar("978-0-06-088328-7", "E-01")
    catalogo.anadir_ejemplar("978-0-06-088328-7", "E-02")
    socios.crear_socio("S-01", "Antonio Segovia")
    socios.crear_socio("S-02", "Lucía Pérez")
    socios.cambiar_estado_socio("S-02", activo=False)

    return catalogo, socios, prestamos, almacen


def test_rechaza_prestamo_a_socio_inactivo():
    _, _, prestamos, _ = _preparar_escenario()

    with pytest.raises(SocioInactivo):
        prestamos.registrar_prestamo("S-02", ["E-01"])


def test_rechaza_ejemplar_no_disponible():
    _, _, prestamos, _ = _preparar_escenario()
    prestamos.registrar_prestamo("S-01", ["E-01"])

    with pytest.raises(EjemplarNoDisponible):
        prestamos.registrar_prestamo("S-01", ["E-01"])


def test_registra_prestamo_correctamente():
    _, _, prestamos, almacen = _preparar_escenario()
    fecha_inicio = date(2026, 12, 1)

    resumen = prestamos.registrar_prestamo(
        "S-01", ["E-01", "E-02"], dias_plazo=10, fecha_prestamo=fecha_inicio
    )

    assert resumen.id_prestamo == "P-0001"
    assert resumen.id_socio == "S-01"
    assert resumen.codigos_ejemplares == ["E-01", "E-02"]
    assert resumen.fecha_limite == date(2026, 12, 11)
    assert resumen.fecha_devolucion is None
    assert almacen.ejemplares["E-01"].estado == ESTADO_PRESTADO
    assert almacen.ejemplares["E-02"].estado == ESTADO_PRESTADO
    assert len(prestamos.listar_prestamos_abiertos(fecha_referencia=date(2026, 12, 5))) == 1
    assert len(prestamos.listar_prestamos_retrasados(fecha_referencia=date(2026, 12, 15))) == 1


def test_registra_devolucion_correctamente():
    _, _, prestamos, almacen = _preparar_escenario()
    creado = prestamos.registrar_prestamo("S-01", ["E-01"], fecha_prestamo=date(2026, 12, 1))

    devuelto = prestamos.registrar_devolucion(
        creado.id_prestamo, fecha_devolucion=date(2026, 12, 6)
    )

    assert devuelto.fecha_devolucion == date(2026, 12, 6)
    assert almacen.ejemplares["E-01"].estado == ESTADO_DISPONIBLE
    assert len(prestamos.listar_prestamos_abiertos()) == 0

    with pytest.raises(PrestamoYaDevuelto):
        prestamos.registrar_devolucion(creado.id_prestamo)
