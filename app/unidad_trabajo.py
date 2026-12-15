"""Implementación del patrón Unit of Work sobre ZODB."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import transaction
from ZODB import DB
from ZODB.FileStorage import FileStorage

from app.repositorios import (
    RepositorioAutores,
    RepositorioEjemplares,
    RepositorioLibros,
    RepositorioPrestamos,
    RepositorioSocios,
    inicializar_raiz,
)


class ZODBUoW:
    """Unidad de trabajo que gestiona la conexión ZODB, repositorios y transacciones."""

    def __init__(self, ruta_bd: str) -> None:
        self.ruta_bd = str(ruta_bd)
        Path(self.ruta_bd).parent.mkdir(parents=True, exist_ok=True)

        self._tm = transaction.TransactionManager()
        self._storage = FileStorage(self.ruta_bd)
        self._db = DB(self._storage)
        self._connection = self._db.open(self._tm)
        self.root = self._connection.root()
        self._cerrada = False
        self._confirmada = False

        # Inicializa colecciones e índices si la base de datos es nueva
        if inicializar_raiz(self.root):
            self._tm.commit()

        self.autores = RepositorioAutores(self.root)
        self.libros = RepositorioLibros(self.root)
        self.ejemplares = RepositorioEjemplares(self.root)
        self.socios = RepositorioSocios(self.root)
        self.prestamos = RepositorioPrestamos(self.root)

    def __enter__(self) -> ZODBUoW:
        self._confirmada = False
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        try:
            if exc_type is not None or not self._confirmada:
                self.abort()
        finally:
            self.close()
        return False

    def commit(self) -> None:
        """Confirma la transacción actual en ZODB."""
        self._tm.commit()
        self._confirmada = True

    def abort(self) -> None:
        """Descarta cualquier cambio pendiente de la transacción actual."""
        if not self._cerrada:
            self._tm.abort()

    def close(self) -> None:
        """Cierra de forma ordenada la conexión, la base de datos y el almacenamiento."""
        if self._cerrada:
            return
        self._cerrada = True
        try:
            self._tm.abort()
        except Exception:
            pass
        try:
            self._connection.close()
        finally:
            try:
                self._db.close()
            finally:
                self._storage.close()


def crear_fabrica_uow(ruta_bd: str) -> Callable[[], ZODBUoW]:
    """Devuelve una fábrica de unidades de trabajo apuntando a la ruta indicada."""

    def fabrica() -> ZODBUoW:
        return ZODBUoW(ruta_bd)

    return fabrica
