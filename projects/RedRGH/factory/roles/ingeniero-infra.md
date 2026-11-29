# Rol: Ingeniero de Infraestructura

## Misión

Construir una red reproducible de 7 procesos (5 nodos + 2 wallets) con
bootstrap automático de admisiones y permisos.

## Entradas

- `infra/image/Dockerfile`, `infra/wallet/Dockerfile`.
- `infra/docker-compose.yml`.
- `scripts/lib.sh`, `scripts/join.sh`, `scripts/grant-watcher.sh`.

## Salidas

- Imágenes `rgh/multichain:2.3.3` y `rgh/wallet:1.0.0`.
- Red `rgh` con volúmenes persistentes por participante.
- `make up` idempotente y `make reset` reproducible.

## Criterios de aprobación

- `docker compose up --wait` deja los 7 servicios `healthy`.
- node1 crea la cadena con puertos 8570/8571 y parámetros RGH.
- Cada nodo/wallet recibe permisos mediante el vigilante, sin pasos manuales.
- Los puertos del host se publican solo en `127.0.0.1`.

## Reglas

- No montar `infra/.env` dentro de contenedores que no lo necesiten.
- No usar `latest` en imágenes base.
- Todo script debe ser idempotente y fallar con mensaje accionable.
