#!/usr/bin/env bash
# Entrypoint de las 2 wallets externas: demonio MultiChain propio (sin minería)
# + API/UI web del software de wallet RGH.

set -euo pipefail
source /scripts/lib.sh
source /scripts/join.sh

SERVICE_NAME="${SERVICE_NAME:?SERVICE_NAME es obligatorio}"
CHAIN_NAME="${CHAIN_NAME:-rghchain}"
RPC_PASSWORD="${RPC_PASSWORD:?RPC_PASSWORD es obligatorio}"

write_conf
join_network

# Suscripción al activo RGH cuando exista (necesaria para listassettransactions).
(
  for _ in $(seq 1 180); do
    if rpc listassets '["RGH"]' 2>/dev/null | jq -e 'length > 0' >/dev/null 2>&1; then
      rpc subscribe '["RGH"]' >/dev/null 2>&1 || true
      log "suscripción al activo RGH completada"
      break
    fi
    sleep 5
  done
) &

log "iniciando software de wallet en :8080 (${WALLET_NAME:-RGH Wallet})"
exec uvicorn rghwallet.web:app \
  --host 0.0.0.0 \
  --port 8080 \
  --log-level info
