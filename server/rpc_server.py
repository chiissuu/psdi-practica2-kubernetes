"""Esqueleto del servidor RPC.

El alumno debe completar el registro, dispatch, gestion de errores
y posteriormente la concurrencia.
"""

from __future__ import annotations

from typing import Any, Callable


class RPCServer:

    def __init__(self):
        # Relaciona cada nombre remoto con su funcion de Python.
        self._procedures: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, function: Callable[..., Any]) -> None:
        """
        Funcion de el objeto RPCServer que registra un procedimiento remoto.

        # Tambien guarda el procedimineto sin ejecutarlo. 
        # Si el nombre ya existe, sustituye la funcion registrada, como en el ejemplo de clase.
        """

        # Se comprueba si el objeto recibido por parametros es invocable.
        if not callable(function):

            # Lanzamos TypeError si el objeto recibido no se puede llamar.
            raise TypeError("El procedimiento debe ser una funcion invocable.")

        # Si es funcion invocable, guarda la referencia a la funcion (function)
        # para encontrarla por su nombre (name) cuando se la solicite
        # Un ejemplo: register("sumar", sumar) asocia la clave (name) "sumar" con el valor (funcion) sumar.
        self._procedures[name] = function


    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        """
        Funcion dispatch del objeto RCPServer que procesa una peticion y construye una respuesta RPC.

        Recibe un diccionario de Python, no el texto JSON ni el socket.
        Un ejemplo de entrada: {"function": "sumar", "args": [4, 7]}.

        """

        # 1 . Necesitamos un diccionario para leer los campos de la peticion.

        # isinstance devuelve si la request es un diccionario.
        # Si no es diccionario, devuleve un mensaje de error al servidor que luego enviara al cliente.
        if not isinstance(request, dict):
            return {"status": "error", "error": "BAD_REQUEST"}


        # 2 . Extraemos el nombre de la funcion y la lista de 
        # argumentos guardando los dos valores de las claves en variables temporales.
        name = request.get("function")         # Si no viene "function", se guarda None. Dara error en el sigueinte condifcional.
        args = request.get("args", [])         # Si no viene "args", usamos una lista vacia: una llamada sin argumentos.


        # El nombre debe ser texto no vacio y los argumentos deben ser una lista.
        # Si el nombre no es texto Ej: (None/123) o esta vacio Ej:("") o los argumentos no son una lista Ej("4,7" cuando tendria que ser [4,7]
        # Se devuelve mensaje de error. Con que cumpla una de esas premisas devuelve error.
        if not isinstance(name, str) or not name or not isinstance(args, list):
            return {"status": "error", "error": "BAD_REQUEST"}


        # 3 . Buscamos la funcion que guardamos previamente con register().
        function = self._procedures.get(name)         

        # Y si get() devuelve None, si ese nombre no esta en el diccionario.
        if function is None:
            return {"status": "error", "error": "PROCEDURE_NOT_FOUND"}

        # 4 . Ejecutamos la funcion. *args desempaqueta la lista de argumentos. Ej: function(4, 7).
        try:
            result = function(*args)
        except Exception as excepcion:

            # Capturamos los errores producidos al llamar o ejecutar la funcion registrada
            # Pueden ocurrir muchas excepciones como por ejemplo un TypeError porque los argumentos no son los registrados,
            # o errores de ejecucion dentro de la duncion como ValueError, ZeroDivisionError
            # Por eso llamamos a la clase madre de todos los objetos Exception

            # Devolvemos el texto del error dentro de la respuesta.
            return {"status": "error", "error": "EXECUTION_ERROR","message": str(excepcion),}

        # 5 . Si se ejecuta bien la funcion,
        # entregamos la respuesta al codigo que se encargara de enviarla, send_json(scoket_cliente, respuesta)
        return {"status": "ok", "result": result}
