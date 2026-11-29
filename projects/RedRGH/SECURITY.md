# Uso seguro del laboratorio

La red está diseñada para ejecutarse en un equipo local de confianza.

- Mantén los puertos enlazados a `127.0.0.1`. No publiques las APIs mediante túneles.
- Envío y firma no tienen login: cualquier proceso local con acceso puede invocarlos.
- El token de respaldo restringe la descarga, pero el archivo contiene claves sin cifrar.
- No subas `infra/.env`, `runtime/`, volúmenes Docker ni archivos `*.dat` a GitHub.
- No reutilices estas claves ni credenciales para redes con activos de valor.
- `make reset` destruye los datos locales de la red; `make down` los conserva.

Antes de un uso externo hacen falta autenticación y autorización de operaciones, TLS,
protección contra solicitudes de otros orígenes, cifrado y gestión de claves, auditoría
de dependencias y despliegue aislado. Las pruebas funcionales no sustituyen esa revisión.

Para reportar un problema, describe la reproducción sin incluir claves, contraseñas ni
respaldos. No publiques información sensible en un issue.
