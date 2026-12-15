"""Interfaz de consola para la gestión de la biblioteca con ZODB."""

from __future__ import annotations

from typing import Optional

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
    PrecioInvalido,
    SocioDuplicado,
    SocioInactivo,
    SocioNoEncontrado,
)
from app.servicios import ServicioCatalogo, ServicioPrestamos, ServicioSocios


class InterfazConsola:
    """Menú de consola desacoplado de la persistencia mediante servicios."""

    def __init__(
        self,
        servicio_catalogo: ServicioCatalogo,
        servicio_socios: ServicioSocios,
        servicio_prestamos: ServicioPrestamos,
    ) -> None:
        self._catalogo = servicio_catalogo
        self._socios = servicio_socios
        self._prestamos = servicio_prestamos

    def ejecutar(self) -> None:
        """Bucle principal del menú de consola."""
        while True:
            self._mostrar_menu_principal()
            try:
                opcion = input("Seleccione una opción: ").strip()
            except EOFError:
                print("\nSesión finalizada.")
                return

            if opcion == "1":
                self._menu_catalogo()
            elif opcion == "2":
                self._menu_socios()
            elif opcion == "3":
                self._menu_prestamos()
            elif opcion == "0":
                print("Saliendo de la biblioteca. ¡Hasta pronto!")
                return
            else:
                print("Opción no válida. Introduzca un número del menú.")

    @staticmethod
    def _mostrar_menu_principal() -> None:
        print("\n==========================================")
        print("   BIBLIOTECA ZODB - Antonio Segovia")
        print("==========================================")
        print("1. Gestión del catálogo")
        print("2. Gestión de socios")
        print("3. Gestión de préstamos")
        print("0. Salir")

    def _menu_catalogo(self) -> None:
        while True:
            print("\n--- GESTIÓN DEL CATÁLOGO ---")
            print("1. Crear autor")
            print("2. Listar autores")
            print("3. Crear libro")
            print("4. Añadir ejemplar a un libro")
            print("5. Listar libros")
            print("6. Buscar libro por ISBN")
            print("7. Buscar libros por título")
            print("8. Buscar libros por autor")
            print("9. Modificar libro")
            print("10. Desactivar libro")
            print("0. Volver al menú principal")

            try:
                opcion = input("Opción de catálogo: ").strip()
            except EOFError:
                return

            if opcion == "0":
                return

            try:
                if opcion == "1":
                    self._op_crear_autor()
                elif opcion == "2":
                    self._op_listar_autores()
                elif opcion == "3":
                    self._op_crear_libro()
                elif opcion == "4":
                    self._op_anadir_ejemplar()
                elif opcion == "5":
                    self._op_listar_libros()
                elif opcion == "6":
                    self._op_buscar_por_isbn()
                elif opcion == "7":
                    self._op_buscar_por_titulo()
                elif opcion == "8":
                    self._op_buscar_por_autor()
                elif opcion == "9":
                    self._op_modificar_libro()
                elif opcion == "10":
                    self._op_desactivar_libro()
                else:
                    print("Opción no válida.")
            except (
                AutorDuplicado,
                AutorNoEncontrado,
                ISBNDuplicado,
                PrecioInvalido,
                LibroNoEncontrado,
                LibroInactivo,
                EjemplarDuplicado,
                DatosInvalidos,
            ) as exc:
                print(f"[AVISO] {exc}")

    def _menu_socios(self) -> None:
        while True:
            print("\n--- GESTIÓN DE SOCIOS ---")
            print("1. Crear socio")
            print("2. Buscar socios")
            print("3. Listar socios")
            print("4. Activar socio")
            print("5. Desactivar socio")
            print("0. Volver al menú principal")

            try:
                opcion = input("Opción de socios: ").strip()
            except EOFError:
                return

            if opcion == "0":
                return

            try:
                if opcion == "1":
                    self._op_crear_socio()
                elif opcion == "2":
                    self._op_buscar_socios()
                elif opcion == "3":
                    self._op_listar_socios()
                elif opcion == "4":
                    self._op_cambiar_estado_socio(True)
                elif opcion == "5":
                    self._op_cambiar_estado_socio(False)
                else:
                    print("Opción no válida.")
            except (SocioDuplicado, SocioNoEncontrado, DatosInvalidos) as exc:
                print(f"[AVISO] {exc}")

    def _menu_prestamos(self) -> None:
        while True:
            print("\n--- GESTIÓN DE PRÉSTAMOS ---")
            print("1. Registrar préstamo")
            print("2. Registrar devolución")
            print("3. Mostrar préstamos abiertos")
            print("4. Mostrar préstamos retrasados")
            print("0. Volver al menú principal")

            try:
                opcion = input("Opción de préstamos: ").strip()
            except EOFError:
                return

            if opcion == "0":
                return

            try:
                if opcion == "1":
                    self._op_registrar_prestamo()
                elif opcion == "2":
                    self._op_registrar_devolucion()
                elif opcion == "3":
                    self._op_listar_prestamos_abiertos()
                elif opcion == "4":
                    self._op_listar_prestamos_retrasados()
                else:
                    print("Opción no válida.")
            except (
                SocioNoEncontrado,
                SocioInactivo,
                EjemplarNoEncontrado,
                EjemplarNoDisponible,
                LibroInactivo,
                PrestamoNoEncontrado,
                PrestamoYaDevuelto,
                PrestamoSinEjemplares,
                DatosInvalidos,
            ) as exc:
                print(f"[AVISO] {exc}")

    # --- Operaciones de catálogo ---

    def _op_crear_autor(self) -> None:
        nombre = input("Nombre completo del autor: ").strip()
        id_autor = input("Identificador normalizado (Enter para autogenerar): ").strip() or None
        autor = self._catalogo.crear_autor(nombre_completo=nombre, id_autor=id_autor)
        print(f"Autor creado: [{autor.id_autor}] {autor.nombre_completo}")

    def _op_listar_autores(self) -> None:
        autores = self._catalogo.listar_autores()
        if not autores:
            print("No hay autores registrados.")
            return
        for autor in autores:
            print(f"- [{autor.id_autor}] {autor.nombre_completo} ({autor.total_libros} libros)")

    def _op_crear_libro(self) -> None:
        isbn = input("ISBN: ").strip()
        titulo = input("Título: ").strip()
        precio = self._leer_float("Precio (€): ")
        id_autor = input("Identificador del autor: ").strip()
        libro = self._catalogo.crear_libro(
            isbn=isbn, titulo=titulo, precio=precio, id_autor=id_autor
        )
        print(
            f"Libro creado: {libro.isbn} | {libro.titulo} | "
            f"{libro.precio:.2f} € | Autor: {libro.nombre_autor}"
        )

    def _op_anadir_ejemplar(self) -> None:
        isbn = input("ISBN del libro: ").strip()
        codigo = input("Código único del ejemplar (ej. E-01): ").strip()
        ejemplar = self._catalogo.anadir_ejemplar(isbn=isbn, codigo=codigo)
        print(
            f"Ejemplar añadido: {ejemplar.codigo} -> {ejemplar.titulo_libro} [{ejemplar.estado}]"
        )

    def _op_listar_libros(self) -> None:
        libros = self._catalogo.listar_libros()
        if not libros:
            print("No hay libros registrados.")
            return
        for libro in libros:
            self._imprimir_libro(libro)

    def _op_buscar_por_isbn(self) -> None:
        isbn = input("ISBN a buscar: ").strip()
        libro = self._catalogo.buscar_libro_por_isbn(isbn)
        self._imprimir_libro(libro)

    def _op_buscar_por_titulo(self) -> None:
        titulo = input("Título (o parte del título): ").strip()
        libros = self._catalogo.buscar_libros_por_titulo(titulo)
        if not libros:
            print("No se encontraron libros con ese título.")
            return
        for libro in libros:
            self._imprimir_libro(libro)

    def _op_buscar_por_autor(self) -> None:
        criterio = input("ID o nombre del autor: ").strip()
        libros = self._catalogo.buscar_libros_por_autor(criterio)
        if not libros:
            print("No se encontraron libros para ese autor.")
            return
        for libro in libros:
            self._imprimir_libro(libro)

    def _op_modificar_libro(self) -> None:
        isbn = input("ISBN del libro a modificar: ").strip()
        nuevo_titulo = input("Nuevo título (Enter para mantener): ").strip() or None
        precio_txt = input("Nuevo precio (Enter para mantener): ").strip()
        nuevo_precio: Optional[float] = self._convertir_float(precio_txt) if precio_txt else None
        nuevo_id_autor = input("Nuevo ID de autor (Enter para mantener): ").strip() or None

        libro = self._catalogo.modificar_libro(
            isbn=isbn,
            nuevo_titulo=nuevo_titulo,
            nuevo_precio=nuevo_precio,
            nuevo_id_autor=nuevo_id_autor,
        )
        print("Libro actualizado correctamente:")
        self._imprimir_libro(libro)

    def _op_desactivar_libro(self) -> None:
        isbn = input("ISBN del libro a desactivar: ").strip()
        libro = self._catalogo.desactivar_libro(isbn)
        print(f"Libro desactivado: {libro.isbn} | {libro.titulo} [INACTIVO]")

    # --- Operaciones de socios ---

    def _op_crear_socio(self) -> None:
        id_socio = input("Identificador del socio (ej. S-01): ").strip()
        nombre = input("Nombre completo del socio: ").strip()
        socio = self._socios.crear_socio(id_socio=id_socio, nombre=nombre)
        print(f"Socio creado: [{socio.id_socio}] {socio.nombre} (Activo: Sí)")

    def _op_buscar_socios(self) -> None:
        criterio = input("Buscar por ID o nombre: ").strip()
        socios = self._socios.buscar_socios(criterio)
        if not socios:
            print("No se encontraron socios.")
            return
        for socio in socios:
            estado = "ACTIVO" if socio.activo else "INACTIVO"
            print(
                f"- [{socio.id_socio}] {socio.nombre} | {estado} | "
                f"Préstamos: {socio.total_prestamos}"
            )

    def _op_listar_socios(self) -> None:
        socios = self._socios.listar_socios()
        if not socios:
            print("No hay socios registrados.")
            return
        for socio in socios:
            estado = "ACTIVO" if socio.activo else "INACTIVO"
            print(
                f"- [{socio.id_socio}] {socio.nombre} | {estado} | "
                f"Préstamos: {socio.total_prestamos}"
            )

    def _op_cambiar_estado_socio(self, activo: bool) -> None:
        id_socio = input("Identificador del socio: ").strip()
        socio = self._socios.cambiar_estado_socio(id_socio=id_socio, activo=activo)
        estado = "ACTIVO" if socio.activo else "INACTIVO"
        print(f"Socio [{socio.id_socio}] {socio.nombre} ahora está {estado}.")

    # --- Operaciones de préstamos ---

    def _op_registrar_prestamo(self) -> None:
        id_socio = input("Identificador del socio: ").strip()
        codigos_txt = input("Códigos de ejemplares separados por coma (ej. E-01,E-02): ").strip()
        codigos = [c.strip() for c in codigos_txt.split(",") if c.strip()]
        plazo_txt = input("Días de plazo (Enter para 14): ").strip()
        dias_plazo = self._convertir_int(plazo_txt) if plazo_txt else 14

        prestamo = self._prestamos.registrar_prestamo(
            id_socio=id_socio, codigos_ejemplares=codigos, dias_plazo=dias_plazo
        )
        print(
            f"Préstamo registrado: {prestamo.id_prestamo} | Socio: {prestamo.nombre_socio} | "
            f"Ejemplares: {', '.join(prestamo.codigos_ejemplares)} | "
            f"Fecha límite: {prestamo.fecha_limite}"
        )

    def _op_registrar_devolucion(self) -> None:
        id_prestamo = input("Identificador del préstamo (ej. P-0001): ").strip()
        prestamo = self._prestamos.registrar_devolucion(id_prestamo=id_prestamo)
        print(
            f"Devolución registrada para {prestamo.id_prestamo} el {prestamo.fecha_devolucion}. "
            f"Ejemplares disponibles de nuevo: {', '.join(prestamo.codigos_ejemplares)}"
        )

    def _op_listar_prestamos_abiertos(self) -> None:
        prestamos = self._prestamos.listar_prestamos_abiertos()
        if not prestamos:
            print("No hay préstamos abiertos.")
            return
        for p in prestamos:
            marca = " [RETRASADO]" if p.retrasado else ""
            print(
                f"- {p.id_prestamo} | Socio: [{p.id_socio}] {p.nombre_socio} | "
                f"Ejemplares: {', '.join(p.codigos_ejemplares)} | "
                f"Préstamo: {p.fecha_prestamo} | Límite: {p.fecha_limite}{marca}"
            )

    def _op_listar_prestamos_retrasados(self) -> None:
        prestamos = self._prestamos.listar_prestamos_retrasados()
        if not prestamos:
            print("No hay préstamos retrasados.")
            return
        for p in prestamos:
            print(
                f"- {p.id_prestamo} | Socio: [{p.id_socio}] {p.nombre_socio} | "
                f"Ejemplares: {', '.join(p.codigos_ejemplares)} | "
                f"Límite vencido: {p.fecha_limite}"
            )

    # --- Auxiliares ---

    @staticmethod
    def _imprimir_libro(libro) -> None:
        ejemplares_txt = (
            ", ".join(f"{e.codigo}({e.estado})" for e in libro.ejemplares)
            if libro.ejemplares
            else "Sin ejemplares"
        )
        estado_txt = "ACTIVO" if libro.activo else "INACTIVO"
        print(
            f"- ISBN: {libro.isbn} | Título: {libro.titulo} | Precio: {libro.precio:.2f} € | "
            f"Autor: {libro.nombre_autor} [{libro.id_autor}] | Estado: {estado_txt} | "
            f"Ejemplares: {ejemplares_txt}"
        )

    @staticmethod
    def _leer_float(mensaje: str) -> float:
        return InterfazConsola._convertir_float(input(mensaje).strip())

    @staticmethod
    def _convertir_float(valor: str) -> float:
        try:
            return float(valor.replace(",", "."))
        except ValueError as exc:
            raise PrecioInvalido(f"'{valor}' no es un número decimal válido.") from exc

    @staticmethod
    def _convertir_int(valor: str) -> int:
        try:
            return int(valor)
        except ValueError as exc:
            raise DatosInvalidos(f"'{valor}' no es un número entero válido.") from exc
