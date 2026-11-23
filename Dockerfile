# Usamos la imagen de Python del ejercicio de clase.
FROM python:3.13

# Establecemos /app como directorio de trabajo del contenedor.
WORKDIR /app

# Copiamos el servidor y el protocolo que necesita.
COPY server/ ./server/
COPY common/ ./common/

# Declaramos el puerto TCP en el que escucha el servidor.
EXPOSE 5000

# Ejecutamos el servidor como modulo y mostramos sus mensajes sin demora.
CMD ["python3", "-u", "-m", "server.server"]
