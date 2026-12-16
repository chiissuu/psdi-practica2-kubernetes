"""Comprobaciones de los límites añadidos al servidor, sin utilizar AWS."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
import socket
import struct
import time
import unittest
from unittest.mock import patch

from common.protocol import MAX_MESSAGE_SIZE, recv_json, send_json
from server import procedures
from server import server as servidor
from server.rpc_server import RPCServer


class ProtocolLimitTests(unittest.TestCase):
    def test_rechaza_cabecera_con_tamano_invalido(self):
        # Solo enviamos la cabecera: debe rechazarla antes de esperar el cuerpo.
        for tamano in (0, MAX_MESSAGE_SIZE + 1, (2 ** 32) - 1):
            with self.subTest(tamano=tamano):
                receptor, emisor = socket.socketpair()
                with receptor, emisor:
                    receptor.settimeout(0.5)
                    emisor.sendall(struct.pack("!I", tamano))
                    with self.assertRaises(ValueError):
                        recv_json(receptor)

    def test_no_envia_un_mensaje_demasiado_grande(self):
        emisor, receptor = socket.socketpair()
        with emisor, receptor:
            receptor.settimeout(0.05)
            with self.assertRaises(ValueError):
                send_json(emisor, {"texto": "a" * MAX_MESSAGE_SIZE})
            # No debe haber enviado ni siquiera una cabecera parcial.
            with self.assertRaises(socket.timeout):
                receptor.recv(1)

    def test_conserva_el_formato_original_y_utf8(self):
        emisor, receptor = socket.socketpair()
        with emisor, receptor:
            mensaje = {"function": "sumar", "args": [4, 7], "nota": "España"}
            esperado = json.dumps(mensaje, ensure_ascii=False).encode("utf-8")
            send_json(emisor, mensaje)
            recibido = bytearray()
            while len(recibido) < 4 + len(esperado):
                parte = receptor.recv(4 + len(esperado) - len(recibido))
                self.assertTrue(parte)
                recibido.extend(parte)
            self.assertEqual(bytes(recibido), struct.pack("!I", len(esperado)) + esperado)

    def test_recibir_un_byte_no_reinicia_el_plazo(self):
        receptor, emisor = socket.socketpair()
        receptor.settimeout(0.15)
        cuerpo = b'{"a":1}'
        mensaje = struct.pack("!I", len(cuerpo)) + cuerpo

        def enviar_despacio():
            for byte in mensaje:
                try:
                    emisor.sendall(bytes([byte]))
                except OSError:
                    return
                time.sleep(0.04)

        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                pool.submit(enviar_despacio)
                # Hay datos cada 0,04 s, pero el mensaje completo supera los 0,15 s.
                with self.assertRaises(socket.timeout):
                    recv_json(receptor)
                self.assertEqual(receptor.gettimeout(), 0.15)
            finally:
                receptor.close()
                emisor.close()


class ProcedureLimitTests(unittest.TestCase):
    def setUp(self):
        self.rpc = RPCServer()
        for nombre in ("sumar", "multiplicar", "potencia", "restar", "dividir", "tarea_lenta"):
            self.rpc.register(nombre, getattr(procedures, nombre))

    def test_las_operaciones_de_la_practica_siguen_funcionando(self):
        casos = [
            ("sumar", [4, 7], 11),
            ("multiplicar", [3, 5], 15),
            ("potencia", [2, 3], 8),
            ("restar", [9, 4], 5),
            ("dividir", [10, 2], 5.0),
            ("sumar", [-2.5, 1], -1.5),
            ("potencia", [4, 0.5], 2.0),
            ("multiplicar", [1_000_000, 1_000_000], 1_000_000_000_000),
            ("tarea_lenta", [0], 0),
            ("tarea_lenta", [2], 2),
            ("tarea_lenta", [10], 10),
        ]
        # Aquí comprobamos los argumentos sin esperar diez segundos durante la prueba.
        with patch("server.procedures.time.sleep") as espera:
            for nombre, argumentos, resultado in casos:
                with self.subTest(nombre=nombre, argumentos=argumentos):
                    respuesta = self.rpc.dispatch({"function": nombre, "args": argumentos})
                    self.assertEqual(respuesta, {"status": "ok", "result": resultado})
            self.assertEqual(espera.call_count, 3)

    def test_rechaza_valores_peligrosos_antes_de_ejecutarlos(self):
        casos = [
            ("sumar", [1_000_001, 1]),
            ("sumar", [True, 1]),
            ("sumar", [float("nan"), 1]),
            ("multiplicar", ["texto", 1_000_000]),
            ("multiplicar", [[1], 1_000_000]),
            ("dividir", [float("inf"), 1]),
            ("restar", [-1_000_001, 1]),
            ("potencia", [2, 101]),
            ("potencia", [2, -101]),
            ("tarea_lenta", [-1]),
            ("tarea_lenta", [11]),
        ]
        with patch("server.procedures.time.sleep") as espera:
            for nombre, argumentos in casos:
                with self.subTest(nombre=nombre):
                    respuesta = self.rpc.dispatch({"function": nombre, "args": argumentos})
                    self.assertEqual(respuesta["status"], "error")
                    self.assertEqual(respuesta["error"], "EXECUTION_ERROR")
            espera.assert_not_called()

    def test_se_conservan_los_errores_del_ejemplo(self):
        self.assertEqual(self.rpc.dispatch({"function": "no_existe", "args": []})["error"],
                         "PROCEDURE_NOT_FOUND")
        self.assertEqual(self.rpc.dispatch({"function": "sumar", "args": [4]})["error"],
                         "EXECUTION_ERROR")
        self.assertEqual(self.rpc.dispatch({"function": "dividir", "args": [10, 0]})["error"],
                         "EXECUTION_ERROR")


class ConnectionLimitTests(unittest.TestCase):
    def test_las_conexiones_incompletas_liberan_los_trabajadores(self):
        conexiones = [socket.socketpair(), socket.socketpair()]
        salida = io.StringIO()
        with patch.object(servidor, "TIEMPO_RECEPCION", 0.15), redirect_stdout(salida):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    for numero, (receptor, emisor) in enumerate(conexiones):
                        pool.submit(servidor.atender_cliente, receptor, ("local", numero))
                    # Esta tarea estaba en cola y debe poder ejecutarse tras el timeout.
                    siguiente = pool.submit(lambda: "trabajador libre")
                    self.assertEqual(siguiente.result(timeout=2), "trabajador libre")
                finally:
                    for receptor, emisor in conexiones:
                        emisor.close()
                        receptor.close()


if __name__ == "__main__":
    unittest.main()
