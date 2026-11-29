#!/usr/bin/env bash
# Vigilante de admisiones del nodo semilla.
# Lee /bootstrap/requests/*.json, concede permisos con la API de MultiChain y
# publica /bootstrap/granted/<servicio>.json como acuse verificable.

set -uo pipefail
source /scripts/lib.sh

mkdir -p /bootstrap/granted /bootstrap/requests
log "vigilante de permisos activo (admin=${SERVICE_NAME})"

while true; do
  shopt -s nullglob
  for f in /bootstrap/requests/*.json; do
    name="$(jq -r '.name // empty' "${f}" 2>/dev/null || true)"
    [[ -n "${name}" ]] || continue
    [[ -f "/bootstrap/granted/${name}.json" ]] && continue

    address="$(jq -r '.address' "${f}")"
    role="$(jq -r '.role // "wallet"' "${f}")"
    perms="connect,send,receive"
    if [[ "${role}" == "node" ]]; then
      perms="connect,send,receive,mine"
    fi

    if txid="$(rpc grant "[\"${address}\",\"${perms}\"]" | jq -r '. // empty' 2>/dev/null)" && [[ -n "${txid}" ]]; then
      jq -n \
        --arg name "${name}" \
        --arg address "${address}" \
        --arg permissions "${perms}" \
        --arg txid "${txid}" \
        --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        '{name:$name,address:$address,permissions:$permissions,grant_txid:$txid,granted_at:$ts}' \
        > "/bootstrap/granted/${name}.json.tmp"
      mv "/bootstrap/granted/${name}.json.tmp" "/bootstrap/granted/${name}.json"
      log "grant ${name} (${role}) -> ${perms} tx=${txid}"
    else
      log "grant falló para ${name} (${address}); se reintentará"
    fi
  done
  sleep 2
done
