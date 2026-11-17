"""Esqueleto de la capa cliente RPC.

Esta clase debe ocultar a la aplicacion:
- creacion del mensaje
- serializacion
- conexion TCP
- envio y recepcion
- tratamiento de errores
"""

from __future__ import annotations

import socket
from typing import Any

from common.protocol import send_json, recv_json


# Clase cliente RPC
# Va a permitir solicitar procedimientos remotos con el metodo call().
class RPCClient:

    # Funcion contructura __init__
    # Recibe la direccion del servidor, puerto del servidor, y el tiempo de espera.
    # En el caso en el que no se reciba tiempoi de espera el tiempo predetermiando es 5 segundos.
    # Y se guardan todos estos elementos en los datos de la clase para luego operar con ellos.
    def __init__(self, host: str, port: int, timeout: float = 5.0):
        self.host = host
        self.port = port
        self.timeout = timeout

    # Funcion call
    # Va a solicitar ejecutar un procedimiento remotamente.
    def call(self, function: str, *args: Any) -> Any:
        """Ejecuta un procedimiento remoto y devuelve su resultado.

        TODO (alumno):
        1. Crear la peticion RPC.
        2. Abrir una conexion TCP.
        3. Configurar timeout.
        4. Enviar la peticion.
        5. Recibir la respuesta.
        6. Devolver el resultado si status == "ok".
        7. Gestionar respuestas de error.
        8. Gestionar fallos de comunicacion sin bloquear indefinidamente.
        """

        # 1 . Se crea la peticion RPC.
        # En esta peticion sera un diccionario que contiene: el nombre de la funcion y 
        # los argumetnos que hay que pasarle a la funcion.
        # Es importante pasar args a lista ya que args es una tupla orginalmente.
        request = {"function": function, "args": list(args)}

        try:

            # 2 . Se abre la conexion TCP con el server.
            # Creamos una conexion con create_conection y le pasamos todos los parametros del servidor
            # que hemos recogido en el constructor init como sock.
            # Cuando se sale del with ya la conexion queda cerrada automaticamnete.
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:

                # 3 . Configurar el timeout.
                # Para ello utilizamos la funcion settimeout con el timeout recogido del server ahora en el constructor del cliente..
                # Este timeout es el tiempo de espera para las operaciones de envio y recepcion de la conexcion.
                sock.settimeout(self.timeout)

                # 4 . Enviar la peticion
                # Enviamos la peticion como json, se le pasa como parametros la conexion (el socket) y el diccionario de la peticion TCP.
                send_json(sock, request)

                # 5 . Recibir la respuesta.
                # Para ello creamos una variable temporal response que recoja el diccionario de la respuesta de la conexion.
                response = recv_json(sock)

        # 8 . Gestionar fallos de comunicacion sin bloquear indefinidamente. Control de excepciones.

        # Si se agota el tiempo de espera al conectar, enviar o recibir, lanzamos una excepcion de timeout.
        except socket.timeout as excepcion:    
            raise TimeoutError("Se ha agotado el tiempo de espera al comunicar con el servidor.") from excepcion

        # Si capturamos fallos de comunicacion como por ejemplo conexiones rechazadas o interrumpidas, ConnectionError. 
        except OSError as excepcion:
            raise ConnectionError("No se ha podido completar la comunicacion con el servidor.") from excepcion

        # Si se capturan errores de valor al procesar los mensajes de JSON, si no tienen un JSON valido.
        except ValueError as excepcion:
            raise ValueError("No se ha podido procesar el mensaje JSON.") from excepcion

        # 6 . Devolver el resultado si status == "ok".
        # Si el servidor indica que la ejecucio ha sido correcta (status == "ok"), 
        # devolvemos al cliente el resultado.
        if response.get("status") == "ok":
            return response["result"]

        # 7 . Gestionar respuestas de error.
        # En el caso en el que el servidor no nos indique status =="ok",
        # vamos a obtener la informacion del error. Luego si no podemos obtener
        # la informacion de ese error, devolvemos valores por defecto.

        # Si falta la clave "error", utilizamos el codigo "UNKNOWN_ERROR".
        error = response.get("error", "UNKNOWN_ERROR")

        # Si falta la clave "message", utilizamos este mensaje explicativo.
        message = response.get("message","El servidor no ha podido completar la peticion.")

        # Interrupimos esta funcion call() y aviamos al codigo que la llamo
        # de que el servidor ha devuelto este error. 
        raise RuntimeError(f"{error}: {message}")





            
