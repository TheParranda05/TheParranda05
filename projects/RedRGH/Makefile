SHELL := /bin/bash
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
COMPOSE := cd "$(ROOT)/infra" && docker compose
PYTHON ?= python3
DOCX_PYTHON ?= python3
BUILD := DOCKER_BUILDKIT=0 docker build --platform linux/amd64

.DEFAULT_GOAL := help

.PHONY: help secrets images image-multichain image-wallet up init demo verify evidence test logs ps down reset clean download

help:
	@echo "Red RGH — MultiChain 2.3.3 · 5 nodos + 2 wallets externas"
	@echo ""
	@echo "  make up        Construye imágenes, levanta la red y emite 1.000.000 RGH"
	@echo "  make demo      Transferencia real Alice -> Bob (250.000 RGH)"
	@echo "  make verify    Comprobaciones de aceptación + evidencias"
	@echo "  make test      Pruebas unitarias del software de wallet"
	@echo "  make ps        Estado de los 7 contenedores"
	@echo "  make logs      Logs en vivo"
	@echo "  make down      Detiene la red (conserva volúmenes)"
	@echo "  make reset     Elimina volúmenes, estado y evidencias de ejecución"
	@echo "  make secrets   Genera credenciales RPC aleatorias"
	@echo ""
	@echo "  UIs: http://127.0.0.1:8091 (Alice) · http://127.0.0.1:8092 (Bob)"

secrets:
	@$(PYTHON) "$(ROOT)/scripts/gen_secrets.py"

image-multichain: download
	@docker image inspect rgh/multichain:2.3.3 >/dev/null 2>&1 || \
		(cd "$(ROOT)/infra/image" && $(BUILD) -t rgh/multichain:2.3.3 .)

image-wallet:
	@$(BUILD) -t rgh/wallet:1.0.0 -f "$(ROOT)/infra/wallet/Dockerfile" "$(ROOT)"

download:
	@$(PYTHON) "$(ROOT)/scripts/download_multichain.py"

images: image-multichain image-wallet

up: secrets images
	@mkdir -p "$(ROOT)/runtime/bootstrap/requests" "$(ROOT)/runtime/bootstrap/granted"
	@$(COMPOSE) up -d --wait --wait-timeout 360
	@$(PYTHON) "$(ROOT)/scripts/bootstrap_chain.py"

init:
	@$(PYTHON) "$(ROOT)/scripts/bootstrap_chain.py"

demo:
	@$(PYTHON) "$(ROOT)/scripts/demo_transfer.py"

verify:
	@$(PYTHON) "$(ROOT)/scripts/verify.py"

evidence: verify

test:
	@PYTHONPATH="$(ROOT)/wallets" $(PYTHON) -m unittest discover -s "$(ROOT)/wallets/tests" -v

ps:
	@$(COMPOSE) ps

logs:
	@$(COMPOSE) logs -f --tail=120

down:
	@$(COMPOSE) down --remove-orphans

reset:
	@$(COMPOSE) down -v --remove-orphans
	@rm -rf "$(ROOT)/runtime/bootstrap" "$(ROOT)/runtime/state.json"
	@rm -f "$(ROOT)/evidence/evidence-*.json" "$(ROOT)/evidence/INFORME-EVIDENCIAS.md"
	@mkdir -p "$(ROOT)/runtime/bootstrap/requests" "$(ROOT)/runtime/bootstrap/granted"
	@echo "Red RGH reiniciada. Ejecuta 'make up'."

clean: reset
	@docker rmi rgh/wallet:1.0.0 rgh/multichain:2.3.3 2>/dev/null || true
	@echo "Imágenes locales eliminadas."
