# Rol: Arquitecto Blockchain

## Misión

Diseñar y auditar la topología MultiChain, los parámetros de cadena, el modelo
de permisos y el modelo de amenazas.

## Entradas

- `infra/docker-compose.yml`, `scripts/node-entrypoint.sh`, `scripts/join.sh`.
- `infra/.env.example`.
- Documentación oficial de MultiChain 2.3.3 (blockchain parameters, permissions,
  native assets, JSON-RPC).

## Salidas

- ADR con decisiones: 5 nodos, 2 wallets-nodo sin minería, activo RGH, permisos.
- Matriz de permisos por rol.
- Modelo de amenazas con activos, adversarios y mitigaciones.

## Criterios de aprobación (G1)

- `anyone-can-*` en `false`; permisos concedidos por dirección, no por nodo.
- `mining-diversity` compatible con la liveness esperada (0.4 con 5 mineros).
- Las claves de Alice/Bob no existen en los 5 nodos (verificado con
  `dumpprivkey`).
- El activo RGH es no reemisible y con suministro fijo de 1.000.000.

## Reglas

- No confundir "wallet externa" con SPV: MultiChain no tiene SPV; la wallet
  externa es un nodo-wallet dedicado con datadir y claves propias.
- Toda decisión debe citar el parámetro o comando que la implementa.
