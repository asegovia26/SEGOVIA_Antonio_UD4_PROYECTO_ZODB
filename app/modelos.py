"""Entidades persistentes del dominio de la biblioteca.

Todas las entidades heredan de persistent.Persistent y utilizan colecciones
persistentes (PersistentList) para garantizar el seguimiento automático de
cambios por parte de ZODB.
"""

from __future__ import annotations

from datetime import date
from typing import Iterable, Optional

from persistent import Persistent
from persistent.list import PersistentList

from app.excepciones import (
    DatosInvalidos,
    EjemplarNoDisponible,
    PrecioInvalido,
    PrestamoSinEjemplares,
    PrestamoYaDevuelto,
)

ESTADO_DISPONIBLE = "DISPONIBLE"
ESTADO_PRESTADO = "PRESTADO"


def normalizar_texto(texto: str) -> str:
    """Normaliza una cadena eliminando espacios sobrantes y pasando a minúsculas."""
    if not isinstance(texto, str):
        raise DatosInvalidos("El valor proporcionado debe ser una cadena de texto.")
    return " ".join(texto.strip().lower().split())


class Autor(Persistent):
    """Representa un autor y su colección de libros asociados."""

    def __init__(self, nombre_completo: str, id_autor: Optional[str] = None) -> None:
        if not nombre_completo or not nombre_completo.strip():
            raise DatosInvalidos("El nombre completo del autor no puede estar vacío.")
        self.nombre_completo: str = " ".join(nombre_completo.strip().split())
        self.id_autor: str = normalizar_texto(id_autor if id_autor else self.nombre_completo)
        if not self.id_autor:
            raise DatosInvalidos("El identificador del autor no puede estar vacío.")
        self.libros: PersistentList = PersistentList()

    def agregar_libro(self, libro: Libro) -> None:
        """Añade un libro a la colección del autor si no estaba ya asociado."""
        if libro not in self.libros:
            self.libros.append(libro)

    def quitar_libro(self, libro: Libro) -> None:
        """Retira un libro de la colección del autor si está presente."""
        if libro in self.libros:
            self.libros.remove(libro)

    def __repr__(self) -> str:
        return f"Autor(id_autor={self.id_autor!r}, nombre_completo={self.nombre_completo!r})"


class Libro(Persistent):
    """Representa un libro del catálogo asociado a un autor y a sus ejemplares."""

    def __init__(
        self,
        isbn: str,
        titulo: str,
        precio: float,
        autor: Autor,
        activo: bool = True,
    ) -> None:
        if not isbn or not isbn.strip():
            raise DatosInvalidos("El ISBN del libro no puede estar vacío.")
        if not titulo or not titulo.strip():
            raise DatosInvalidos("El título del libro no puede estar vacío.")
        if autor is None:
            raise DatosInvalidos("El libro debe tener un autor asociado.")
        self._validar_precio(precio)

        self.isbn: str = isbn.strip()
        self.titulo: str = " ".join(titulo.strip().split())
        self.precio: float = float(precio)
        self.autor: Autor = autor
        self.ejemplares: PersistentList = PersistentList()
        self.activo: bool = bool(activo)

        # Mantiene la relación bidireccional Autor <-> Libro
        autor.agregar_libro(self)

    @staticmethod
    def _validar_precio(precio: float) -> None:
        try:
            valor = float(precio)
        except (TypeError, ValueError) as exc:
            raise PrecioInvalido("El precio debe ser un número válido.") from exc
        if valor <= 0:
            raise PrecioInvalido(f"El precio debe ser mayor que 0 (recibido: {valor}).")

    def cambiar_titulo(self, nuevo_titulo: str) -> None:
        """Actualiza el título del libro validando que no esté vacío."""
        if not nuevo_titulo or not nuevo_titulo.strip():
            raise DatosInvalidos("El título del libro no puede estar vacío.")
        self.titulo = " ".join(nuevo_titulo.strip().split())

    def cambiar_precio(self, nuevo_precio: float) -> None:
        """Actualiza el precio del libro validando que sea positivo."""
        self._validar_precio(nuevo_precio)
        self.precio = float(nuevo_precio)

    def cambiar_autor(self, nuevo_autor: Autor) -> None:
        """Cambia el autor del libro manteniendo ambos extremos de la relación."""
        if nuevo_autor is None:
            raise DatosInvalidos("El nuevo autor no puede ser nulo.")
        if self.autor is nuevo_autor:
            return
        autor_anterior = self.autor
        if autor_anterior is not None:
            autor_anterior.quitar_libro(self)
        self.autor = nuevo_autor
        nuevo_autor.agregar_libro(self)

    def agregar_ejemplar(self, ejemplar: Ejemplar) -> None:
        """Añade un ejemplar a la colección del libro si no estaba presente."""
        if ejemplar not in self.ejemplares:
            self.ejemplares.append(ejemplar)

    def desactivar(self) -> None:
        """Marca el libro como inactivo en el catálogo."""
        self.activo = False

    def activar(self) -> None:
        """Marca el libro como activo en el catálogo."""
        self.activo = True

    def __repr__(self) -> str:
        estado = getattr(self, "activo", True)
        return (
            f"Libro(isbn={self.isbn!r}, titulo={self.titulo!r}, "
            f"precio={self.precio!r}, activo={estado!r})"
        )


class Ejemplar(Persistent):
    """Representa una copia física prestable perteneciente a un libro."""

    def __init__(self, codigo: str, libro: Libro, estado: str = ESTADO_DISPONIBLE) -> None:
        if not codigo or not codigo.strip():
            raise DatosInvalidos("El código del ejemplar no puede estar vacío.")
        if libro is None:
            raise DatosInvalidos("El ejemplar debe pertenecer a un libro.")
        if estado not in (ESTADO_DISPONIBLE, ESTADO_PRESTADO):
            raise DatosInvalidos(f"Estado de ejemplar no válido: {estado}")

        self.codigo: str = codigo.strip()
        self.libro: Libro = libro
        self.estado: str = estado

        # Mantiene la relación bidireccional Libro <-> Ejemplar
        libro.agregar_ejemplar(self)

    def esta_disponible(self) -> bool:
        """Indica si el ejemplar se encuentra disponible para préstamo."""
        return self.estado == ESTADO_DISPONIBLE

    def marcar_prestado(self) -> None:
        """Marca el ejemplar como PRESTADO si estaba DISPONIBLE."""
        if not self.esta_disponible():
            raise EjemplarNoDisponible(
                f"No se puede realizar el préstamo porque el ejemplar {self.codigo} no está disponible."
            )
        self.estado = ESTADO_PRESTADO

    def marcar_disponible(self) -> None:
        """Marca el ejemplar como DISPONIBLE."""
        self.estado = ESTADO_DISPONIBLE

    def __repr__(self) -> str:
        return f"Ejemplar(codigo={self.codigo!r}, estado={self.estado!r})"


class Socio(Persistent):
    """Representa un socio de la biblioteca y su historial de préstamos."""

    def __init__(self, id_socio: str, nombre: str, activo: bool = True) -> None:
        if not id_socio or not id_socio.strip():
            raise DatosInvalidos("El identificador del socio no puede estar vacío.")
        if not nombre or not nombre.strip():
            raise DatosInvalidos("El nombre del socio no puede estar vacío.")

        self.id_socio: str = id_socio.strip()
        self.nombre: str = " ".join(nombre.strip().split())
        self.activo: bool = bool(activo)
        self.prestamos: PersistentList = PersistentList()

    def activar(self) -> None:
        """Activa el socio para permitirle realizar préstamos."""
        self.activo = True

    def desactivar(self) -> None:
        """Desactiva el socio impidiendo nuevos préstamos."""
        self.activo = False

    def agregar_prestamo(self, prestamo: Prestamo) -> None:
        """Asocia un préstamo al socio manteniendo la relación bidireccional."""
        if prestamo not in self.prestamos:
            self.prestamos.append(prestamo)

    def __repr__(self) -> str:
        return f"Socio(id_socio={self.id_socio!r}, nombre={self.nombre!r}, activo={self.activo!r})"


class Prestamo(Persistent):
    """Representa un préstamo de uno o varios ejemplares a un socio."""

    def __init__(
        self,
        id_prestamo: str,
        socio: Socio,
        ejemplares: Iterable[Ejemplar],
        fecha_prestamo: date,
        fecha_limite: date,
        fecha_devolucion: Optional[date] = None,
    ) -> None:
        if not id_prestamo or not id_prestamo.strip():
            raise DatosInvalidos("El identificador del préstamo no puede estar vacío.")
        if socio is None:
            raise DatosInvalidos("El préstamo debe pertenecer a un socio.")

        lista_ejemplares = list(ejemplares)
        if not lista_ejemplares:
            raise PrestamoSinEjemplares("Un préstamo debe contener al menos un ejemplar.")
        if fecha_limite < fecha_prestamo:
            raise DatosInvalidos("La fecha límite no puede ser anterior a la fecha del préstamo.")

        self.id_prestamo: str = id_prestamo.strip()
        self.socio: Socio = socio
        self.ejemplares: PersistentList = PersistentList(lista_ejemplares)
        self.fecha_prestamo: date = fecha_prestamo
        self.fecha_limite: date = fecha_limite
        self.fecha_devolucion: Optional[date] = fecha_devolucion

        # Mantiene la relación bidireccional Socio <-> Préstamo
        socio.agregar_prestamo(self)

    def esta_abierto(self) -> bool:
        """Indica si el préstamo aún no ha sido devuelto."""
        return self.fecha_devolucion is None

    def esta_retrasado(self, fecha_referencia: Optional[date] = None) -> bool:
        """Indica si un préstamo abierto ha superado su fecha límite."""
        if not self.esta_abierto():
            return False
        hoy = fecha_referencia if fecha_referencia is not None else date.today()
        return hoy > self.fecha_limite

    def registrar_devolucion(self, fecha_devolucion: Optional[date] = None) -> None:
        """Cierra el préstamo y devuelve todos sus ejemplares a estado DISPONIBLE."""
        if not self.esta_abierto():
            raise PrestamoYaDevuelto(
                f"El préstamo {self.id_prestamo} ya fue devuelto el {self.fecha_devolucion}."
            )
        self.fecha_devolucion = fecha_devolucion if fecha_devolucion is not None else date.today()
        for ejemplar in self.ejemplares:
            ejemplar.marcar_disponible()

    def __repr__(self) -> str:
        return (
            f"Prestamo(id_prestamo={self.id_prestamo!r}, socio={self.socio.id_socio!r}, "
            f"ejemplares={len(self.ejemplares)}, abierto={self.esta_abierto()})"
        )
