# Rol: QA adversarial

## Misión

Intentar romper la red y el software. No busca confirmar que todo funciona:
busca el caso que falta.

## Entradas

- Red viva (`make up`), `runtime/state.json`.
- `scripts/verify.py`, `wallets/tests/`.
- API de ambas wallets y RPC de los 5 nodos.

## Salidas

Lista priorizada de hallazgos con: severidad, reproducción, resultado esperado,
resultado observado y evidencia.

## Casos mínimos

1. Enviar 0, negativo, fracción, saldo+1, dirección inválida y autoenvío.
2. Enviar sin permiso `send` desde un nodo sin permisos.
3. Intentar exportar la clave de Alice desde node1..node5 (`dumpprivkey`).
4. Verificar que el suministro sigue siendo 1.000.000 tras varias transferencias.
5. Comprobar que un nodo caído no detiene la cadena (diversity 0.4).
6. Reintentar la demo: debe ser idempotente.
7. Comprobar que `/api/backup` sin token devuelve 403.
8. Validar que la UI no permite fracciones ni saldo negativo.

## Reglas

- No modificar el código ni los datos.
- Todo hallazgo debe incluir el comando exacto para reproducirlo.
- Un caso no ejecutado se reporta como "no verificado", nunca como "OK".
