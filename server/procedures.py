"""Procedimientos remotos de ejemplo proporcionados."""

from __future__ import annotations
import time


# Acotamos las operaciones de ejemplo para que una llamada no agote los recursos.
MAX_NUMERO = 1_000_000
MAX_EXPONENTE = 100
MAX_SEGUNDOS_TAREA = 10


def _comprobar_numeros(*numeros):
    # Solo aceptamos números, evitando también multiplicaciones de textos o listas.
    for numero in numeros:
        if type(numero) not in (int, float):
            raise TypeError("Los argumentos deben ser números.")
        # Esta comparación también rechaza valores especiales como infinito o NaN.
        if not -MAX_NUMERO <= numero <= MAX_NUMERO:
            raise ValueError("Los números deben estar entre -1000000 y 1000000.")


def sumar(a, b):
    _comprobar_numeros(a, b)
    return a + b


def multiplicar(a, b):
    _comprobar_numeros(a, b)
    return a * b


def potencia(a, b):
    _comprobar_numeros(a, b)
    if not -MAX_EXPONENTE <= b <= MAX_EXPONENTE:
        raise ValueError("El exponente debe estar entre -100 y 100.")
    return a ** b


def tarea_lenta(segundos):
    """Util para comprobar posteriormente la concurrencia."""
    _comprobar_numeros(segundos)
    if not 0 <= segundos <= MAX_SEGUNDOS_TAREA:
        raise ValueError("La tarea debe durar entre 0 y 10 segundos.")
    time.sleep(segundos)
    return segundos


# TODO Anadir al menos dos procedimientos remotos adicionales.
# He decido anadir dividir y restar aunque sea lo 
# mas simple para rellenar todas las operacion basicas que faltan.

def restar(a, b):
    _comprobar_numeros(a, b)
    return a - b


def dividir(a, b):
    _comprobar_numeros(a, b)
    return a / b

