from __future__ import annotations

from client.rpc_client import RPCClient

# Sustituir por IP/DNS de EC2 al desplegar
# En la misma instancia se deja asi.
HOST = "127.0.0.1"
PORT = 5000


def main():

    # Creamos el cliente con los datos del servidor.
    rpc = RPCClient(HOST, PORT)

    # 1 . Llamadas correctas del porgrama
    # Invocamos los seis procedimientos que estan definidos en porcedures.py con argumentos validos.
    try:
        print(rpc.call("sumar", 4, 7))
        print(rpc.call("multiplicar", 3, 5))
        print(rpc.call("potencia", 2, 3))
        print(rpc.call("restar", 9, 4))
        print(rpc.call("dividir", 10, 2))
        print(rpc.call("tarea_lenta", 2))
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as excepcion:
        # Mostramos el mensaje que ya ha preparado RPCClient.call().
        print(excepcion)
        return



    # 2 . Llamadas a las excepciones del porgrama
    # Cada prueba captura e imprime la excepcion que sale de call().
    # Importante resaltra que para imprimir varias excepciones para mostrar que el porgrama
    # tiene la medicion de errores no vale solo con poner rpc.call("no_existe"), rpc.call("sumar", 4), hacer
    # llamadas para activar excepcio en cadena de seguido. Tenemos que hacer un except que capture las excepciones
    # ya que si no lo ponemos va a mostar el traceback y se va a terminar el programa.


    # 2.1. Excepcion ConnectionError, que solo se activa si el servidor esta apagado
    # Ejecutamos este programa sin arrancar el servidor.

    # 2.2. Excepcion RuntimeError de procedimiento inexistente.
    # Para ello, invocamos una funcion no registrada en el servidor.
    try:
        rpc.call("no_existe")
    except RuntimeError as excepcion:
        print(excepcion)

    # 2.3 Excepcion RuntimeError de argumentos incorrectos.
    # Para ello, invocamos sumar con un argumento, aunque necesita dos.
    try:
        rpc.call("sumar", 4)
    except RuntimeError as excepcion:
        print(excepcion)

    # 2.4 Excepcion RuntimeError de error durante la ejecucion.
    # Invocamos dividir con un divisor igual a cero.
    try:
        rpc.call("dividir", 10, 0)
    except RuntimeError as excepcion:
        print(excepcion)

    # 2.5 Excepcion TimeoutError, tiempo de espera agotado.
    # Para invocarla, esperamos un segundo para una tarea de dos.
    # El timeout no detiene la tarea que se ejecuta en el servidor.
    rpc_corto = RPCClient(HOST, PORT, timeout=1)
    try:
        rpc_corto.call("tarea_lenta", 2)
    except TimeoutError as excepcion:
        print(excepcion)


if __name__ == "__main__":
    main()
