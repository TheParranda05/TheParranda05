# Red RGH · Blockchain permissionada y wallets

Laboratorio académico que conecta **5 nodos MultiChain** y **2 wallets independientes**
para emitir y transferir un activo llamado **RGH**. Incluye una aplicación web en español,
API REST con FastAPI, cliente de terminal y comprobaciones de la red.

![Wallet de Alice: saldo, envío y actividad](docs/img/wallet-alice.png)

Las capturas corresponden a la ejecución original del laboratorio, del 19 de noviembre
de 2026. Son ilustrativas; los saldos y las direcciones cambian al crear una red nueva.

## Funciones e implementación

| Función | Implementación |
| --- | --- |
| Red privada con permisos | MultiChain 2.3.3 Community, cinco nodos con minería |
| Activo propio | Emisión inicial de 1.000.000 RGH; unidades enteras, sin reemisión |
| Alice y Bob | Dos nodos-wallet con almacenamiento y claves separados |
| Envío en dos pasos | Revisión de destino e importe antes de confirmar |
| Validación | Rechaza fracciones, valores no finitos, autoenvío y saldo insuficiente |
| Actividad | Historial con entradas, salidas y confirmaciones |
| Herramientas | QR, firma y verificación de mensajes, respaldo protegido por token |
| Operación | Docker Compose y comandos `make` |
| Pruebas | Servicio, API y regresiones de la interfaz; workflow de GitHub Actions |

## Capturas

| Alice | Bob |
| --- | --- |
| ![Alice](docs/img/wallet-alice.png) | ![Bob](docs/img/wallet-bob.png) |

La interfaz utiliza HTML, CSS y JavaScript sin frameworks ni servicios CDN.
El backend consulta el nodo MultiChain de cada wallet mediante JSON-RPC.

## Arquitectura

![Topología del laboratorio](docs/img/topologia.png)

```mermaid
flowchart LR
  subgraph Consenso[Red permissionada]
    N1[node1 · semilla y administrador]
    N2[node2] --- N1
    N3[node3] --- N1
    N4[node4] --- N1
    N5[node5] --- N1
  end
  A[Alice · nodo-wallet] --- N1
  B[Bob · nodo-wallet] --- N1
  WA[Web y API · 8091] --> A
  WB[Web y API · 8092] --> B
```

Las wallets mantienen una copia de la cadena y sus propias claves; no tienen permiso de
minería. Los permisos se asignan a direcciones. Todos los contenedores viven en el mismo
host: este laboratorio no demuestra tolerancia a la pérdida de ese host.

## Cómo ejecutar

Requisitos: Docker Desktop o Docker Engine con Compose v2, Python 3.9+, `make` y Bash.
En Windows utiliza WSL2. Reserva unos 4 GB de RAM para Docker. La imagen del nodo usa
Linux amd64; Apple Silicon requiere emulación.

Desde la carpeta del proyecto:

```bash
make up
```

El comando descarga MultiChain de su sitio oficial, comprueba el SHA-256 fijado por el
proyecto, genera credenciales locales, construye las imágenes e inicia la red.
No necesitas copiar contraseñas ni descargar un binario de este repositorio.

- **Alice:** <http://127.0.0.1:8091>
- **Bob:** <http://127.0.0.1:8092>
- **Documentación de la API:** <http://127.0.0.1:8091/docs>

```bash
make demo     # Envía 250.000 RGH de laboratorio de Alice a Bob
make verify   # Comprueba la red y guarda evidencia local
make ps       # Estado de contenedores
make down     # Detiene la red y conserva los volúmenes
```

En una red nueva, después de la demo Alice conserva 750.000 RGH y Bob recibe 250.000 RGH.
El suministro total permanece en 1.000.000. Estos activos son parte del ejercicio local.

`make reset` elimina los volúmenes y el estado de esta red, incluidas sus claves.
Úsalo únicamente cuando quieras empezar el laboratorio de cero. Los nombres de
contenedores y puertos son fijos: no ejecutes dos copias simultáneamente.

## Pruebas

La suite usa RPC simulado: no envía activos ni necesita Docker.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r wallets/requirements-dev.txt
make test PYTHON="$PWD/.venv/bin/python"
node --test wallets/tests/test_ui.cjs
```

Node.js 18+ solo es necesario para las pruebas de JavaScript. Sin dependencias Python,
`make test` ejecuta el servicio y CLI, y omite las pruebas HTTP indicando el motivo.

Casos cubiertos:

- Importes válidos, saldo exacto, saldo insuficiente y destino inválido.
- Rechazo de `NaN`, infinitos, fracciones y entradas no numéricas.
- Preservación de precisión al leer cantidades desde CLI y API.
- Una modificación al formulario obliga a revisar otra vez el envío.
- El envío conserva exactamente el destino, cantidad y comentario revisados.
- Consulta del saldo, historial y rechazo de respaldo sin token.

Consulta [la validación de esta versión](docs/VALIDACION.md). La prueba de integración
con los siete contenedores se ejecuta por separado con `make verify`.

## API y terminal

| Ruta | Función |
| --- | --- |
| `GET /api/overview` | Saldo, dirección, cadena y pares |
| `GET /api/history?limit=50` | Actividad de la wallet |
| `POST /api/send` | Enviar `{to, amount, comment}` |
| `GET /api/tx/{txid}` | Consultar confirmaciones |
| `POST /api/sign` | Firmar un mensaje |
| `POST /api/verify` | Verificar una firma |
| `GET /api/qr.svg` | QR de la dirección |
| `GET /api/backup` | Respaldo; requiere cabecera `X-Backup-Token` |

Para conservar decimales exactos al validar una petición, `amount` puede enviarse como
cadena, por ejemplo `"1000"`. El activo solo admite unidades enteras.

```bash
docker compose -f infra/docker-compose.yml exec wallet-alice rgh-wallet status
docker compose -f infra/docker-compose.yml exec wallet-bob rgh-wallet balance
docker compose -f infra/docker-compose.yml exec wallet-alice rgh-wallet history --limit 10
```

## Estructura

```text
RedRGH/
├── .github/workflows/tests.yml  # Pruebas automáticas
├── infra/                      # Dockerfiles y Compose
├── scripts/                    # Descarga, arranque, emisión, demo y verificación
├── wallets/
│   ├── rghwallet/               # RPC, servicio, API, CLI y frontend
│   └── tests/                  # Pruebas Python y JavaScript
├── docs/                       # Capturas, diagramas y validación
├── factory/                    # Roles y workflow del proceso académico
├── Makefile
└── README.md
```

`runtime/`, `evidence/`, credenciales y archivos `wallet.dat` se generan localmente y
están excluidos de Git. La memoria académica original y sus herramientas de maquetación
no forman parte de esta edición del portafolio.

## Alcance y límites

Este proyecto es un **laboratorio local**, no una wallet de producción. Los puertos se
publican únicamente en `127.0.0.1`. El envío y la firma no tienen autenticación de usuario;
no expongas la API a una red pública. El respaldo contiene claves privadas sin cifrar.
Consulta [los límites de seguridad](SECURITY.md).

La descarga de MultiChain está fijada a 2.3.3 y se valida contra el archivo de referencia
del proyecto. Ese checksum garantiza consistencia, no reemplaza una firma del proveedor.
Las dependencias heredadas requieren revisión antes de cualquier despliegue externo.

## Solución de problemas

| Problema | Qué revisar |
| --- | --- |
| Puerto ocupado | Cierra otra instancia de RGH; consulta los puertos en Compose |
| Docker no responde | Inicia Docker Desktop antes de `make up` |
| Activo todavía no emitido | Ejecuta `make init` y revisa `make logs` |
| Cambio de código no visible | `make up` reconstruye la imagen de wallet |
| Fallo al descargar MultiChain | Revisa internet; no omitas la validación SHA-256 |
| Credenciales cambiadas | No sobrescribas `.env` de una red existente: los volúmenes conservan su configuración |

## Créditos y referencias

Proyecto académico de Johan Nicolás Parra Chavarro, desarrollado con asistencia de IA.
La carpeta `factory/` conserva el diseño del proceso de roles y revisiones; no es un
requisito para ejecutar la aplicación ni una certificación de seguridad.

La organización del README toma como referencia
[MiPrimerProyectoAndroid](https://github.com/Korvantdev/MiPrimerProyectoAndroid).
El código e imágenes de Android no se reutilizan.

- [MultiChain Community: instalación](https://www.multichain.com/download-community/)
- [API JSON-RPC](https://www.multichain.com/developers/json-rpc-api/)
- [Permisos](https://www.multichain.com/developers/permissions-management/)
- [Activos nativos](https://www.multichain.com/developers/native-assets/)

MultiChain y las dependencias conservan sus licencias respectivas. Sus binarios no se
redistribuyen en este repositorio.
