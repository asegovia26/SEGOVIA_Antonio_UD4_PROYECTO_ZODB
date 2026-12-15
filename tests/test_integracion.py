"""Pruebas de integración sobre FileStorage temporal con ZODB."""

from datetime import date, timedelta

import pytest

from app.modelos import (
    ESTADO_DISPONIBLE,
    ESTADO_PRESTADO,
    Autor,
    Ejemplar,
    Libro,
    Prestamo,
    Socio,
)
from app.servicios import ServicioCatalogo, ServicioPrestamos, ServicioSocios
from app.unidad_trabajo import ZODBUoW, crear_fabrica_uow
from migraciones.copia_restauracion import crear_copia_seguridad, restaurar_y_verificar
from migraciones.migrar_v2 import migrar_v2


@pytest.fixture
def uow_real(tmp_path):
    ruta = tmp_path / "prueba.fs"
    uow = ZODBUoW(str(ruta))

    yield uow

    uow.close()


def test_guardar_y_recuperar_despues_de_reabrir(tmp_path):
    ruta = tmp_path / "catalogo.fs"

    uow1 = ZODBUoW(str(ruta))
    try:
        autor = Autor("Isabel Allende", "allende")
        uow1.autores.guardar(autor)
        libro = Libro("978-84-01-33720-8", "La casa de los espíritus", 21.50, autor)
        uow1.libros.guardar(libro)
        uow1.commit()
    finally:
        uow1.close()

    # Reapertura en una nueva conexión y nuevo FileStorage
    uow2 = ZODBUoW(str(ruta))
    try:
        recuperado = uow2.libros.obtener("978-84-01-33720-8")
        assert recuperado is not None
        assert recuperado.titulo == "La casa de los espíritus"
        assert recuperado.autor.nombre_completo == "Isabel Allende"
        assert len(recuperado.autor.libros) == 1
    finally:
        uow2.close()


def test_persistencia_prestamo_tras_cerrar_y_reabrir(tmp_path):
    """Prueba obligatoria de persistencia: cerrar y reabrir el mismo FileStorage."""
    ruta = tmp_path / "persistencia_prestamo.fs"

    # 1. Abrir la base de datos y crear el préstamo
    uow1 = ZODBUoW(str(ruta))
    try:
        autor = Autor("Carlos Ruiz Zafón", "zafon")
        uow1.autores.guardar(autor)
        libro = Libro("978-84-08-04364-5", "La sombra del viento", 22.90, autor)
        uow1.libros.guardar(libro)
        ejemplar = Ejemplar("E-01", libro)
        uow1.ejemplares.guardar(ejemplar)
        socio = Socio("S-01", "Antonio Segovia")
        uow1.socios.guardar(socio)

        # 2. Crear un préstamo y marcar el ejemplar como PRESTADO
        ejemplar.marcar_prestado()
        uow1.ejemplares.actualizar_indice_estado("E-01", ESTADO_DISPONIBLE, ESTADO_PRESTADO)
        hoy = date(2026, 12, 15)
        prestamo = Prestamo("P-0001", socio, [ejemplar], hoy, hoy + timedelta(days=14))
        uow1.prestamos.guardar(prestamo)

        # 3. Ejecutar commit()
        uow1.commit()
    finally:
        # 4. Cerrar la conexión y el almacenamiento
        uow1.close()

    # 5. Volver a abrir el mismo archivo
    uow2 = ZODBUoW(str(ruta))
    try:
        # 6. Recuperar el préstamo
        prestamo_recuperado = uow2.prestamos.obtener("P-0001")
        assert prestamo_recuperado is not None
        assert prestamo_recuperado.esta_abierto() is True
        assert prestamo_recuperado.socio.nombre == "Antonio Segovia"

        # 7. Comprobar que el ejemplar continúa en estado PRESTADO
        ejemplar_recuperado = uow2.ejemplares.obtener("E-01")
        assert ejemplar_recuperado is not None
        assert ejemplar_recuperado.estado == ESTADO_PRESTADO
        assert prestamo_recuperado.ejemplares[0].estado == ESTADO_PRESTADO
    finally:
        uow2.close()


def test_actualizar_indice_y_eliminar_clave_anterior(tmp_path):
    ruta = tmp_path / "indices.fs"
    fabrica = crear_fabrica_uow(str(ruta))
    catalogo = ServicioCatalogo(fabrica)

    catalogo.crear_autor("Julio Cortázar", "cortazar")
    catalogo.crear_libro("978-84-376-0457-2", "Rayuela Original", 18.0, "cortazar")
    catalogo.modificar_libro("978-84-376-0457-2", nuevo_titulo="Rayuela Edición Definitiva")

    with ZODBUoW(str(ruta)) as uow:
        idx_titulo = uow.root["idx_libros_por_titulo"]
        assert "rayuela original" not in idx_titulo
        assert "rayuela edición definitiva" in idx_titulo
        assert "978-84-376-0457-2" in idx_titulo["rayuela edición definitiva"]


def test_abort_evita_cambios_parciales(uow_real):
    ruta = uow_real.ruta_bd

    # Preparar estado inicial confirmado
    autor = Autor("Jorge Luis Borges", "borges")
    uow_real.autores.guardar(autor)
    libro = Libro("978-84-206-3312-1", "Ficciones", 16.50, autor)
    uow_real.libros.guardar(libro)
    ejemplar = Ejemplar("E-10", libro)
    uow_real.ejemplares.guardar(ejemplar)
    uow_real.commit()

    # Provocar un error en mitad de una operación sin commit
    with pytest.raises(RuntimeError, match="Fallo simulado"):
        ejemplar.marcar_prestado()
        uow_real.ejemplares.actualizar_indice_estado("E-10", ESTADO_DISPONIBLE, ESTADO_PRESTADO)
        libro.cambiar_titulo("Título Corrupto Que No Debe Guardarse")
        raise RuntimeError("Fallo simulado antes del commit")

    uow_real.abort()
    uow_real.close()

    # Reabrir y verificar que no quedó ningún cambio parcial
    with ZODBUoW(ruta) as uow_verificacion:
        ej = uow_verificacion.ejemplares.obtener("E-10")
        lib = uow_verificacion.libros.obtener("978-84-206-3312-1")
        assert ej.estado == ESTADO_DISPONIBLE
        assert lib.titulo == "Ficciones"


def test_registrar_y_devolver_prestamo_en_bd_temporal(tmp_path):
    ruta = tmp_path / "ciclo_prestamo.fs"
    fabrica = crear_fabrica_uow(str(ruta))
    catalogo = ServicioCatalogo(fabrica)
    socios = ServicioSocios(fabrica)
    prestamos = ServicioPrestamos(fabrica)

    catalogo.crear_autor("Arturo Pérez-Reverte", "reverte")
    catalogo.crear_libro("978-84-204-7183-9", "El capitán Alatriste", 17.95, "reverte")
    catalogo.anadir_ejemplar("978-84-204-7183-9", "E-20")
    socios.crear_socio("S-20", "Antonio Segovia")

    prestamo = prestamos.registrar_prestamo("S-20", ["E-20"], fecha_prestamo=date(2026, 12, 1))
    assert len(prestamos.listar_prestamos_abiertos()) == 1

    devuelto = prestamos.registrar_devolucion(
        prestamo.id_prestamo, fecha_devolucion=date(2026, 12, 4)
    )
    assert devuelto.fecha_devolucion == date(2026, 12, 4)
    assert len(prestamos.listar_prestamos_abiertos()) == 0

    with ZODBUoW(str(ruta)) as uow:
        ej = uow.ejemplares.obtener("E-20")
        assert ej.estado == ESTADO_DISPONIBLE
        assert "E-20" in uow.root["idx_ejemplares_por_estado"][ESTADO_DISPONIBLE]


def test_migracion_v2_sobre_objetos_antiguos(tmp_path):
    ruta_v1 = tmp_path / "biblioteca_v1.fs"
    ruta_v2 = tmp_path / "biblioteca_v2.fs"

    # Crear dos libros y simular que fueron almacenados antes de existir `activo`
    with ZODBUoW(str(ruta_v1)) as uow:
        autor = Autor("Benito Pérez Galdós", "galdos")
        uow.autores.guardar(autor)

        libro1 = Libro("ISBN-V1-1", "Fortunata y Jacinta", 20.0, autor)
        libro2 = Libro("ISBN-V1-2", "Misericordia", 15.0, autor)
        del libro1.__dict__["activo"]
        libro1._p_changed = True
        del libro2.__dict__["activo"]
        libro2._p_changed = True

        uow.libros.guardar(libro1)
        uow.libros.guardar(libro2)
        uow.root["schema_version"] = 1
        uow.commit()

    # Ejecutar la migración sobre una copia
    resultado = migrar_v2(str(ruta_v1), str(ruta_v2))
    assert resultado["total_libros"] == 2
    assert resultado["actualizados"] == 2
    assert resultado["schema_version"] == 2

    # Comprobar persistencia tras abrir la BD migrada
    with ZODBUoW(str(ruta_v2)) as uow_migrada:
        assert uow_migrada.root["schema_version"] == 2
        l1 = uow_migrada.libros.obtener("ISBN-V1-1")
        l2 = uow_migrada.libros.obtener("ISBN-V1-2")
        assert hasattr(l1, "activo") and l1.activo is True
        assert hasattr(l2, "activo") and l2.activo is True

    # Verificar idempotencia: volver a ejecutar no modifica libros ya migrados
    resultado_rep = migrar_v2(str(ruta_v2), str(ruta_v2))
    assert resultado_rep["actualizados"] == 0


def test_copia_seguridad_y_restauracion(tmp_path):
    ruta_original = tmp_path / "biblioteca.fs"
    fabrica = crear_fabrica_uow(str(ruta_original))
    catalogo = ServicioCatalogo(fabrica)
    socios = ServicioSocios(fabrica)
    prestamos = ServicioPrestamos(fabrica)

    catalogo.crear_autor("Miguel de Cervantes", "cervantes")
    catalogo.crear_libro("978-84-376-0494-7", "Don Quijote", 24.90, "cervantes")
    catalogo.anadir_ejemplar("978-84-376-0494-7", "E-01")
    socios.crear_socio("S-01", "Antonio Segovia")
    prestamos.registrar_prestamo("S-01", ["E-01"], fecha_prestamo=date(2026, 12, 15))

    ruta_copia = crear_copia_seguridad(
        str(ruta_original),
        str(tmp_path / "backups"),
        version="v2",
        fecha=date(2026, 12, 15),
    )
    assert ruta_copia.name == "biblioteca_v2_2026-12-15.fs"

    ruta_restaurada = tmp_path / "restaurada" / "biblioteca_restaurada.fs"
    resumen = restaurar_y_verificar(str(ruta_copia), str(ruta_restaurada))
    assert resumen["autores"] == 1
    assert resumen["libros"] == 1
    assert resumen["ejemplares"] == 1
    assert resumen["socios"] == 1
    assert resumen["prestamos_abiertos"] == 1


