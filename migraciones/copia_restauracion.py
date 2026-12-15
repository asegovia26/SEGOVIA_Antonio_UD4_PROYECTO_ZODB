"""Utilidad de copia de seguridad, restauración y verificación para ZODB."""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Dict, Optional

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

import zc.lockfile

from app.unidad_trabajo import ZODBUoW


def crear_copia_seguridad(
    ruta_bd: str,
    carpeta_destino: str,
    version: str = "v1",
    fecha: Optional[date] = None,
) -> Path:
    """Crea una copia del archivo FileStorage con versión y fecha (ej. biblioteca_v1_2026-12-15.fs).

    Debe ejecutarse únicamente cuando todas las conexiones a ZODB estén cerradas.
    """
    origen = Path(ruta_bd)
    if not origen.exists():
        raise FileNotFoundError(f"No existe el archivo de origen: {origen}")

    lock_file = Path(f"{origen}.lock")
    if lock_file.exists():
        try:
            lock = zc.lockfile.LockFile(str(lock_file))
            lock.close()
        except zc.lockfile.LockError as exc:
            raise RuntimeError(
                f"La base de datos está bloqueada activamente ({lock_file}). "
                "Cierre primero todas las conexiones a ZODB antes de copiar."
            ) from exc

    fecha_copia = fecha if fecha is not None else date.today()
    destino_dir = Path(carpeta_destino)
    destino_dir.mkdir(parents=True, exist_ok=True)
    nombre_copia = f"{origen.stem}_{version}_{fecha_copia.isoformat()}{origen.suffix}"
    ruta_copia = destino_dir / nombre_copia
    shutil.copy2(origen, ruta_copia)
    return ruta_copia


def restaurar_y_verificar(ruta_copia: str, ruta_restauracion: str) -> Dict[str, int | str]:
    """Restaura una copia en una ruta distinta, la abre y ejecuta consultas de comprobación."""
    copia = Path(ruta_copia)
    if not copia.exists():
        raise FileNotFoundError(f"No existe la copia de seguridad: {copia}")

    destino = Path(ruta_restauracion)
    if copia.resolve() == destino.resolve():
        raise ValueError("La ruta de restauración debe ser diferente a la ruta de la copia.")

    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(copia, destino)

    with ZODBUoW(str(destino)) as uow:
        resumen = {
            "ruta_restaurada": str(destino),
            "schema_version": int(uow.root.get("schema_version", 1)),
            "autores": len(uow.autores.listar()),
            "libros": len(uow.libros.listar()),
            "ejemplares": len(uow.ejemplares.listar()),
            "socios": len(uow.socios.listar()),
            "prestamos_totales": len(uow.prestamos.listar()),
            "prestamos_abiertos": len(uow.prestamos.listar_abiertos()),
        }
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crea una copia de seguridad ZODB y verifica su restauración."
    )
    parser.add_argument(
        "ruta_bd",
        nargs="?",
        default="datos/biblioteca.fs",
        help="Ruta del archivo FileStorage original.",
    )
    parser.add_argument(
        "--carpeta-copias",
        default="datos/backups",
        help="Directorio donde guardar la copia de seguridad.",
    )
    parser.add_argument(
        "--version",
        default="v2",
        help="Etiqueta de versión para el nombre de la copia (ej. v1, v2).",
    )
    parser.add_argument(
        "--restaurar-en",
        default="datos/restauracion/biblioteca_restaurada.fs",
        help="Ruta distinta donde restaurar y comprobar la copia.",
    )
    args = parser.parse_args()

    ruta_copia = crear_copia_seguridad(
        ruta_bd=args.ruta_bd,
        carpeta_destino=args.carpeta_copias,
        version=args.version,
    )
    print(f"Copia de seguridad creada: {ruta_copia}")

    verificacion = restaurar_y_verificar(str(ruta_copia), args.restaurar_en)
    print("Restauración y verificación completadas correctamente:")
    print(f"- Archivo restaurado: {verificacion['ruta_restaurada']}")
    print(f"- Versión del esquema: {verificacion['schema_version']}")
    print(f"- Autores recuperados: {verificacion['autores']}")
    print(f"- Libros recuperados: {verificacion['libros']}")
    print(f"- Ejemplares recuperados: {verificacion['ejemplares']}")
    print(f"- Socios recuperados: {verificacion['socios']}")
    print(f"- Préstamos totales: {verificacion['prestamos_totales']}")
    print(f"- Préstamos abiertos: {verificacion['prestamos_abiertos']}")


if __name__ == "__main__":
    main()
