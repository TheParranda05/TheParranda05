#!/usr/bin/env bash
# Funciones comunes para los contenedores de la red RGH.
# Se carga con `source /scripts/lib.sh` desde los entrypoints.

set -euo pipefail

CHAIN_NAME="${CHAIN_NAME:-rghchain}"
RPC_USER="${RPC_USER:-rghrpc}"
RPC_PORT="${RPC_PORT:-8570}"
RPC_URL="http://127.0.0.1:${RPC_PORT}/"

log() {
  printf '[%s] [%s] %s\n' "$(date -u +%H:%M:%S)" "${SERVICE_NAME:-rgh}" "$*"
}

# rpc <metodo> <params-json>
# Ejemplo: rpc getinfo '[]'  |  rpc grant '["1abc...","connect,send,receive"]'
rpc() {
  local method="$1"
  local params="${2:-[]}"
  curl -sf --max-time 20 \
    --user "${RPC_USER}:${RPC_PASSWORD}" \
    -H 'content-type: application/json' \
    --data "{\"jsonrpc\":\"1.0\",\"id\":\"rgh\",\"method\":\"${method}\",\"params\":${params}}" \
    "${RPC_URL}"
}

rpc_ok() {
  rpc "${1:-getinfo}" "${2:-[]}" >/dev/null 2>&1
}

wait_rpc() {
  local tries="${1:-120}"
  local i
  for ((i = 1; i <= tries; i++)); do
    if rpc_ok getinfo; then
      return 0
    fi
    sleep 1
  done
  return 1
}

write_conf() {
  mkdir -p "/data/${CHAIN_NAME}"
  cat > "/data/${CHAIN_NAME}/multichain.conf" <<EOF
rpcuser=${RPC_USER}
rpcpassword=${RPC_PASSWORD}
rpcallowip=0.0.0.0/0
rpcbind=0.0.0.0
rpcport=${RPC_PORT}
port=8571
EOF
  chmod 600 "/data/${CHAIN_NAME}/multichain.conf"
}

wait_for_height() {
  local target="$1"
  local tries="${2:-180}"
  local i height
  for ((i = 1; i <= tries; i++)); do
    height="$(rpc getblockcount 2>/dev/null || echo 0)"
    if [[ "${height:-0}" -ge "${target}" ]]; then
      return 0
    fi
    sleep 1
  done
  return 1
}
