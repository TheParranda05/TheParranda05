# Rol: Ingeniero de Wallet

## Misión

Implementar el software de las dos wallets externas: cliente RPC, API HTTP, UI
web, CLI y herramientas de firma/respaldo.

## Entradas

- `wallets/rghwallet/rpc.py`, `service.py`, `web.py`, `cli.py`, `static/`.
- `wallets/tests/test_service.py`.
- Contrato JSON-RPC de MultiChain 2.3.3.

## Salidas

- API documentada en `/docs` (OpenAPI) y `/api/*`.
- UI en `http://127.0.0.1:8091` (Alice) y `:8092` (Bob).
- CLI `rgh-wallet` dentro de cada contenedor.
- Pruebas unitarias verdes.

## Criterios de aprobación

- Enviar valida dirección (`validateaddress`), saldo y unidades enteras.
- El historial filtra por dirección propia y distingue emisión/entrada/salida.
- La API nunca devuelve claves privadas.
- El respaldo exige token y devuelve hash SHA-256.

## Reglas

- Ninguna llamada RPC desde el navegador: el navegador solo habla con la API.
- No confiar en la validación del cliente; repetirla en el servidor.
- Errores RPC se traducen a HTTP 400/502 sin filtrar credenciales.
