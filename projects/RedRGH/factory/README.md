# Fábrica de software agéntica — Red RGH

Esta carpeta define la **fábrica**: un pipeline de agentes especializados con
roles, artefactos, compuertas (gates) y evidencias verificables. No es una
metáfora: cada compuerta se ejecuta con código (`scripts/verify.py`) y cada
entrega queda registrada con hashes y resultados.

## 1. Principios

1. **Un rol, una responsabilidad, un artefacto.** Ningún agente aprueba su
   propio trabajo.
2. **Compuertas ejecutables.** Un gate no es una opinión: es un conjunto de
   aserciones que devuelven código de salida 0/1.
3. **Evidencia antes que narrativa.** Cada afirmación del informe apunta a un
   archivo en `evidence/` o a una salida de comando reproducible.
4. **Revisores de solo lectura.** Los agentes de QA y seguridad no modifican
   código; devuelven hallazgos y el orquestador aplica las correcciones.
5. **Secretos fuera de la evidencia.** `infra/.env` y `wallet.dat` nunca se
   copian a `evidence/`; solo se registran hashes y rutas.

## 2. Roles

| Rol | Archivo | Responsabilidad | Artefacto |
| --- | --- | --- | --- |
| Product Owner | `roles/product-owner.md` | Requisitos, criterios de aceptación, alcance | Matriz de aceptación |
| Arquitecto Blockchain | `roles/arquitecto-blockchain.md` | Topología, params, permisos, amenazas | ADR + modelo de amenazas |
| Ingeniero de Infraestructura | `roles/ingeniero-infra.md` | Imágenes, compose, bootstrap, puertos | Red reproducible |
| Ingeniero de Wallet | `roles/ingeniero-wallet.md` | RPC, API, UI, CLI, claves | Software de wallet |
| QA adversarial | `roles/qa-adversarial.md` | Pruebas de aceptación y ataques | Informe QA |
| Seguridad | `roles/seguridad.md` | Secretos, exposición, abuso de API | Informe de seguridad |
| Release Manager | `roles/release-manager.md` | Compuertas, evidencia, acta | Acta de release |

## 3. Pipeline y compuertas

```
G0 Requisitos ──► G1 Arquitectura ──► G2 Red 5 nodos ──► G3 Token + wallets
                                                            │
                                                            ▼
G6 Release ◄── G5 Seguridad ◄── G4 Transferencia + software ◄┘
```

| Gate | Criterio | Verificación |
| --- | --- | --- |
| G0 | Requisitos y criterios congelados | `factory/acceptance.md` |
| G1 | Params, permisos y amenazas aprobados | revisión del arquitecto |
| G2 | 5 nodos sincronizados, permissionados, minando | `verify.py` → `red.*` |
| G3 | 1.000.000 RGH emitidos; 2 wallets externas con claves propias | `verify.py` → `token.*`, `wallets.*`, `claves.*` |
| G4 | Transferencia confirmada; API/UI/CLI operativas | `verify.py` → `transferencia.*`, `software.*` |
| G5 | Sin hallazgos críticos abiertos | informes QA + seguridad |
| G6 | Evidencia completa y artefactos con hash | `make evidence` |

`make verify` ejecuta las compuertas G2–G6 y escribe
`evidence/INFORME-EVIDENCIAS.md` y `evidence/evidence-latest.json`.

## 4. Workflow agéntico

`workflow.js` es el workflow ejecutable por DeepSeek Harness. Se compone de
fases con agentes en paralelo y una fase final de release:

| Fase | Agentes | Salida |
| --- | --- | --- |
| Descubrimiento y arquitectura | Product Owner + Arquitecto | Matriz de aceptación y ADR |
| Verificación adversarial | QA + Seguridad | Hallazgos priorizados |
| Release | Release Manager | Acta y decisión go/no-go |

Cada agente devuelve JSON validado contra un esquema; el orquestador guarda la
corrida en `factory/evidence/workflow-run-<timestamp>.json`. Las corridas no se
inventan: se ejecutan contra la red viva y el código del repositorio.

## 5. Protocolo de evidencia

- `evidence/transfer-demo.json`: transferencia real con txid, bloque y saldos.
- `evidence/evidence-<timestamp>.json`: 12 aserciones + snapshot completo.
- `factory/evidence/workflow-run-*.json`: salidas estructuradas de los agentes.
- `runtime/state.json`: direcciones, emisión y demo de la ejecución actual.

Cada evidencia incluye `generated_at` en UTC y hashes SHA-256 de los artefactos
principales, de modo que cualquier cambio posterior sea detectable.

## 6. Reproducir la fábrica

```bash
make reset && make up     # G2 + G3
make demo                 # G4
make verify               # G2–G6
```

Para ejecutar el workflow agéntico, abre DeepSeek Harness en este directorio y
lanza el contenido de `factory/workflow.js` con la herramienta `workflow`.
