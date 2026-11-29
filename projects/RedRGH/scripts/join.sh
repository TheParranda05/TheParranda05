#!/usr/bin/env bash
# Protocolo de admisión de un nodo/wallet a la red RGH.
#
# MultiChain exige que un administrador conceda `connect` (y `send`/`receive`)
# a la dirección del nuevo participante ANTES de que éste pueda sincronizar.
# El primer arranque de `multichaind` imprime esa dirección y termina; aquí se
# captura, se publica en el volumen compartido /bootstrap y se espera a que el
# nodo semilla (node1) escriba el marcador de concesión.

ensure_identity() {
  local out rc addr i
  if [[ ! -f /data/.rgh-address ]]; then
    log "solicitando admisión a la red (semilla node1:8571)"
    for ((i = 1; i <= 30; i++)); do
      set +e
      out="$(timeout 90 multichaind "${CHAIN_NAME}@node1:8571" -datadir=/data 2>&1)"
      rc=$?
      set -e
      printf '%s\n' "${out}" | tail -n 12
      addr="$(printf '%s' "${out}" | grep -oE 'grant [1-9A-HJ-NP-Za-km-z]+' | head -n 1 | awk '{print $2}' || true)"
      if [[ -n "${addr:-}" ]]; then
        printf '%s' "${addr}" > /data/.rgh-address
        chmod 600 /data/.rgh-address
        break
      fi
      log "semilla aún no disponible (rc=${rc}); reintento ${i}/30"
      sleep 3
    done
  fi

  if [[ ! -f /data/.rgh-address ]]; then
    log "ERROR: no se pudo obtener una dirección de la cadena"
    return 1
  fi

  local identity
  identity="$(cat /data/.rgh-address)"
  mkdir -p /bootstrap/requests /bootstrap/granted

  if [[ ! -f "/bootstrap/granted/${SERVICE_NAME}.json" ]]; then
    jq -n \
      --arg name "${SERVICE_NAME}" \
      --arg address "${identity}" \
      --arg role "${ROLE:-wallet}" \
      --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
      '{name:$name,address:$address,role:$role,requested_at:$ts}' \
      > "/bootstrap/requests/${SERVICE_NAME}.json.tmp"
    mv "/bootstrap/requests/${SERVICE_NAME}.json.tmp" "/bootstrap/requests/${SERVICE_NAME}.json"
    log "dirección ${identity} publicada en /bootstrap/requests/${SERVICE_NAME}.json"
  fi
}

wait_grant() {
  local i
  log "esperando concesión de permisos del administrador"
  for ((i = 1; i <= 300; i++)); do
    if [[ -f "/bootstrap/granted/${SERVICE_NAME}.json" ]]; then
      log "permisos concedidos: $(cat "/bootstrap/granted/${SERVICE_NAME}.json")"
      return 0
    fi
    sleep 2
  done
  log "ERROR: timeout esperando grant"
  return 1
}

start_join_daemon() {
  local i
  for ((i = 1; i <= 90; i++)); do
    if rpc_ok getinfo; then
      return 0
    fi
    if multichaind "${CHAIN_NAME}@node1:8571" -datadir=/data -daemon >/tmp/join-daemon.log 2>&1; then
      log "demonio iniciado"
    fi
    if wait_rpc 3; then
      return 0
    fi
    sleep 2
  done
  log "ERROR: el demonio no respondió tras la admisión"
  tail -n 20 /tmp/join-daemon.log || true
  return 1
}

join_network() {
  ensure_identity
  wait_grant
  start_join_daemon
  wait_rpc 240 || {
    log "ERROR: RPC no disponible"
    return 1
  }
  log "unido a la cadena; altura local=$(rpc getblockcount)"
}
