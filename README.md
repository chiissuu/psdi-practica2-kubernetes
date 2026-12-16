# Servidor RPC con Docker y Kubernetes

Despliegue del sistema RPC de la práctica 1 mediante contenedores Docker y un clúster Kubernetes en AWS EC2. Proyecto realizado para la práctica 2 de Programación de Sistemas Distribuidos (PSDI).

Se reutiliza el cliente, el protocolo TCP/JSON y el servidor de P1. En esta práctica se añaden la imagen del servidor, los manifiestos de Kubernetes y una prueba de carga para comparar una réplica con tres.

## Funcionalidades

- Imagen Docker basada en Python 3.13, con ejecución sin root. El manifiesto actual utiliza `chiisuuu/rpc-server:1.1`.
- Deployment `rpc-server` con tres réplicas.
- Service `rpc-service` de tipo NodePort, accesible mediante el puerto TCP 30007 de un nodo.
- Reparto de conexiones entre los pods del servidor.
- Escalado manual entre una y tres réplicas.
- Prueba de carga con doce peticiones y hasta seis llamadas concurrentes.
- Sustitución automática de un pod eliminado para recuperar el número deseado de réplicas.

## Arquitectura

El clúster utilizado tiene un nodo de control, `k8s-control`, y dos trabajadores, `k8s-worker1` y `k8s-worker2`. Cada pod ejecuta un contenedor con el servidor RPC y su pool de dos hilos.

```mermaid
flowchart LR
    cliente["Cliente RPC local"] <-->|"IP de un nodo:30007"| servicio
    subgraph cluster["Clúster Kubernetes en AWS EC2"]
        control["k8s-control: plano de control"] -.-> deployment["Deployment rpc-server: tres réplicas"]
        servicio["Service rpc-service: puerto 5000"] <-->|"TCP 5000"| podA
        servicio <-->|"TCP 5000"| podB
        servicio <-->|"TCP 5000"| podC
        subgraph worker1["k8s-worker1"]
            podA["Pod A: servidor RPC"]
            podB["Pod B: servidor RPC"]
        end
        subgraph worker2["k8s-worker2"]
            podC["Pod C: servidor RPC"]
        end
        deployment -.-> podA
        deployment -.-> podB
        deployment -.-> podC
    end
```

La distribución de dos pods en un trabajador y uno en el otro corresponde a lo observado; puede cambiar al volver a programarlos. Los tres utilizan la misma imagen de Docker Hub.

El Service selecciona los pods mediante la etiqueta `app: rpc-server` y permite mantener el mismo punto de acceso aunque cambien los pods. Cada llamada de `RPCClient` abre una conexión nueva: el reparto se realiza entre conexiones y no garantiza que todos los pods reciban el mismo número.

| Elemento | Puerto |
|---|---|
| Servidor RPC dentro de cada pod | TCP 5000 |
| Service dentro del clúster | TCP 5000 |
| Acceso desde el cliente mediante NodePort | TCP 30007 |

## Archivos principales

```text
.
├── client/
│   ├── client_example.py
│   └── rpc_client.py
├── common/
│   └── protocol.py
├── server/
│   ├── procedures.py
│   ├── rpc_server.py
│   └── server.py
├── tests/
│   ├── test_rpc.py
│   └── test_security.py
├── Dockerfile
├── deployment.yaml
├── service.yaml
├── prueba_carga.py
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

| Archivo | Responsabilidad |
|---|---|
| `Dockerfile` | Preparar la imagen con `server/` y `common/` y arrancar `server.server`. |
| `deployment.yaml` | Definir la imagen, las etiquetas y las tres réplicas. |
| `service.yaml` | Asociar el NodePort 30007 con el puerto 5000 de los pods. |
| `prueba_carga.py` | Ejecutar las llamadas concurrentes y mostrar aciertos, errores y tiempo total. |

## Tecnologías

Python 3.13, biblioteca estándar de Python, Docker, Docker Hub, Kubernetes, kubectl y AWS EC2. El código RPC no necesita paquetes externos.

## Ejecución con Docker

Descargar el proyecto:

```bash
git clone https://github.com/chiissuu/psdi-practica2-kubernetes.git
cd psdi-practica2-kubernetes
```

Con Docker instalado y en ejecución, construir y arrancar el contenedor:

```bash
docker build -t rpc-server:1.1 .
docker run --rm --name rpc-server -p 5000:5000 rpc-server:1.1
```

Desde otra terminal, en la raíz del proyecto:

```bash
python -c "from client.rpc_client import RPCClient; print(RPCClient('127.0.0.1', 5000).call('sumar', 4, 7))"
```

El resultado esperado es `11`. Para detener el contenedor, pulsar Ctrl+C en la terminal donde se está ejecutando.

## Despliegue en Kubernetes

Se necesita un clúster ya configurado y un contexto de kubectl con acceso a él. El manifiesto referencia `chiisuuu/rpc-server:1.1`, que incorpora los límites de seguridad. Antes de aplicarlo, construir y publicar esa versión desde el ordenador con Docker:

```bash
docker build -t chiisuuu/rpc-server:1.1 .
docker login
docker push chiisuuu/rpc-server:1.1
```

Estos comandos requieren acceso a ese repositorio de Docker Hub. Para utilizar otra cuenta o imagen, actualizar también `image` en `deployment.yaml`. Subir el código a GitHub no construye ni publica la imagen automáticamente.

Desde la carpeta con los manifiestos, en el nodo de control:

```bash
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl -n default rollout status deployment/rpc-server --timeout=300s
kubectl -n default get deployment rpc-server
kubectl -n default get pods -l app=rpc-server -o wide
kubectl -n default get service rpc-service
```

El Deployment debe mostrar `3/3` réplicas disponibles. Para acceder desde el ordenador local, permitir TCP 30007 desde la IP del cliente en el grupo de seguridad del nodo utilizado.

Sustituir `IP_PUBLICA_DEL_NODO` por la dirección real y ejecutar desde el ordenador local:

```bash
python -c "from client.rpc_client import RPCClient; print(RPCClient('IP_PUBLICA_DEL_NODO', 30007).call('sumar', 4, 7))"
```

Para observar qué pods reciben las llamadas:

```bash
kubectl -n default logs -l app=rpc-server --prefix=true --tail=100
```

## Prueba de carga

Actualizar `HOST` en `prueba_carga.py` con la IP del nodo utilizado. El script ya configura:

| Parámetro | Valor |
|---|---|
| Peticiones totales | 12 |
| Concurrencia máxima del cliente | 6 |
| Procedimiento por llamada | `tarea_lenta(2)` |
| Timeout del cliente | 30 segundos |
| Hilos trabajadores por servidor | 2 |

Primero, desde el nodo de control:

```bash
kubectl -n default scale deployment/rpc-server --replicas=1
kubectl -n default rollout status deployment/rpc-server --timeout=300s
kubectl -n default get pods -l app=rpc-server -o wide
```

Esperar a que quede solo un pod activo y terminen los que se están eliminando. Después, desde el ordenador local:

```bash
python -B prueba_carga.py
```

Volver al nodo de control y preparar tres réplicas:

```bash
kubectl -n default scale deployment/rpc-server --replicas=3
kubectl -n default rollout status deployment/rpc-server --timeout=300s
kubectl -n default get pods -l app=rpc-server -o wide
```

Repetir `python -B prueba_carga.py` desde el ordenador local, sin cambiar sus parámetros.

### Resultados documentados

| Réplicas | Peticiones correctas | Errores | Tiempo total |
|---|---|---|---|
| 1 | 12 | 0 | 12,89 segundos |
| 3 | 12 | 0 | 6,46 segundos |

Estos tiempos corresponden a la ejecución original recogida en la memoria, con la imagen 1.0. No son mediciones de la versión 1.1. Con tres réplicas, el tiempo se redujo aproximadamente a la mitad para esa carga. El reparto de conexiones y las esperas influyen en el resultado; disponer de tres réplicas no garantiza una reducción exacta a un tercio.

`kubectl scale` cambia el recurso del clúster, pero no modifica el YAML local. Volver a aplicar `deployment.yaml` restablece sus tres réplicas.

## Autorreparación

Con tres réplicas disponibles, obtener el nombre de un pod y eliminarlo desde el nodo de control:

```bash
kubectl -n default get pods -l app=rpc-server
kubectl -n default delete pod NOMBRE_DEL_POD
kubectl -n default get pods -l app=rpc-server -w
```

Sustituir `NOMBRE_DEL_POD` por uno de los nombres mostrados. Kubernetes crea un pod nuevo para mantener las tres réplicas deseadas. Pulsar Ctrl+C para terminar la observación.

En la prueba de la práctica se recuperaron las tres réplicas y una nueva llamada a `sumar(4, 7)` devolvió `11` utilizando el mismo punto de acceso.

## Límites de seguridad

Se mantienen el protocolo TCP/JSON, las tres réplicas y el NodePort 30007:

- Cada servidor acepta hasta 20 conexiones entre las atendidas y las que esperan.
- La recepción completa de una petición tiene un plazo de diez segundos y un máximo de 64 KiB.
- Las operaciones aceptan números entre -1.000.000 y 1.000.000, exponentes entre -100 y 100 y tareas de espera de hasta diez segundos.
- El contenedor utiliza UID y GID 10001, sin root ni escalada de privilegios.
- Cada pod solicita 100m de CPU y 64 MiB de memoria y tiene límites de 500m de CPU y 128 MiB.

La prueba de carga conserva sus doce peticiones, seis llamadas concurrentes y tareas de dos segundos. El acceso al NodePort debe seguir restringido a la IP del cliente.

## Pruebas del código RPC

```bash
python -m unittest discover -s tests -v
```

Las dos pruebas originales comprueban el protocolo y el dispatcher heredados de P1. Las ocho pruebas adicionales de `test_security.py` comprueban los límites y que las operaciones de la práctica siguen funcionando. El despliegue, el reparto entre pods, la prueba de carga y la sustitución de un pod se comprobaron por separado en el clúster durante la práctica.

## Material de clase y licencia

El servidor parte del proyecto de [P1: sistema RPC](https://github.com/chiissuu/psdi-practica1-rpc), desarrollado sobre la plantilla de la asignatura. Las direcciones del laboratorio pueden cambiar o dejar de estar disponibles.

El código desarrollado se distribuye bajo la [licencia MIT](LICENSE). Los materiales, imágenes base y recursos de terceros conservan sus propias licencias.

## Autor

Jesús León Romero — [chiissuu](https://github.com/chiissuu).
