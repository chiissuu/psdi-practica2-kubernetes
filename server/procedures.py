"""Procedimientos remotos de ejemplo proporcionados."""

from __future__ import annotations
import time


def sumar(a, b):
    return a + b


def multiplicar(a, b):
    return a * b


def potencia(a, b):
    return a ** b


def tarea_lenta(segundos):
    """Util para comprobar posteriormente la concurrencia."""
    time.sleep(segundos)
    return segundos


# TODO Anadir al menos dos procedimientos remotos adicionales.
# He decido anadir dividir y restar aunque sea lo 
# mas simple para rellenar todas las operacion basicas que faltan.

def restar(a, b):
    return a - b


def dividir(a, b):
    return a / b

