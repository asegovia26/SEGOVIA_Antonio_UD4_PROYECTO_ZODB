# Biblioteca Orientada a Objetos con ZODB

**Alumno:** Antonio Segovia  
**Módulo:** Acceso a Datos — UD4 Bloque 4 (Proyecto integrador)  
**Repositorio GitHub:** https://github.com/asegovia26/SEGOVIA_Antonio_UD4_PROYECTO_ZODB

---

## 1. Descripción del proyecto

Aplicación de consola en Python para la gestión integral de una biblioteca utilizando **ZODB** (*Zope Object Database*) como base de datos orientada a objetos persistente.

La aplicación almacena de forma transparente y persistente un grafo de objetos formado por **autores**, **libros**, **ejemplares**, **socios** y **préstamos**, manteniendo relaciones bidireccionales coherentes, índices secundarios actualizados automáticamente y control transaccional atómico mediante el patrón **Unit of Work** (`commit()` / `abort()`).

---

## 2. Requisitos

- Python **3.10 o superior** (probado en Python 3.14).
- `pip` y soporte para entornos virtuales (`venv`).
- Dependencias declaradas en `requirements.txt`:
  - `ZODB>=6.0` (incluye `persistent`, `BTrees`, `transaction` y `zc.lockfile`)
  - `pytest>=8.0`

---

## 3. Instrucciones de instalación

1. Clonar o descomprimir el proyecto y situarse en su carpeta raíz:
   ```bash
   cd SEGOVIA_Antonio_UD4_PROYECTO_ZODB
   ```

2. Crear y activar un entorno virtual:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # En macOS / Linux
   # .venv\Scripts\activate         # En Windows
   ```

3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

---

## 4. Ejecución de la aplicación

Para iniciar el menú interactivo de consola (utilizando por defecto `datos/biblioteca.fs`):

```bash
python3 main.py
```

También es posible indicar una ruta alternativa para el archivo de almacenamiento `FileStorage`:

```bash
python3 main.py --db datos/otra_biblioteca.fs
```

---

## 5. Ejecución de las pruebas automáticas

La suite de pruebas incluye pruebas unitarias (con repositorios falsos y `FakeUoW` en memoria) y pruebas de integración sobre `FileStorage` temporal (`tmp_path`), incluyendo persistencia tras cierre y reapertura, `abort()`, actualización de índices, migración v2 y copia/restauración.

```bash
pytest -q
```

---

## 6. Estructura del proyecto

El proyecto sigue una arquitectura estrictamente organizada por capas:

```text
SEGOVIA_Antonio_UD4_PROYECTO_ZODB/
├── app/
│   ├── __init__.py
│   ├── excepciones.py      # Excepciones específicas de dominio
│   ├── modelos.py          # Entidades persistentes (Persistent, PersistentList)
│   ├── repositorios.py     # Acceso a colecciones OOBTree e índices secundarios
│   ├── unidad_trabajo.py   # Patrón Unit of Work sobre ZODB (commit, abort, close)
│   ├── servicios.py        # Casos de uso, validaciones y DTOs de salida
│   └── interfaz.py         # Menú de consola y manejo de excepciones de dominio
├── tests/
│   ├── __init__.py
│   ├── fakes.py            # Repositorios falsos y FakeUoW para pruebas unitarias
│   ├── test_catalogo.py    # Pruebas unitarias de catálogo
│   ├── test_prestamos.py   # Pruebas unitarias de préstamos y devoluciones
│   └── test_integracion.py # Pruebas de integración y persistencia con FileStorage
├── migraciones/
│   ├── __init__.py
│   ├── migrar_v2.py        # Script de migración al esquema v2 (Libro.activo)
│   └── copia_restauracion.py # Utilidad de copia de seguridad y verificación
├── datos/
│   └── .gitkeep            # Carpeta local para archivos .fs (ignorados por Git)
├── evidencias/             # Capturas de ejecución real de todos los requisitos
├── main.py                 # Punto de entrada de la aplicación
├── requirements.txt
├── .gitignore
└── README.md
```

### Responsabilidades por capa

- **Modelos (`app/modelos.py`)**: Entidades `Autor`, `Libro`, `Ejemplar`, `Socio` y `Prestamo` que heredan de `persistent.Persistent`. Usan `PersistentList` para sus colecciones y mantienen sus invariantes y relaciones bidireccionales sin ningún código de interfaz ni acceso directo a `FileStorage`.
- **Excepciones (`app/excepciones.py`)**: Excepciones de dominio específicas (`ISBNDuplicado`, `PrecioInvalido`, `SocioInactivo`, `EjemplarNoDisponible`, `PrestamoNoEncontrado`, `PrestamoYaDevuelto`, `LibroInactivo`, etc.).
- **Repositorios (`app/repositorios.py`)**: Gestionan las colecciones principales (`OOBTree`) y **cuatro índices secundarios**:
  1. `idx_libros_por_titulo`: libros indexados por título normalizado.
  2. `idx_libros_por_autor`: libros indexados por identificador de autor.
  3. `idx_ejemplares_por_estado`: ejemplares agrupados por estado (`DISPONIBLE` / `PRESTADO`).
  4. `idx_prestamos_abiertos_por_socio`: préstamos activos indexados por socio.
- **Unit of Work (`app/unidad_trabajo.py`)**: Encapsula la apertura del `FileStorage`, la conexión ZODB, un `TransactionManager` dedicado por unidad de trabajo y el ciclo transaccional (`commit()`, `abort()` automático en caso de error o salida sin confirmar, y `close()`).
- **Servicios (`app/servicios.py`)**: Coordinan cada caso de uso dentro de una única transacción (`with self._fabrica_uow() as uow: ... uow.commit()`) y devuelven *dataclasses* inmutables (`ResumenLibro`, `ResumenPrestamo`, etc.) para no exponer objetos persistentes fuera de la conexión abierta.
- **Interfaz (`app/interfaz.py`)**: Menú de consola dividido en Catálogo, Socios y Préstamos. Captura las excepciones de dominio concretas y muestra mensajes comprensibles para el usuario.

---

## 7. Procedimiento para ejecutar la migración (v1 -> v2)

Al añadir el atributo `activo = True` a la clase `Libro`, los objetos `Libro` persistidos previamente no ejecutan `__init__()` al volver a cargarse desde ZODB. El script `migraciones/migrar_v2.py` resuelve esta evolución de forma segura:

1. Cerrar la aplicación para liberar cualquier bloqueo sobre el archivo `.fs`.
2. Ejecutar el script sobre la base de datos de origen (por defecto trabaja sobre una copia `<origen>_v2.fs`, o en la ruta indicada con `--destino`):
   ```bash
   python3 migraciones/migrar_v2.py datos/biblioteca.fs --destino datos/biblioteca_v2.fs
   ```
3. El script copia la base de datos, activa cada objeto `Libro` (`_p_activate()`), detecta los que no poseen el atributo `activo`, les asigna `activo = True`, marca `_p_changed = True`, actualiza `root["schema_version"] = 2`, confirma la transacción e informa de cuántos libros se han actualizado.
4. La migración es **idempotente**: volver a ejecutarla sobre una base ya migrada informará de `0` libros actualizados.

---

## 8. Procedimiento de copia de seguridad y restauración

La simple existencia de un archivo copiado no garantiza la integridad de los datos. El procedimiento completo consiste en:

1. **Cerrar correctamente la aplicación** y todas las conexiones abiertas a ZODB.
2. **Crear una copia con versión y fecha** (por ejemplo, `biblioteca_v2_2026-12-15.fs`) y **restaurarla en una ruta diferente** para abrirla y ejecutar consultas de comprobación:
   ```bash
   python3 migraciones/copia_restauracion.py datos/biblioteca.fs \
     --carpeta-copias datos/backups \
     --version v2 \
     --restaurar-en datos/restauracion/biblioteca_restaurada.fs
   ```
3. El script verifica que no exista ningún bloqueo activo (`zc.lockfile.LockFile`), copia el archivo `FileStorage` con fecha y versión, lo restaura en otra carpeta, abre la copia restaurada mediante `ZODBUoW` y muestra el recuento de autores, libros, ejemplares, socios y préstamos recuperados para confirmar su coherencia.

---

## 9. Decisiones técnicas importantes

- **Grafo de objetos persistentes con `OOBTree` y `PersistentList`**: Evita la pérdida de cambios en colecciones mutables y permite búsquedas eficientes por clave.
- **Relaciones bidireccionales consistentes**: Métodos como `Libro.cambiar_autor()` retiran el libro del autor anterior, asignan el nuevo autor y lo añaden a su colección dentro de la misma transacción, actualizando además el índice `idx_libros_por_autor`.
- **Un `TransactionManager` por `ZODBUoW`**: Aísla las transacciones entre instancias distintas de `ZODBUoW`, evitando interferencias en pruebas automatizadas y reaperturas consecutivas.
- **DTOs inmutables en la frontera de servicios**: En ZODB los objetos persistentes dejan de ser accesibles de forma segura tras cerrar su conexión. Devolver resúmenes inmutables (`@dataclass(frozen=True)`) desacopla completamente la capa de presentación del ciclo de vida de la conexión.
- **Activación explícita de objetos *ghost* en migraciones**: En ZODB los objetos cargados perezosamente no pueblan `__dict__` hasta activarse; por ello `migrar_v2.py` llama a `libro._p_activate()` antes de comprobar `hasattr(libro, "activo")`.

---

## 10. Limitaciones conocidas

- `FileStorage` de ZODB está diseñado para acceso desde un único proceso local (bloqueo exclusivo mediante `.lock`); para concurrencia multi-proceso sería necesario desplegar **ZEO** o **RelStorage**.
- No se realiza compactación automática (`pack()`) del historial de transacciones del archivo `.fs`; en un entorno de producción prolongado convendría programar tareas periódicas de `db.pack()`.
- Las búsquedas parciales por título recorren las claves normalizadas del índice `idx_libros_por_titulo`, lo cual es muy rápido para bibliotecas pequeñas y medianas, pero para catálogos masivos convendría incorporar un índice invertido por palabras.

---

## 11. Evidencias incluidas

En la carpeta `evidencias/` se encuentran las capturas de ejecución real que demuestran cada requisito:

1. `01_crear_autor_y_libro.png` — Creación de autor y libro desde la aplicación de consola.
2. `02_busqueda_isbn_titulo.png` — Búsqueda de libros por ISBN y por título.
3. `03_prestamo_correcto.png` — Registro de un préstamo válido y consulta de préstamos abiertos.
4. `04_devolucion_prestamo.png` — Registro de devolución y retorno del ejemplar a estado `DISPONIBLE`.
5. `05_error_controlado.png` — Captura de errores de dominio controlados (`EjemplarNoDisponible`, `SocioInactivo`).
6. `06_pytest.png` — Ejecución de la suite completa con `pytest -q`.
7. `07_abort_sin_cambios_parciales.png` — Demostración de que `abort()` descarta cambios parciales ante un error.
8. `08_persistencia_reapertura.png` — Demostración de cierre, reapertura y persistencia de un préstamo y su ejemplar `PRESTADO`.
9. `09_migracion_v2.png` — Ejecución del script `migraciones/migrar_v2.py` sobre objetos antiguos sin `activo`.
10. `10_copia_y_restauracion.png` — Creación de copia fechada, restauración en otra ruta y verificación de datos.
11. `11_historial_git.png` — Historial progresivo de commits en Git.
