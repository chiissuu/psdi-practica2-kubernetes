"""Utilidades de protocolo proporcionadas por el profesor.

Este módulo implementa un framing sencillo:
- 4 bytes iniciales con la longitud del mensaje (big endian).
- A continuación, el JSON codificado en UTF-8.

El alumno puede reutilizar estas funciones, pero no debe modificar
su comportamiento sin justificarlo.

Se conserva ese formato. Añadimos un límite de tamaño y un plazo de recepción
para evitar que una conexión consuma recursos sin completar su mensaje.
"""

from __future__ import annotations

import json
import socket
import struct
from time import monotonic
from typing import Any

HEADER_SIZE = 4
ENCODING = "utf-8"

# Las llamadas de la práctica son pequeñas; 64 KiB dejan margen sin aceptar mensajes enormes.
MAX_MESSAGE_SIZE = 64 * 1024


def _recv_exact(sock: socket.socket, size: int, deadline: float | None = None) -> bytes:
    """Recibe exactamente `size` bytes o lanza ConnectionError."""
    chunks = []
    remaining = size

    while remaining:
        # El plazo es común a toda la petición: enviar un byte de vez en cuando
        # no debe reiniciar el tiempo de espera y mantener ocupado el trabajador.
        if deadline is not None:
            tiempo_restante = deadline - monotonic()
            if tiempo_restante <= 0:
                raise socket.timeout("Se ha agotado el tiempo para recibir el mensaje.")
            sock.settimeout(tiempo_restante)

        chunk = sock.recv(remaining)
        if not chunk:
            raise ConnectionError("La conexión se cerró antes de recibir todos los datos.")
        chunks.append(chunk)
        remaining -= len(chunk)

    return b"".join(chunks)


def send_json(sock: socket.socket, message: dict[str, Any]) -> None:
    """Serializa un diccionario a JSON y lo envía por TCP."""
    payload = json.dumps(message, ensure_ascii=False).encode(ENCODING)
    if len(payload) > MAX_MESSAGE_SIZE:
        raise ValueError("El mensaje supera el máximo de 64 KiB.")
    header = struct.pack("!I", len(payload))
    sock.sendall(header + payload)


def recv_json(sock: socket.socket) -> dict[str, Any]:
    """Recibe un mensaje JSON completo enviado con `send_json`."""
    timeout_original = sock.gettimeout()
    deadline = None
    if timeout_original is not None and timeout_original > 0:
        deadline = monotonic() + timeout_original

    try:
        header = _recv_exact(sock, HEADER_SIZE, deadline)
        (payload_size,) = struct.unpack("!I", header)
        # Comprobamos la longitud antes de intentar recibir o guardar todo el cuerpo.
        if not 0 < payload_size <= MAX_MESSAGE_SIZE:
            raise ValueError("El tamaño del mensaje debe estar entre 1 byte y 64 KiB.")
        payload = _recv_exact(sock, payload_size, deadline)
    finally:
        # Dejamos el socket con su configuración anterior para las siguientes operaciones.
        if deadline is not None:
            sock.settimeout(timeout_original)

    data = json.loads(payload.decode(ENCODING))

    if not isinstance(data, dict):
        raise ValueError("El mensaje recibido debe ser un objeto JSON.")

    return data
