# Matriz de aceptación — Red RGH (G0)

| ID | Requisito | Criterio verificable | Prueba | Estado |
| --- | --- | --- | --- | --- |
| R1 | Red de 5 nodos | 5 contenedores `rgh-node1..5` sincronizados, altura consistente | `verify.py` → `red.5nodos` | CUMPLE |
| R2 | Blockchain permissionada | `anyone-can-* = false`; permisos por dirección | `verify.py` → `red.params` | CUMPLE |
| R3 | 5 nodos mineros | Los 5 nodos tienen permiso `mine` | `verify.py` → `red.mineros` | CUMPLE |
| R4 | Cripto RGH con 1.000.000 | Activo `RGH`, `issueqty = 1000000`, no reemisible | `verify.py` → `token.suministro` | CUMPLE |
| R5 | Dos wallets externas | Alice y Bob con dirección, datadir y claves propias | `verify.py` → `wallets.externas` | CUMPLE |
| R6 | Claves fuera de los nodos | `dumpprivkey` de Alice/Bob falla en los 5 nodos | `verify.py` → `claves.externas` | CUMPLE |
| R7 | Transferencia wallet → wallet | 250.000 RGH de Alice a Bob, confirmada y con suministro constante | `verify.py` → `transferencia.demo` | CUMPLE |
| R8 | Software de wallet | API REST, UI web, QR, historial, firma/verificación | `verify.py` → `software.wallets` | CUMPLE |
| R9 | CLI de wallet | `rgh-wallet balance/address/status/history` | `verify.py` → `software.cli` | CUMPLE |
| R10 | Evidencia reproducible | JSON + informe Markdown con hashes | `make evidence` | CUMPLE |
| R11 | Reproducibilidad | `make reset && make up && make demo` | runbook | CUMPLE |
| R12 | Memoria técnica | DOCX/PDF en español con arquitectura y resultados | `docs/memoria.docx`, `docs/memoria.pdf` | CUMPLE |

> Los estados se actualizan solo con evidencia ejecutada. `verify.py` es la
> fuente de verdad para R1–R10; R11 se acreditó con la corrida limpia
> `reset → up → demo → verify` y R12 con la memoria generada y hasheada en la
> evidencia final. Actualizado tras el cierre de G6.

## Fuera de alcance

- Despliegue en producción, TLS, HSM, alta disponibilidad multi-host.
- KYC/AML, cumplimiento regulatorio y auditoría externa.
- Aplicación móvil nativa.
- Explorer web independiente (la UI de cada wallet muestra el estado de red).
