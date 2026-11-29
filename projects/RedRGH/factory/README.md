# Proceso de desarrollo

Esta carpeta reúne el material usado para organizar el proyecto con asistencia de IA.
No hace falta ejecutarlo para usar la red o las wallets.

## Archivos

- `acceptance.md`: requisitos del trabajo y cómo comprobarlos.
- `roles/`: tareas planteadas para diseño, programación, pruebas y revisión.
- `workflow.js`: flujo preparado para DeepSeek Harness. No es un script de Node.js.

El flujo se ejecuta desde la raíz de RedRGH y requiere que la red esté funcionando.
Las comprobaciones de la red están en `scripts/verify.py`:

```bash
make up
make demo
make verify
```

Las evidencias se generan en `evidence/`. Los resultados del workflow, cuando se ejecuta,
se guardan en `factory/evidence/`. Ambas carpetas quedan fuera de Git.

Los nombres de los roles describen tareas del proceso, no personas adicionales del equipo.
Estas revisiones no equivalen a una auditoría de seguridad.
