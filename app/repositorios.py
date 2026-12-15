"""Repositorios ZODB y gestión de índices secundarios."""

from __future__ import annotations

from typing import List, Optional

from BTrees.OOBTree import OOBTree
from persistent.list import PersistentList

from app.modelos import (
    Autor,
    Ejemplar,
    Libro,
    Prestamo,
    Socio,
    normalizar_texto,
)

COLECCIONES_RAIZ = (
    "autores",
    "libros",
    "ejemplares",
    "socios",
    "prestamos",
    "idx_libros_por_titulo",
    "idx_libros_por_autor",
    "idx_ejemplares_por_estado",
    "idx_prestamos_abiertos_por_socio",
)


def inicializar_raiz(root: dict) -> bool:
    """Inicializa las colecciones principales e índices en la raíz de ZODB.

    Devuelve True si se creó alguna estructura nueva, False si ya existían todas.
    """
    modificado = False
    for nombre in COLECCIONES_RAIZ:
        if nombre not in root:
            root[nombre] = OOBTree()
            modificado = True
    if "schema_version" not in root:
        root["schema_version"] = 1
        modificado = True
    if "secuencia_prestamos" not in root:
        root["secuencia_prestamos"] = 0
        modificado = True
    return modificado


def _agregar_a_indice(indice: OOBTree, clave: str, valor: str) -> None:
    if clave not in indice:
        indice[clave] = PersistentList()
    lista = indice[clave]
    if valor not in lista:
        lista.append(valor)


def _eliminar_de_indice(indice: OOBTree, clave: str, valor: str) -> None:
    if clave not in indice:
        return
    lista = indice[clave]
    if valor in lista:
        lista.remove(valor)
    if len(lista) == 0:
        del indice[clave]


class RepositorioAutores:
    """Repositorio de acceso a autores almacenados en ZODB."""

    def __init__(self, root: dict) -> None:
        self._autores: OOBTree = root["autores"]

    def guardar(self, autor: Autor) -> None:
        self._autores[autor.id_autor] = autor

    def obtener(self, id_autor: str) -> Optional[Autor]:
        clave = normalizar_texto(id_autor)
        return self._autores.get(clave)

    def existe(self, id_autor: str) -> bool:
        clave = normalizar_texto(id_autor)
        return clave in self._autores

    def listar(self) -> List[Autor]:
        return list(self._autores.values())

    def buscar_por_nombre(self, texto: str) -> List[Autor]:
        patron = normalizar_texto(texto)
        return [
            autor
            for autor in self._autores.values()
            if patron in normalizar_texto(autor.nombre_completo) or patron in autor.id_autor
        ]


class RepositorioLibros:
    """Repositorio de libros con índices secundarios por título normalizado y por autor."""

    def __init__(self, root: dict) -> None:
        self._libros: OOBTree = root["libros"]
        self._idx_titulo: OOBTree = root["idx_libros_por_titulo"]
        self._idx_autor: OOBTree = root["idx_libros_por_autor"]

    def guardar(self, libro: Libro) -> None:
        self._libros[libro.isbn] = libro
        _agregar_a_indice(self._idx_titulo, normalizar_texto(libro.titulo), libro.isbn)
        _agregar_a_indice(self._idx_autor, libro.autor.id_autor, libro.isbn)

    def obtener(self, isbn: str) -> Optional[Libro]:
        return self._libros.get(isbn.strip())

    def existe(self, isbn: str) -> bool:
        return isbn.strip() in self._libros

    def listar(self) -> List[Libro]:
        return list(self._libros.values())

    def actualizar_indice_titulo(
        self, isbn: str, titulo_anterior: str, titulo_nuevo: str
    ) -> None:
        clave_anterior = normalizar_texto(titulo_anterior)
        clave_nueva = normalizar_texto(titulo_nuevo)
        if clave_anterior == clave_nueva:
            return
        _eliminar_de_indice(self._idx_titulo, clave_anterior, isbn)
        _agregar_a_indice(self._idx_titulo, clave_nueva, isbn)

    def actualizar_indice_autor(
        self, isbn: str, id_autor_anterior: str, id_autor_nuevo: str
    ) -> None:
        if id_autor_anterior == id_autor_nuevo:
            return
        _eliminar_de_indice(self._idx_autor, id_autor_anterior, isbn)
        _agregar_a_indice(self._idx_autor, id_autor_nuevo, isbn)

    def buscar_por_titulo(self, texto: str) -> List[Libro]:
        patron = normalizar_texto(texto)
        # Búsqueda exacta rápida usando el índice secundario
        if patron in self._idx_titulo:
            isbns = list(self._idx_titulo[patron])
            return [self._libros[isbn] for isbn in isbns if isbn in self._libros]

        # Búsqueda parcial recorriendo las claves normalizadas del índice
        encontrados: List[Libro] = []
        vistos = set()
        for clave_titulo, isbns in self._idx_titulo.items():
            if patron in clave_titulo:
                for isbn in isbns:
                    if isbn not in vistos and isbn in self._libros:
                        vistos.add(isbn)
                        encontrados.append(self._libros[isbn])
        return encontrados

    def buscar_por_autor(self, id_autor: str) -> List[Libro]:
        clave = normalizar_texto(id_autor)
        if clave not in self._idx_autor:
            return []
        return [
            self._libros[isbn]
            for isbn in self._idx_autor[clave]
            if isbn in self._libros
        ]


class RepositorioEjemplares:
    """Repositorio de ejemplares con índice secundario por estado."""

    def __init__(self, root: dict) -> None:
        self._ejemplares: OOBTree = root["ejemplares"]
        self._idx_estado: OOBTree = root["idx_ejemplares_por_estado"]

    def guardar(self, ejemplar: Ejemplar) -> None:
        self._ejemplares[ejemplar.codigo] = ejemplar
        _agregar_a_indice(self._idx_estado, ejemplar.estado, ejemplar.codigo)

    def obtener(self, codigo: str) -> Optional[Ejemplar]:
        return self._ejemplares.get(codigo.strip())

    def existe(self, codigo: str) -> bool:
        return codigo.strip() in self._ejemplares

    def listar(self) -> List[Ejemplar]:
        return list(self._ejemplares.values())

    def actualizar_indice_estado(
        self, codigo: str, estado_anterior: str, estado_nuevo: str
    ) -> None:
        if estado_anterior == estado_nuevo:
            return
        _eliminar_de_indice(self._idx_estado, estado_anterior, codigo)
        _agregar_a_indice(self._idx_estado, estado_nuevo, codigo)

    def listar_por_estado(self, estado: str) -> List[Ejemplar]:
        if estado not in self._idx_estado:
            return []
        return [
            self._ejemplares[codigo]
            for codigo in self._idx_estado[estado]
            if codigo in self._ejemplares
        ]


class RepositorioSocios:
    """Repositorio de socios almacenados en ZODB."""

    def __init__(self, root: dict) -> None:
        self._socios: OOBTree = root["socios"]

    def guardar(self, socio: Socio) -> None:
        self._socios[socio.id_socio] = socio

    def obtener(self, id_socio: str) -> Optional[Socio]:
        return self._socios.get(id_socio.strip())

    def existe(self, id_socio: str) -> bool:
        return id_socio.strip() in self._socios

    def listar(self) -> List[Socio]:
        return list(self._socios.values())

    def buscar(self, criterio: str) -> List[Socio]:
        patron = normalizar_texto(criterio)
        return [
            socio
            for socio in self._socios.values()
            if patron in normalizar_texto(socio.nombre)
            or patron in normalizar_texto(socio.id_socio)
        ]


class RepositorioPrestamos:
    """Repositorio de préstamos con índice secundario de préstamos abiertos por socio."""

    def __init__(self, root: dict) -> None:
        self._root = root
        self._prestamos: OOBTree = root["prestamos"]
        self._idx_abiertos_socio: OOBTree = root["idx_prestamos_abiertos_por_socio"]

    def generar_siguiente_id(self) -> str:
        siguiente = int(self._root.get("secuencia_prestamos", 0)) + 1
        self._root["secuencia_prestamos"] = siguiente
        return f"P-{siguiente:04d}"

    def guardar(self, prestamo: Prestamo) -> None:
        self._prestamos[prestamo.id_prestamo] = prestamo
        if prestamo.esta_abierto():
            _agregar_a_indice(
                self._idx_abiertos_socio, prestamo.socio.id_socio, prestamo.id_prestamo
            )

    def obtener(self, id_prestamo: str) -> Optional[Prestamo]:
        return self._prestamos.get(id_prestamo.strip())

    def listar(self) -> List[Prestamo]:
        return list(self._prestamos.values())

    def listar_abiertos(self) -> List[Prestamo]:
        resultado: List[Prestamo] = []
        for ids in self._idx_abiertos_socio.values():
            for id_prestamo in ids:
                prestamo = self._prestamos.get(id_prestamo)
                if prestamo is not None and prestamo.esta_abierto():
                    resultado.append(prestamo)
        return resultado

    def listar_abiertos_por_socio(self, id_socio: str) -> List[Prestamo]:
        clave = id_socio.strip()
        if clave not in self._idx_abiertos_socio:
            return []
        return [
            self._prestamos[id_prestamo]
            for id_prestamo in self._idx_abiertos_socio[clave]
            if id_prestamo in self._prestamos
        ]

    def marcar_cerrado_en_indice(self, prestamo: Prestamo) -> None:
        _eliminar_de_indice(
            self._idx_abiertos_socio, prestamo.socio.id_socio, prestamo.id_prestamo
        )
