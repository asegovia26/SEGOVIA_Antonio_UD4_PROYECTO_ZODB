"""Servicios de aplicación que coordinan casos de uso, validaciones y transacciones."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Iterable, List, Optional

from app.excepciones import (
    AutorDuplicado,
    AutorNoEncontrado,
    DatosInvalidos,
    EjemplarDuplicado,
    EjemplarNoDisponible,
    EjemplarNoEncontrado,
    ISBNDuplicado,
    LibroInactivo,
    LibroNoEncontrado,
    PrestamoNoEncontrado,
    PrestamoSinEjemplares,
    PrestamoYaDevuelto,
    SocioDuplicado,
    SocioInactivo,
    SocioNoEncontrado,
)
from app.modelos import (
    ESTADO_DISPONIBLE,
    ESTADO_PRESTADO,
    Autor,
    Ejemplar,
    Libro,
    Prestamo,
    Socio,
    normalizar_texto,
)


@dataclass(frozen=True)
class ResumenAutor:
    id_autor: str
    nombre_completo: str
    total_libros: int


@dataclass(frozen=True)
class ResumenEjemplar:
    codigo: str
    isbn_libro: str
    titulo_libro: str
    estado: str


@dataclass(frozen=True)
class ResumenLibro:
    isbn: str
    titulo: str
    precio: float
    id_autor: str
    nombre_autor: str
    activo: bool
    ejemplares: List[ResumenEjemplar]


@dataclass(frozen=True)
class ResumenSocio:
    id_socio: str
    nombre: str
    activo: bool
    total_prestamos: int


@dataclass(frozen=True)
class ResumenPrestamo:
    id_prestamo: str
    id_socio: str
    nombre_socio: str
    codigos_ejemplares: List[str]
    fecha_prestamo: date
    fecha_limite: date
    fecha_devolucion: Optional[date]
    retrasado: bool


def _a_resumen_autor(autor: Autor) -> ResumenAutor:
    return ResumenAutor(
        id_autor=autor.id_autor,
        nombre_completo=autor.nombre_completo,
        total_libros=len(autor.libros),
    )


def _a_resumen_ejemplar(ejemplar: Ejemplar) -> ResumenEjemplar:
    return ResumenEjemplar(
        codigo=ejemplar.codigo,
        isbn_libro=ejemplar.libro.isbn,
        titulo_libro=ejemplar.libro.titulo,
        estado=ejemplar.estado,
    )


def _a_resumen_libro(libro: Libro) -> ResumenLibro:
    return ResumenLibro(
        isbn=libro.isbn,
        titulo=libro.titulo,
        precio=libro.precio,
        id_autor=libro.autor.id_autor,
        nombre_autor=libro.autor.nombre_completo,
        activo=bool(getattr(libro, "activo", True)),
        ejemplares=[_a_resumen_ejemplar(e) for e in libro.ejemplares],
    )


def _a_resumen_socio(socio: Socio) -> ResumenSocio:
    return ResumenSocio(
        id_socio=socio.id_socio,
        nombre=socio.nombre,
        activo=socio.activo,
        total_prestamos=len(socio.prestamos),
    )


def _a_resumen_prestamo(
    prestamo: Prestamo, fecha_referencia: Optional[date] = None
) -> ResumenPrestamo:
    return ResumenPrestamo(
        id_prestamo=prestamo.id_prestamo,
        id_socio=prestamo.socio.id_socio,
        nombre_socio=prestamo.socio.nombre,
        codigos_ejemplares=[e.codigo for e in prestamo.ejemplares],
        fecha_prestamo=prestamo.fecha_prestamo,
        fecha_limite=prestamo.fecha_limite,
        fecha_devolucion=prestamo.fecha_devolucion,
        retrasado=prestamo.esta_retrasado(fecha_referencia),
    )


class ServicioCatalogo:
    """Casos de uso para la gestión de autores, libros y ejemplares."""

    def __init__(self, fabrica_uow: Callable) -> None:
        self._fabrica_uow = fabrica_uow

    def crear_autor(
        self, nombre_completo: str, id_autor: Optional[str] = None
    ) -> ResumenAutor:
        with self._fabrica_uow() as uow:
            autor = Autor(nombre_completo=nombre_completo, id_autor=id_autor)
            if uow.autores.existe(autor.id_autor):
                raise AutorDuplicado(f"Ya existe un autor con identificador '{autor.id_autor}'.")
            uow.autores.guardar(autor)
            resumen = _a_resumen_autor(autor)
            uow.commit()
            return resumen

    def listar_autores(self) -> List[ResumenAutor]:
        with self._fabrica_uow() as uow:
            return [_a_resumen_autor(a) for a in uow.autores.listar()]

    def crear_libro(
        self, isbn: str, titulo: str, precio: float, id_autor: str
    ) -> ResumenLibro:
        with self._fabrica_uow() as uow:
            isbn_limpio = isbn.strip()
            if uow.libros.existe(isbn_limpio):
                raise ISBNDuplicado(f"Ya existe un libro registrado con el ISBN {isbn_limpio}.")
            autor = uow.autores.obtener(id_autor)
            if autor is None:
                raise AutorNoEncontrado(f"No se encontró el autor '{id_autor}'.")

            libro = Libro(isbn=isbn_limpio, titulo=titulo, precio=precio, autor=autor)
            uow.libros.guardar(libro)
            resumen = _a_resumen_libro(libro)
            uow.commit()
            return resumen

    def desactivar_libro(self, isbn: str) -> ResumenLibro:
        with self._fabrica_uow() as uow:
            libro = uow.libros.obtener(isbn)
            if libro is None:
                raise LibroNoEncontrado(f"No se encontró ningún libro con ISBN {isbn}.")
            libro.desactivar()
            resumen = _a_resumen_libro(libro)
            uow.commit()
            return resumen

    def anadir_ejemplar(self, isbn: str, codigo: str) -> ResumenEjemplar:
        with self._fabrica_uow() as uow:
            libro = uow.libros.obtener(isbn)
            if libro is None:
                raise LibroNoEncontrado(f"No se encontró ningún libro con ISBN {isbn}.")
            codigo_limpio = codigo.strip()
            if uow.ejemplares.existe(codigo_limpio):
                raise EjemplarDuplicado(f"Ya existe un ejemplar con código {codigo_limpio}.")

            ejemplar = Ejemplar(codigo=codigo_limpio, libro=libro, estado=ESTADO_DISPONIBLE)
            uow.ejemplares.guardar(ejemplar)
            resumen = _a_resumen_ejemplar(ejemplar)
            uow.commit()
            return resumen

    def listar_libros(self) -> List[ResumenLibro]:
        with self._fabrica_uow() as uow:
            return [_a_resumen_libro(libro) for libro in uow.libros.listar()]

    def buscar_libro_por_isbn(self, isbn: str) -> ResumenLibro:
        with self._fabrica_uow() as uow:
            libro = uow.libros.obtener(isbn)
            if libro is None:
                raise LibroNoEncontrado(f"No se encontró ningún libro con ISBN {isbn}.")
            return _a_resumen_libro(libro)

    def buscar_libros_por_titulo(self, titulo: str) -> List[ResumenLibro]:
        with self._fabrica_uow() as uow:
            return [_a_resumen_libro(libro) for libro in uow.libros.buscar_por_titulo(titulo)]

    def buscar_libros_por_autor(self, criterio_autor: str) -> List[ResumenLibro]:
        with self._fabrica_uow() as uow:
            clave = normalizar_texto(criterio_autor)
            libros = uow.libros.buscar_por_autor(clave)
            if libros:
                return [_a_resumen_libro(libro) for libro in libros]

            # Si no coincide por id exacto, busca autores cuyo nombre coincida
            autores = uow.autores.buscar_por_nombre(criterio_autor)
            resultados: List[ResumenLibro] = []
            vistos = set()
            for autor in autores:
                for libro in uow.libros.buscar_por_autor(autor.id_autor):
                    if libro.isbn not in vistos:
                        vistos.add(libro.isbn)
                        resultados.append(_a_resumen_libro(libro))
            return resultados

    def modificar_libro(
        self,
        isbn: str,
        nuevo_titulo: Optional[str] = None,
        nuevo_precio: Optional[float] = None,
        nuevo_id_autor: Optional[str] = None,
    ) -> ResumenLibro:
        with self._fabrica_uow() as uow:
            libro = uow.libros.obtener(isbn)
            if libro is None:
                raise LibroNoEncontrado(f"No se encontró ningún libro con ISBN {isbn}.")

            if nuevo_titulo is not None:
                titulo_anterior = libro.titulo
                libro.cambiar_titulo(nuevo_titulo)
                uow.libros.actualizar_indice_titulo(libro.isbn, titulo_anterior, libro.titulo)

            if nuevo_precio is not None:
                libro.cambiar_precio(nuevo_precio)

            if nuevo_id_autor is not None:
                nuevo_autor = uow.autores.obtener(nuevo_id_autor)
                if nuevo_autor is None:
                    raise AutorNoEncontrado(f"No se encontró el autor '{nuevo_id_autor}'.")
                id_autor_anterior = libro.autor.id_autor
                libro.cambiar_autor(nuevo_autor)
                uow.libros.actualizar_indice_autor(
                    libro.isbn, id_autor_anterior, nuevo_autor.id_autor
                )

            resumen = _a_resumen_libro(libro)
            uow.commit()
            return resumen

    def desactivar_libro(self, isbn: str) -> ResumenLibro:
        with self._fabrica_uow() as uow:
            libro = uow.libros.obtener(isbn)
            if libro is None:
                raise LibroNoEncontrado(f"No se encontró ningún libro con ISBN {isbn}.")
            libro.desactivar()
            resumen = _a_resumen_libro(libro)
            uow.commit()
            return resumen


class ServicioSocios:
    """Casos de uso para la gestión de socios de la biblioteca."""

    def __init__(self, fabrica_uow: Callable) -> None:
        self._fabrica_uow = fabrica_uow

    def crear_socio(self, id_socio: str, nombre: str) -> ResumenSocio:
        with self._fabrica_uow() as uow:
            id_limpio = id_socio.strip()
            if uow.socios.existe(id_limpio):
                raise SocioDuplicado(f"Ya existe un socio con identificador {id_limpio}.")
            socio = Socio(id_socio=id_limpio, nombre=nombre, activo=True)
            uow.socios.guardar(socio)
            resumen = _a_resumen_socio(socio)
            uow.commit()
            return resumen

    def buscar_socios(self, criterio: str) -> List[ResumenSocio]:
        with self._fabrica_uow() as uow:
            return [_a_resumen_socio(s) for s in uow.socios.buscar(criterio)]

    def listar_socios(self) -> List[ResumenSocio]:
        with self._fabrica_uow() as uow:
            return [_a_resumen_socio(s) for s in uow.socios.listar()]

    def cambiar_estado_socio(self, id_socio: str, activo: bool) -> ResumenSocio:
        with self._fabrica_uow() as uow:
            socio = uow.socios.obtener(id_socio)
            if socio is None:
                raise SocioNoEncontrado(f"No se encontró ningún socio con identificador {id_socio}.")
            if activo:
                socio.activar()
            else:
                socio.desactivar()
            resumen = _a_resumen_socio(socio)
            uow.commit()
            return resumen


class ServicioPrestamos:
    """Casos de uso para el registro, devolución y consulta de préstamos."""

    def __init__(self, fabrica_uow: Callable) -> None:
        self._fabrica_uow = fabrica_uow

    def registrar_prestamo(
        self,
        id_socio: str,
        codigos_ejemplares: Iterable[str],
        dias_plazo: int = 14,
        fecha_prestamo: Optional[date] = None,
    ) -> ResumenPrestamo:
        if dias_plazo <= 0:
            raise DatosInvalidos("El plazo del préstamo debe ser de al menos 1 día.")

        codigos = [c.strip() for c in codigos_ejemplares if c and c.strip()]
        if not codigos:
            raise PrestamoSinEjemplares("Debe indicar al menos un código de ejemplar.")
        if len(set(codigos)) != len(codigos):
            raise DatosInvalidos("No se puede repetir el mismo ejemplar en un préstamo.")

        with self._fabrica_uow() as uow:
            socio = uow.socios.obtener(id_socio)
            if socio is None:
                raise SocioNoEncontrado(f"No se encontró ningún socio con identificador {id_socio}.")
            if not socio.activo:
                raise SocioInactivo(
                    f"No se puede realizar el préstamo porque el socio {socio.id_socio} está inactivo."
                )

            ejemplares: List[Ejemplar] = []
            for codigo in codigos:
                ejemplar = uow.ejemplares.obtener(codigo)
                if ejemplar is None:
                    raise EjemplarNoEncontrado(f"No se encontró el ejemplar {codigo}.")
                if not getattr(ejemplar.libro, "activo", True):
                    raise LibroInactivo(
                        f"No se puede prestar el ejemplar {ejemplar.codigo} porque el libro "
                        f"'{ejemplar.libro.titulo}' está desactivado."
                    )
                if not ejemplar.esta_disponible():
                    raise EjemplarNoDisponible(
                        f"No se puede realizar el préstamo porque el ejemplar {ejemplar.codigo} no está disponible."
                    )
                ejemplares.append(ejemplar)

            # Todas las validaciones superadas: actualizamos estado, índices y creamos el préstamo
            for ejemplar in ejemplares:
                ejemplar.marcar_prestado()
                uow.ejemplares.actualizar_indice_estado(
                    ejemplar.codigo, ESTADO_DISPONIBLE, ESTADO_PRESTADO
                )

            inicio = fecha_prestamo if fecha_prestamo is not None else date.today()
            limite = inicio + timedelta(days=dias_plazo)
            id_prestamo = uow.prestamos.generar_siguiente_id()

            prestamo = Prestamo(
                id_prestamo=id_prestamo,
                socio=socio,
                ejemplares=ejemplares,
                fecha_prestamo=inicio,
                fecha_limite=limite,
            )
            uow.prestamos.guardar(prestamo)
            resumen = _a_resumen_prestamo(prestamo, fecha_referencia=inicio)
            uow.commit()
            return resumen

    def registrar_devolucion(
        self, id_prestamo: str, fecha_devolucion: Optional[date] = None
    ) -> ResumenPrestamo:
        with self._fabrica_uow() as uow:
            prestamo = uow.prestamos.obtener(id_prestamo)
            if prestamo is None:
                raise PrestamoNoEncontrado(f"No se encontró el préstamo {id_prestamo}.")
            if not prestamo.esta_abierto():
                raise PrestamoYaDevuelto(
                    f"El préstamo {prestamo.id_prestamo} ya fue devuelto el {prestamo.fecha_devolucion}."
                )

            prestamo.registrar_devolucion(fecha_devolucion)
            for ejemplar in prestamo.ejemplares:
                uow.ejemplares.actualizar_indice_estado(
                    ejemplar.codigo, ESTADO_PRESTADO, ESTADO_DISPONIBLE
                )
            uow.prestamos.marcar_cerrado_en_indice(prestamo)
            resumen = _a_resumen_prestamo(prestamo)
            uow.commit()
            return resumen

    def listar_prestamos_abiertos(
        self, fecha_referencia: Optional[date] = None
    ) -> List[ResumenPrestamo]:
        with self._fabrica_uow() as uow:
            return [
                _a_resumen_prestamo(p, fecha_referencia=fecha_referencia)
                for p in uow.prestamos.listar_abiertos()
            ]

    def listar_prestamos_retrasados(
        self, fecha_referencia: Optional[date] = None
    ) -> List[ResumenPrestamo]:
        with self._fabrica_uow() as uow:
            return [
                _a_resumen_prestamo(p, fecha_referencia=fecha_referencia)
                for p in uow.prestamos.listar_abiertos()
                if p.esta_retrasado(fecha_referencia)
            ]
