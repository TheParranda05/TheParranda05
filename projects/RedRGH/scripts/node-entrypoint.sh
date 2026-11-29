#!/usr/bin/env bash
# Entrypoint de los 5 nodos de consenso.
# node1 = semilla + administrador + minero; node2..node5 = mineros.

set -euo pipefail
source /scripts/lib.sh
source /scripts/join.sh

SERVICE_NAME="${SERVICE_NAME:?SERVICE_NAME es obligatorio}"
ROLE="${ROLE:-node}"
CHAIN_NAME="${CHAIN_NAME:-rghchain}"
RPC_PASSWORD="${RPC_PASSWORD:?RPC_PASSWORD es obligatorio}"
CHAIN_DIR="/data/${CHAIN_NAME}"

write_conf

if [[ "${ROLE}" == "seed" ]]; then
  if [[ ! -f "${CHAIN_DIR}/params.dat" ]]; then
    log "creando cadena permissionada ${CHAIN_NAME}"
    multichain-util create "${CHAIN_NAME}" -datadir=/data \
      -default-network-port=8571 \
      -default-rpc-port=8570 \
      -chain-description="${CHAIN_DESCRIPTION:-Red RGH - 5 nodos permissionados, token RGH 1.000.000}" \
      -target-block-time="${TARGET_BLOCK_TIME:-5}" \
      -mining-diversity="${MINING_DIVERSITY:-0.4}" \
      -mining-turnover="${MINING_TURNOVER:-0.2}" \
      -setup-first-blocks="${SETUP_FIRST_BLOCKS:-120}" \
      -initial-block-reward=0 \
      -anyone-can-connect=false \
      -anyone-can-send=false \
      -anyone-can-receive=false \
      -anyone-can-create=false \
      -anyone-can-issue=false \
      -anyone-can-mine=false \
      -anyone-can-activate=false \
      -anyone-can-admin=false
  fi

  if ! rpc_ok getinfo; then
    multichaind "${CHAIN_NAME}" -datadir=/data -daemon
  fi
  wait_rpc 180 || {
    log "ERROR: RPC del nodo semilla no disponible"
    exit 1
  }
  log "nodo semilla listo; altura=$(rpc getblockcount)"
  /scripts/grant-watcher.sh &
  log "vigilante de permisos lanzado"
else
  join_network
fi

cleanup() {
  log "deteniendo nodo"
  rpc stop >/dev/null 2>&1 || true
}
trap cleanup TERM INT

while true; do
  sleep 30
done
