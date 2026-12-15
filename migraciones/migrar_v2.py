"""Migración a la versión 2 del modelo de datos en ZODB.

Añade el atributo `activo = True` a los objetos `Libro` persistidos en versiones
anteriores que carecen de dicho atributo (recuerda que ZODB no ejecuta `__init__`
al deserializar objetos ya almacenados) y actualiza `schema_version = 2`.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Dict, Optional

# Permite ejecutar el script directamente desde la raíz del proyecto
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

import transaction
from ZODB import DB
from ZODB.FileStorage import FileStorage


def migrar_v2(
    ruta_origen: str, ruta_destino: Optional[str] = None
) -> Dict[str, int | str]:
    """Ejecuta la migración v2 sobre una copia de la base de datos ZODB.

    Parámetros:
        ruta_origen: Ruta del archivo .fs original.
        ruta_destino: Ruta donde se copiará y migrará la BD. Si se omite, se
            creará `<nombre>_v2.fs` junto al archivo original.
    """
    origen = Path(ruta_origen)
    if not origen.exists():
        raise FileNotFoundError(f"No existe el archivo de base de datos: {origen}")

    if ruta_destino is None:
        destino = origen.with_name(f"{origen.stem}_v2{origen.suffix}")
    else:
        destino = Path(ruta_destino)

    destino.parent.mkdir(parents=True, exist_ok=True)
    if origen.resolve() != destino.resolve():
        shutil.copy2(origen, destino)

    tm = transaction.TransactionManager()
    storage = FileStorage(str(destino))
    db = DB(storage)
    connection = db.open(tm)

    actualizados = 0
    total_libros = 0
    try:
        root = connection.root()
        libros = root.get("libros", {})
        total_libros = len(libros)

        for libro in libros.values():
            libro._p_activate()
            if not hasattr(libro, "activo"):
                libro.activo = True
                libro._p_changed = True
                actualizados += 1

        root["schema_version"] = 2
        tm.commit()
    except Exception:
        tm.abort()
        raise
    finally:
        connection.close()
        db.close()
        storage.close()

    return {
        "ruta_migrada": str(destino),
        "total_libros": total_libros,
        "actualizados": actualizados,
        "schema_version": 2,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Migra una base de datos ZODB a la versión 2 (atributo Libro.activo)."
    )
    parser.add_argument(
        "ruta_origen",
        nargs="?",
        default="datos/biblioteca.fs",
        help="Ruta del archivo .fs de origen (por defecto: datos/biblioteca.fs).",
    )
    parser.add_argument(
        "--destino",
        default=None,
        help="Ruta de salida para la copia migrada (por defecto: <origen>_v2.fs).",
    )
    args = parser.parse_args()

    resultado = migrar_v2(args.ruta_origen, args.destino)
    print("Migración v2 completada correctamente.")
    print(f"- Archivo migrado: {resultado['ruta_migrada']}")
    print(f"- Total de libros revisados: {resultado['total_libros']}")
    print(f"- Libros actualizados (activo = True): {resultado['actualizados']}")
    print(f"- Versión del esquema: {resultado['schema_version']}")


if __name__ == "__main__":
    main()
