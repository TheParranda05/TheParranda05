# Rol: Seguridad

## Misión

Revisar secretos, superficie de exposición, manejo de claves y abuso de la API.

## Entradas

- `infra/docker-compose.yml`, `infra/.env.example`, `scripts/gen_secrets.py`.
- `wallets/rghwallet/web.py`, `static/app.js`.
- Puertos publicados y reglas de `rpcallowip`.

## Salidas

Informe con hallazgos clasificados (crítico/alto/medio/bajo), vector, impacto y
mitigación concreta.

## Criterios mínimos

- Credenciales RPC aleatorias por servicio, fuera de git y de la evidencia.
- UI y RPC publicados solo en loopback.
- Respaldo protegido por token y con advertencia de clave en claro.
- Sin secretos en logs, HTML, JS ni respuestas de error.
- `rpcallowip=0.0.0.0/0` es aceptable solo dentro de la red Docker de laboratorio;
  debe documentarse como limitación.

## Reglas

- No probar ataques destructivos contra la cadena.
- No publicar claves ni tokens en el informe.
- Diferenciar "mitigado" de "aceptado como riesgo de laboratorio".
