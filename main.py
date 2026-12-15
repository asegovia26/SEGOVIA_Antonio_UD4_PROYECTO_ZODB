"""Punto de entrada principal de la aplicación de biblioteca con ZODB."""

from __future__ import annotations

import argparse
from pathlib import Path

from app.interfaz import InterfazConsola
from app.servicios import ServicioCatalogo, ServicioPrestamos, ServicioSocios
from app.unidad_trabajo import crear_fabrica_uow

RUTA_BD_POR_DEFECTO = Path("datos") / "biblioteca.fs"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Aplicación de consola para gestión de biblioteca con ZODB."
    )
    parser.add_argument(
        "--db",
        default=str(RUTA_BD_POR_DEFECTO),
        help="Ruta del archivo FileStorage de ZODB (por defecto: datos/biblioteca.fs)",
    )
    args = parser.parse_args()

    fabrica_uow = crear_fabrica_uow(args.db)
    servicio_catalogo = ServicioCatalogo(fabrica_uow)
    servicio_socios = ServicioSocios(fabrica_uow)
    servicio_prestamos = ServicioPrestamos(fabrica_uow)

    interfaz = InterfazConsola(
        servicio_catalogo=servicio_catalogo,
        servicio_socios=servicio_socios,
        servicio_prestamos=servicio_prestamos,
    )
    interfaz.ejecutar()


if __name__ == "__main__":
    main()
