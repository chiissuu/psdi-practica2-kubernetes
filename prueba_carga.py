# Importamos el pool de hilos que ya hemos utilizado en el servidor de la practica 1.
# Aqui nos permite hacer varias llamadas desde el cliente al mismo tiempo.
from concurrent.futures import ThreadPoolExecutor

# Importamos un reloj para medir cuanto tarda en completarse toda la prueba.
from time import perf_counter

# Utilizamos el mismo cliente RPC de la practica 1 para realizar las llamadas.
from client.rpc_client import RPCClient


# Definimos la IP publica del nodo control y el puerto NodePort del Service.
HOST = "100.52.242.150"
PORT = 30007

# Preparamos 12 peticiones, con un maximo de 6 llamadas al mismo tiempo.
# Cada llamada solicita una tarea que espera dos segundos en el servidor.
PETICIONES = 12
CONCURRENCIA = 6
SEGUNDOS_TAREA = 2

# Damos margen para recibir la respuesta, ya que con una replica muchas
# peticiones tendran que esperar a que quede libre un trabajador del servidor.
TIMEOUT = 30


# Funcion ejecutar_peticion.
# Recibe el numero de la peticion para poder identificarla si ocurre un error.
def ejecutar_peticion(numero):

    # Creamos el cliente con los datos del Service y el tiempo de espera.
    rpc = RPCClient(HOST, PORT, timeout=TIMEOUT)

    try:
        # Invocamos el procedimiento remoto que ya teniamos en procedures.py.
        resultado = rpc.call("tarea_lenta", SEGUNDOS_TAREA)

        # tarea_lenta devuelve el numero de segundos que ha esperado.
        # Si devuelve otro valor, lo tratamos como un error en la prueba.
        if resultado != SEGUNDOS_TAREA:
            raise ValueError("El resultado recibido no es el esperado.")

        # Devolvemos True si la peticion se ha completado correctamente.
        # El segundo valor queda vacio porque no hay ningun mensaje de error.
        return True, ""

    # Capturamos las mismas excepciones que en client_example.py.
    # De esta forma, si falla una llamada se registra el error y las demas continuan.
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as excepcion:
        return False, f"Peticion {numero}: {excepcion}"


def main():

    # 1 . Mostramos los datos con los que vamos a ejecutar la prueba.
    # Utilizaremos los mismos valores con una replica y con tres para compararlas.
    print(f"Destino: {HOST}:{PORT}")
    print(f"Peticiones: {PETICIONES}")
    print(f"Concurrencia maxima: {CONCURRENCIA}")
    print(f"Duracion de cada tarea: {SEGUNDOS_TAREA} segundos")

    # Preparamos los contadores y guardamos el momento en el que empieza la prueba.
    correctas = 0
    errores = 0
    inicio = perf_counter()

    # 2 . Creamos un pool con un maximo de 6 hilos trabajadores en el cliente.
    # Las peticiones restantes esperan hasta que quede un trabajador disponible.
    with ThreadPoolExecutor(max_workers=CONCURRENCIA) as pool:

        # Guardamos los Future, que representan los resultados pendientes.
        pendientes = []

        # range empieza en 1 y llega hasta 12, ya que el limite final no se incluye.
        for numero in range(1, PETICIONES + 1):

            # Entregamos cada peticion al pool, como haciamos en el servidor.
            # Pasamos la funcion sin parentesis y luego su argumento.
            # submit() no espera a que termine la peticion para continuar el bucle.
            futura = pool.submit(ejecutar_peticion, numero)
            pendientes.append(futura)

        # 3 . Recogemos los resultados despues de haber enviado todos los trabajos al pool.
        # result() espera a que termine esa peticion y devuelve los dos valores
        # preparados en ejecutar_peticion: si ha sido correcta y el mensaje de error.
        # Aunque los recogemos en orden, las llamadas ya se ejecutan concurrentemente.
        for futura in pendientes:
            correcto, mensaje = futura.result()

            if correcto:
                correctas += 1
            else:
                errores += 1
                print(mensaje)

    # 4 . Al salir del with ya han terminado todos los trabajos.
    # Restamos el momento inicial al actual para obtener el tiempo total en segundos.
    tiempo_total = perf_counter() - inicio

    # Mostramos el resumen que utilizaremos para comparar una replica con tres.
    # :.2f muestra el tiempo con dos decimales.
    print("\nResultados")
    print(f"Peticiones correctas: {correctas}")
    print(f"Peticiones con error: {errores}")
    print(f"Tiempo total: {tiempo_total:.2f} segundos")


# Ejecutamos main() cuando arrancamos directamente este archivo.
if __name__ == "__main__":
    main()
