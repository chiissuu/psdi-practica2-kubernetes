"""Pruebas básicas proporcionadas.

Ejecutar desde la raíz del proyecto:

    python -m unittest discover -s tests
"""

from __future__ import annotations

import socket
import unittest

from server.rpc_server import RPCServer
from server.procedures import sumar

from common.protocol import send_json, recv_json


class ProtocolTests(unittest.TestCase):
    def test_send_and_receive_json(self):
        left, right = socket.socketpair()

        try:
            expected = {
                "function": "sumar",
                "args": [4, 7],
            }

            send_json(left, expected)
            received = recv_json(right)

            self.assertEqual(received, expected)

        finally:
            left.close()
            right.close()


class StudentTests(unittest.TestCase):

    def test_rpc_sumar(self):

        # 1. Creamos el objeto servidor RPC y registramos sumar.
        rpc = RPCServer()
        rpc.register("sumar", sumar)

        # 2. Preparamos una peticion como la que recibiria del cliente.
        peticion = {"function": "sumar", "args": [4, 7],}

        # 3. Procesamos la peticion directamente con el dispatcher.
        respuesta = rpc.dispatch(peticion)

        # 4. Comprobamos que devuelve exactamente la respuesta esperada como en clase.
        self.assertEqual(respuesta, {"status": "ok", "result": 11},)

if __name__ == "__main__":
    unittest.main()
