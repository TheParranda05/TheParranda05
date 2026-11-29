# Red RGH

Proyecto de blockchain para crear una red privada con MultiChain y hacer transferencias
entre dos wallets: Alice y Bob. La red tiene cinco nodos y un activo llamado RGH.

La interfaz permite consultar el saldo, enviar RGH y ver las transacciones confirmadas.
Está hecha con HTML, CSS y JavaScript; la API usa Python y FastAPI.

## Capturas

| Alice | Bob |
| --- | --- |
| ![Wallet de Alice](docs/img/wallet-alice.png) | ![Wallet de Bob](docs/img/wallet-bob.png) |

Capturas del 19 de noviembre de 2026. Al crear otra red cambian las direcciones y los saldos.

## Qué incluye

- Cinco nodos MultiChain y dos wallets con sus propias claves.
- Emisión de 1.000.000 RGH, sin decimales ni emisión adicional.
- Envío con revisión de dirección y cantidad antes de confirmar.
- Historial de movimientos, QR de la dirección y firma de mensajes.
- Docker Compose para levantar los servicios.

## Cómo funciona

![Nodos y wallets de la red](docs/img/topologia.png)

`node1` crea la cadena y concede los permisos. Los otros cuatro nodos se conectan a él.
Alice y Bob también mantienen una copia de la cadena, pero no tienen permiso para minar.
Cada wallet se comunica con su nodo mediante JSON-RPC.

Todo se ejecuta en el mismo equipo con Docker.

## Cómo ejecutarlo

Necesitas Docker con Compose v2, Python 3.9+, Make y Bash. En Windows puedes usar WSL2.
En Mac con Apple Silicon, Docker ejecuta los nodos mediante emulación amd64.

Desde esta carpeta, con Docker abierto:

```bash
make up
```

La primera vez descarga MultiChain 2.3.3, verifica el archivo, genera las credenciales y
construye las imágenes. Después puedes abrir:

- Alice: <http://127.0.0.1:8091>
- Bob: <http://127.0.0.1:8092>
- API: <http://127.0.0.1:8091/docs>

Para probar la transferencia:

```bash
make demo       # Envía 250.000 RGH de Alice a Bob
make verify     # Comprueba el estado de la red
make down       # Detiene los contenedores sin borrar los datos
```

En una red nueva, la demo deja 750.000 RGH en Alice y 250.000 en Bob.

`make reset` borra los datos y las claves de la red. Úsalo solo para empezar de cero.
No ejecutes dos copias al mismo tiempo: usan los mismos nombres y puertos.

## Pruebas

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r wallets/requirements-dev.txt
make test PYTHON="$PWD/.venv/bin/python"
node --test wallets/tests/test_ui.cjs
```

El último comando necesita Node.js 18+. Estas pruebas usan datos de prueba, sin levantar
la blockchain. Revisan cantidades, saldos, direcciones y la confirmación del envío.
Los resultados están en [docs/VALIDACION.md](docs/VALIDACION.md).

## Carpetas

| Carpeta | Contenido |
| --- | --- |
| `wallets/` | API, interfaz web, CLI y pruebas |
| `infra/` | Dockerfiles y configuración de los siete contenedores |
| `scripts/` | Inicio de la red, emisión, transferencia y verificación |
| `docs/` | Capturas y documentación |
| `factory/` | Material del proceso de desarrollo con asistencia de IA |

## Notas

Es un proyecto académico para uso local. La API de envío no tiene inicio de sesión y
los respaldos contienen las claves sin cifrar. No lo expongas a internet ni subas
`infra/.env` o `wallet.dat`. Más información en [SECURITY.md](SECURITY.md).

Proyecto de Johan Nicolás Parra Chavarro, realizado con apoyo de IA.

Referencias: [MultiChain](https://www.multichain.com/download-community/) y
[MiPrimerProyectoAndroid de Korvantdev](https://github.com/Korvantdev/MiPrimerProyectoAndroid)
como referencia para organizar este README.
