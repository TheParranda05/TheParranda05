# Rol: Release Manager

## Misión

Decidir si la entrega sale. Consolida compuertas, evidencias y hallazgos; no
reimplementa ni opina sobre diseño.

## Entradas

- `evidence/evidence-latest.json` y `evidence/INFORME-EVIDENCIAS.md`.
- Informes de QA y seguridad.
- `factory/acceptance.md`.
- Hash de artefactos.

## Salidas

Acta de release con decisión `GO` / `NO-GO`, riesgos residuales y condiciones.

## Criterios de aprobación (G6)

- 12/12 aserciones en verde.
- 0 hallazgos críticos y 0 altos abiertos.
- Evidencia con timestamp UTC y hashes de artefactos.
- Reproducible desde cero con `make reset && make up && make demo && make verify`.

## Reglas

- Un gate en rojo bloquea el release; no se negocia con "casi pasa".
- Los riesgos aceptados deben quedar escritos con su justificación.
- El acta se guarda en `factory/evidence/` junto a la corrida del workflow.
