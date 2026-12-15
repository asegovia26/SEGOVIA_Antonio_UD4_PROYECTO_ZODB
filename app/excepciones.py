"""Excepciones de dominio de la biblioteca."""


class ErrorBiblioteca(Exception):
    """Excepción base para errores de reglas de negocio de la biblioteca."""


class DatosInvalidos(ErrorBiblioteca):
    """Se lanza cuando algún dato de entrada no cumple el formato o valor esperado."""


class PrecioInvalido(ErrorBiblioteca):
    """Se lanza cuando el precio de un libro es menor o igual a cero."""


class AutorDuplicado(ErrorBiblioteca):
    """Se lanza al intentar crear un autor que ya existe."""


class AutorNoEncontrado(ErrorBiblioteca):
    """Se lanza cuando no se encuentra el autor solicitado."""


class ISBNDuplicado(ErrorBiblioteca):
    """Se lanza al intentar registrar un libro con un ISBN ya existente."""


class LibroNoEncontrado(ErrorBiblioteca):
    """Se lanza cuando no se encuentra el libro solicitado."""


class LibroInactivo(ErrorBiblioteca):
    """Se lanza al intentar operar sobre un libro desactivado."""


class EjemplarDuplicado(ErrorBiblioteca):
    """Se lanza al intentar registrar un ejemplar con un código ya existente."""


class EjemplarNoEncontrado(ErrorBiblioteca):
    """Se lanza cuando no se encuentra el ejemplar solicitado."""


class EjemplarNoDisponible(ErrorBiblioteca):
    """Se lanza al intentar prestar un ejemplar que no está disponible."""


class SocioDuplicado(ErrorBiblioteca):
    """Se lanza al intentar registrar un socio con un identificador ya existente."""


class SocioNoEncontrado(ErrorBiblioteca):
    """Se lanza cuando no se encuentra el socio solicitado."""


class SocioInactivo(ErrorBiblioteca):
    """Se lanza al intentar realizar un préstamo a un socio inactivo."""


class PrestamoNoEncontrado(ErrorBiblioteca):
    """Se lanza cuando no se encuentra el préstamo solicitado."""


class PrestamoYaDevuelto(ErrorBiblioteca):
    """Se lanza al intentar devolver un préstamo que ya fue cerrado."""


class PrestamoSinEjemplares(ErrorBiblioteca):
    """Se lanza al intentar registrar un préstamo sin ejemplares."""
