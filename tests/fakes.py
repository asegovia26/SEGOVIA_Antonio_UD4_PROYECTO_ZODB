"""Repositorios falsos y Unit of Work falsa en memoria para pruebas unitarias."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from app.modelos import Autor, Ejemplar, Libro, Prestamo, Socio, normalizar_texto


class FakeRepositorioAutores:
    def __init__(self, datos: Dict[str, Autor]) -> None:
        self._datos = datos

    def guardar(self, autor: Autor) -> None:
        self._datos[autor.id_autor] = autor

    def obtener(self, id_autor: str) -> Optional[Autor]:
        return self._datos.get(normalizar_texto(id_autor))

    def existe(self, id_autor: str) -> bool:
        return normalizar_texto(id_autor) in self._datos

    def listar(self) -> List[Autor]:
        return list(self._datos.values())

    def buscar_por_nombre(self, texto: str) -> List[Autor]:
        patron = normalizar_texto(texto)
        return [
            a
            for a in self._datos.values()
            if patron in normalizar_texto(a.nombre_completo) or patron in a.id_autor
        ]


class FakeRepositorioLibros:
    def __init__(
        self,
        datos: Dict[str, Libro],
        idx_titulo: Dict[str, List[str]],
        idx_autor: Dict[str, List[str]],
    ) -> None:
        self._datos = datos
        self._idx_titulo = idx_titulo
        self._idx_autor = idx_autor

    def guardar(self, libro: Libro) -> None:
        self._datos[libro.isbn] = libro
        self._idx_titulo.setdefault(normalizar_texto(libro.titulo), []).append(libro.isbn)
        self._idx_autor.setdefault(libro.autor.id_autor, []).append(libro.isbn)

    def obtener(self, isbn: str) -> Optional[Libro]:
        return self._datos.get(isbn.strip())

    def existe(self, isbn: str) -> bool:
        return isbn.strip() in self._datos

    def listar(self) -> List[Libro]:
        return list(self._datos.values())

    def actualizar_indice_titulo(
        self, isbn: str, titulo_anterior: str, titulo_nuevo: str
    ) -> None:
        clave_ant = normalizar_texto(titulo_anterior)
        clave_nva = normalizar_texto(titulo_nuevo)
        if clave_ant == clave_nva:
            return
        if clave_ant in self._idx_titulo and isbn in self._idx_titulo[clave_ant]:
            self._idx_titulo[clave_ant].remove(isbn)
            if not self._idx_titulo[clave_ant]:
                del self._idx_titulo[clave_ant]
        self._idx_titulo.setdefault(clave_nva, []).append(isbn)

    def actualizar_indice_autor(
        self, isbn: str, id_autor_anterior: str, id_autor_nuevo: str
    ) -> None:
        if id_autor_anterior == id_autor_nuevo:
            return
        if id_autor_anterior in self._idx_autor and isbn in self._idx_autor[id_autor_anterior]:
            self._idx_autor[id_autor_anterior].remove(isbn)
            if not self._idx_autor[id_autor_anterior]:
                del self._idx_autor[id_autor_anterior]
        self._idx_autor.setdefault(id_autor_nuevo, []).append(isbn)

    def buscar_por_titulo(self, texto: str) -> List[Libro]:
        patron = normalizar_texto(texto)
        encontrados: List[Libro] = []
        for clave, isbns in self._idx_titulo.items():
            if patron in clave:
                for isbn in isbns:
                    if isbn in self._datos and self._datos[isbn] not in encontrados:
                        encontrados.append(self._datos[isbn])
        return encontrados

    def buscar_por_autor(self, id_autor: str) -> List[Libro]:
        clave = normalizar_texto(id_autor)
        return [self._datos[i] for i in self._idx_autor.get(clave, []) if i in self._datos]


class FakeRepositorioEjemplares:
    def __init__(self, datos: Dict[str, Ejemplar], idx_estado: Dict[str, List[str]]) -> None:
        self._datos = datos
        self._idx_estado = idx_estado

    def guardar(self, ejemplar: Ejemplar) -> None:
        self._datos[ejemplar.codigo] = ejemplar
        self._idx_estado.setdefault(ejemplar.estado, []).append(ejemplar.codigo)

    def obtener(self, codigo: str) -> Optional[Ejemplar]:
        return self._datos.get(codigo.strip())

    def existe(self, codigo: str) -> bool:
        return codigo.strip() in self._datos

    def listar(self) -> List[Ejemplar]:
        return list(self._datos.values())

    def actualizar_indice_estado(
        self, codigo: str, estado_anterior: str, estado_nuevo: str
    ) -> None:
        if estado_anterior in self._idx_estado and codigo in self._idx_estado[estado_anterior]:
            self._idx_estado[estado_anterior].remove(codigo)
            if not self._idx_estado[estado_anterior]:
                del self._idx_estado[estado_anterior]
        self._idx_estado.setdefault(estado_nuevo, []).append(codigo)

    def listar_por_estado(self, estado: str) -> List[Ejemplar]:
        return [self._datos[c] for c in self._idx_estado.get(estado, []) if c in self._datos]


class FakeRepositorioSocios:
    def __init__(self, datos: Dict[str, Socio]) -> None:
        self._datos = datos

    def guardar(self, socio: Socio) -> None:
        self._datos[socio.id_socio] = socio

    def obtener(self, id_socio: str) -> Optional[Socio]:
        return self._datos.get(id_socio.strip())

    def existe(self, id_socio: str) -> bool:
        return id_socio.strip() in self._datos

    def listar(self) -> List[Socio]:
        return list(self._datos.values())

    def buscar(self, criterio: str) -> List[Socio]:
        patron = normalizar_texto(criterio)
        return [
            s
            for s in self._datos.values()
            if patron in normalizar_texto(s.nombre) or patron in normalizar_texto(s.id_socio)
        ]


class FakeRepositorioPrestamos:
    def __init__(
        self,
        datos: Dict[str, Prestamo],
        idx_abiertos: Dict[str, List[str]],
        secuencia: List[int],
    ) -> None:
        self._datos = datos
        self._idx_abiertos = idx_abiertos
        self._secuencia = secuencia

    def generar_siguiente_id(self) -> str:
        self._secuencia[0] += 1
        return f"P-{self._secuencia[0]:04d}"

    def guardar(self, prestamo: Prestamo) -> None:
        self._datos[prestamo.id_prestamo] = prestamo
        if prestamo.esta_abierto():
            self._idx_abiertos.setdefault(prestamo.socio.id_socio, []).append(prestamo.id_prestamo)

    def obtener(self, id_prestamo: str) -> Optional[Prestamo]:
        return self._datos.get(id_prestamo.strip())

    def listar(self) -> List[Prestamo]:
        return list(self._datos.values())

    def listar_abiertos(self) -> List[Prestamo]:
        return [p for p in self._datos.values() if p.esta_abierto()]

    def listar_abiertos_por_socio(self, id_socio: str) -> List[Prestamo]:
        return [
            self._datos[pid]
            for pid in self._idx_abiertos.get(id_socio.strip(), [])
            if pid in self._datos
        ]

    def marcar_cerrado_en_indice(self, prestamo: Prestamo) -> None:
        ids = self._idx_abiertos.get(prestamo.socio.id_socio, [])
        if prestamo.id_prestamo in ids:
            ids.remove(prestamo.id_prestamo)
        if not ids and prestamo.socio.id_socio in self._idx_abiertos:
            del self._idx_abiertos[prestamo.socio.id_socio]


class AlmacenEnMemoria:
    """Contenedor compartido en memoria para las sesiones de FakeUoW."""

    def __init__(self) -> None:
        self.autores: Dict[str, Autor] = {}
        self.libros: Dict[str, Libro] = {}
        self.ejemplares: Dict[str, Ejemplar] = {}
        self.socios: Dict[str, Socio] = {}
        self.prestamos: Dict[str, Prestamo] = {}
        self.idx_titulo: Dict[str, List[str]] = {}
        self.idx_autor: Dict[str, List[str]] = {}
        self.idx_estado: Dict[str, List[str]] = {}
        self.idx_abiertos: Dict[str, List[str]] = {}
        self.secuencia: List[int] = [0]
        self.commits: int = 0
        self.aborts: int = 0


class FakeUoW:
    """Unit of Work falsa para pruebas unitarias rápidas y aisladas."""

    def __init__(self, almacen: AlmacenEnMemoria) -> None:
        self._almacen = almacen
        self._confirmada = False
        self.autores = FakeRepositorioAutores(almacen.autores)
        self.libros = FakeRepositorioLibros(
            almacen.libros, almacen.idx_titulo, almacen.idx_autor
        )
        self.ejemplares = FakeRepositorioEjemplares(almacen.ejemplares, almacen.idx_estado)
        self.socios = FakeRepositorioSocios(almacen.socios)
        self.prestamos = FakeRepositorioPrestamos(
            almacen.prestamos, almacen.idx_abiertos, almacen.secuencia
        )

    def __enter__(self) -> FakeUoW:
        self._confirmada = False
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if exc_type is not None or not self._confirmada:
            self.abort()
        return False

    def commit(self) -> None:
        self._confirmada = True
        self._almacen.commits += 1

    def abort(self) -> None:
        self._almacen.aborts += 1

    def close(self) -> None:
        pass


def crear_fabrica_fake_uow() -> tuple[Callable[[], FakeUoW], AlmacenEnMemoria]:
    almacen = AlmacenEnMemoria()
    return (lambda: FakeUoW(almacen)), almacen
