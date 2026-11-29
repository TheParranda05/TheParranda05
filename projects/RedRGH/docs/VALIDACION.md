# Validación de la edición de portafolio

Fecha: 28 de noviembre de 2026.

- Python 3.9: **21 pruebas aprobadas**, incluyendo cinco de API con TestClient.
- Node.js: **3 pruebas aprobadas** sobre confirmación e importes de la interfaz.
- Descarga de MultiChain 2.3.3 desde el proveedor: checksum coincidente.
- El workflow de CI ejecuta Python 3.9/3.12 y Node 22; su resultado remoto solo se
  conocerá cuando se ejecute en GitHub.

Las capturas de `docs/img/wallet-*.png` pertenecen a la ejecución original del 19/11/2026.
No se presentan como una nueva prueba de integración. En esta revisión no se reinició
la red Docker existente ni se ejecutaron transferencias en ella.

## Cambios comprobados

1. Los valores no finitos devuelven errores de validación, en lugar de excepciones Decimal.
2. La CLI preserva el texto del importe y la API utiliza Decimal para validarlo.
3. El servicio comprueba saldo antes de convertir cantidades muy grandes a enteros.
4. El frontend invalida la confirmación si se modifica el formulario y envía una copia
   de los valores revisados.
5. La descarga comprueba SHA-256 y utiliza un archivo temporal antes de aceptar el binario.
6. `make up` reconstruye la wallet para incorporar cambios locales.

Reproducción y dependencias: consulta la sección de pruebas del README.
