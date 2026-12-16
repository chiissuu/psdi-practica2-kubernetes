""" 
Servidor TCP 

He explicado todo lo que se hace aparte de los TODO's ya que habia elementos 
que no sabia lo que estaban haciendo.

"""

from __future__ import annotations

import socket
from threading import BoundedSemaphore

from common.protocol import send_json, recv_json

# Necesitamos importar la clase RPCServer, que permite crear un objeto
# con el registro de procedimientos y los metodos register() y dispatch().
from server.rpc_server import RPCServer

# Importamos las funciones que este servidor ofrecera a los clientes.
# Estas funciones estan definidas en procedures.py.
from server.procedures import sumar, multiplicar, potencia, tarea_lenta, restar, dividir

# Importamos el pool de hilos utilizado en el ejemplo de clase, para poder conectar vrios clientes a la vez.
from concurrent.futures import ThreadPoolExecutor

# Definimos el host y el puerto del servidor.
HOST = "0.0.0.0"
PORT = 5000

# Damos diez segundos para recibir una petición completa.
# Las veinte plazas incluyen las conexiones atendidas y las que esperan en el pool.
TIEMPO_RECEPCION = 10
MAX_CONEXIONES = 20

# Creamos el objeto que va a registrar y ejecutar 
# los porcedimientos que vengan en las peticiones del client
# Su constructor prepara el diccionario vacio self._procedures,
# donde guardaremos los procedimientos disponibles.
rpc_server = RPCServer()

# Registramos los procedimientos que podra solicitar el cliente.
# Cada llamada a register() recibe: Un nombre de texto y una funcion de Python
# Ejemplo de como funciona internamente: register("sumar", sumar) guarda: self._procedures["sumar"] = sumar
# Importate, pasamos las funciones sin parentesis porque queremos guardarlas, no ejecutarlas todavia
rpc_server.register("sumar", sumar)
rpc_server.register("multiplicar", multiplicar)
rpc_server.register("potencia", potencia)
rpc_server.register("tarea_lenta", tarea_lenta) 
rpc_server.register("restar", restar)
rpc_server.register("dividir", dividir)


def main():

    limite_conexiones = BoundedSemaphore(MAX_CONEXIONES)

    # El pool llama a esta función cuando termina un trabajo y devuelve su plaza.
    def liberar_conexion(futura):
        limite_conexiones.release()

    # Avisamos cuando se ejecute este server.py la informacion del servidor que hemos definido.
    print(f"Servidor escuchando en {HOST}:{PORT}")

    # Se crea un socket IPv4 (AF_INET) que utiliza TCP (SOCK_STREAM).
    # Con el with controlamos el socket, se termina el socket cuando se salga de el.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:

        # Si se reinicia el servidor, se facilita reutiliza la direccion mediante:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Se asocia el socket con la direccion y el puerto definidos:
        server_socket.bind((HOST, PORT))

        # El socket acepta conexiones entrantes:
        server_socket.listen(MAX_CONEXIONES)

        # Creamos un pool con un maximo de dos hilos trabajadores por ejemplo.
        # Si ambos estan ocupados, los nuevos trabajos esperan en cola.
        with ThreadPoolExecutor(max_workers=2) as pool:

            # Vamos a mentener al servidor escuchando con un bucle while para atender a los clientes continuamente.
            while True:

                # Se espera hasta que se conecte un cliente.
                # Y una vez se conecte, al servidor se le devuelve un socket y su direccion
                # para relaizar la comunicacion.
                client_socket, address = server_socket.accept()

                # Si ya están ocupadas las veinte plazas, cerramos la conexión nueva.
                # Así no acumulamos indefinidamente sockets pendientes en la memoria.
                if not limite_conexiones.acquire(blocking=False):
                    client_socket.close()
                    continue

                # Entregamos la conexion al pool.
                # Un trabajador ejecutara atender_cliente con estos argumentos.
                # submit() no espera a que termine la atencion del cliente.
                try:
                    futura = pool.submit(atender_cliente, client_socket, address)
                except Exception:
                    client_socket.close()
                    limite_conexiones.release()
                    raise
                futura.add_done_callback(liberar_conexion)


   
# Funcion atender cliente para atender a varios clientes simultaneamente.
def atender_cliente(client_socket, address):

    # with que va a controlar el cierre de la conexion con el cliente.
    with client_socket:

        # Mostramos un mensaje en la terminal del servidor cuando se tenga
        # una conexion con un cliente, exponiendo su direccion.
        print(f"Conexion recibida desde {address}")

        try:
            # Este timeout pertenece al servidor, no al RPCClient del otro ordenador.
            # recv_json utiliza este margen para recibir la cabecera y el cuerpo completos.
            client_socket.settimeout(TIEMPO_RECEPCION)

            # Recibimos la peticion del cliente en JSON.
            # Y la procesamos para que sea un diccionario para trabajar con la request.
            request = recv_json(client_socket)

            # Imprimimos en el servidor su mensaje.
            print("Mensaje recibido:", request)

            # Sustituimos la respuesta temporal por la respuesta que devuelve dispatch().
            # Pasamos a dispatch() el diccionario request recibido del cliente.
            # El metodo valida la peticion, busca la funcion registrada y la ejecuta con los argumentos indicados.
            # Guardamos en response el diccionario que devuelve: si todo funciona, {"status": "ok", "result": resultado}.
            # O si ocurre un error, {"status": "error", ...}.
            response = rpc_server.dispatch(request)

            # Convertimos la respuesta en JSON y la enviamos al cliente.
            send_json(client_socket, response)

        # En el caso en el que haya existido algun problema
        # al recibir, procesar o enviar la peticion, se captura la excepcion.
        except Exception as exc:
            print(f"Error atendiendo la conexion: {exc}")


if __name__ == "__main__":
    main()
