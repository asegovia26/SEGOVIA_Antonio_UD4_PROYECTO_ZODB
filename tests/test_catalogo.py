"""Pruebas unitarias del servicio de catálogo utilizando repositorios falsos y FakeUoW."""

import pytest

from app.excepciones import ISBNDuplicado, PrecioInvalido
from app.servicios import ServicioCatalogo
from tests.fakes import crear_fabrica_fake_uow


def test_rechaza_precio_invalido():
    fabrica, _ = crear_fabrica_fake_uow()
    catalogo = ServicioCatalogo(fabrica)
    catalogo.crear_autor("Miguel de Cervantes", "cervantes")

    with pytest.raises(PrecioInvalido):
        catalogo.crear_libro("978-84-376-0494-7", "Don Quijote", 0, "cervantes")

    with pytest.raises(PrecioInvalido):
        catalogo.crear_libro("978-84-376-0494-8", "Novelas ejemplares", -12.5, "cervantes")


def test_rechaza_isbn_duplicado():
    fabrica, _ = crear_fabrica_fake_uow()
    catalogo = ServicioCatalogo(fabrica)
    catalogo.crear_autor("Miguel de Cervantes", "cervantes")

    catalogo.crear_libro("978-84-376-0494-7", "Don Quijote", 24.90, "cervantes")

    with pytest.raises(ISBNDuplicado):
        catalogo.crear_libro("978-84-376-0494-7", "Otra edición", 19.90, "cervantes")


def test_modificar_libro_actualiza_relacion_bidireccional_e_indices():
    fabrica, almacen = crear_fabrica_fake_uow()
    catalogo = ServicioCatalogo(fabrica)
    catalogo.crear_autor("Autor Uno", "autor1")
    catalogo.crear_autor("Autor Dos", "autor2")
    catalogo.crear_libro("ISBN-100", "Título Inicial", 15.0, "autor1")

    actualizado = catalogo.modificar_libro(
        "ISBN-100",
        nuevo_titulo="Título Renovado",
        nuevo_precio=22.5,
        nuevo_id_autor="autor2",
    )

    assert actualizado.titulo == "Título Renovado"
    assert actualizado.precio == 22.5
    assert actualizado.id_autor == "autor2"

    # Comprueba relación bidireccional en los objetos Autor
    assert len(almacen.autores["autor1"].libros) == 0
    assert len(almacen.autores["autor2"].libros) == 1
    assert almacen.autores["autor2"].libros[0].isbn == "ISBN-100"

    # Comprueba que las claves antiguas desaparecen de los índices secundarios
    assert "título inicial" not in almacen.idx_titulo
    assert "título renovado" in almacen.idx_titulo
    assert "autor1" not in almacen.idx_autor
    assert "ISBN-100" in almacen.idx_autor["autor2"]


def test_desactivar_libro():
    fabrica, _ = crear_fabrica_fake_uow()
    catalogo = ServicioCatalogo(fabrica)
    catalogo.crear_autor("Miguel de Cervantes", "cervantes")
    creado = catalogo.crear_libro("ISBN-200", "La Galatea", 14.0, "cervantes")
    assert creado.activo is True

    desactivado = catalogo.desactivar_libro("ISBN-200")
    assert desactivado.activo is False

