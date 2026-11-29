# Pruebas realizadas

Revisión del 28 de noviembre de 2026:

| Prueba | Resultado |
| --- | --- |
| Servicio, CLI y API con Python 3.9 | 21 aprobadas |
| Confirmación del envío en JavaScript | 3 aprobadas |
| Descarga oficial de MultiChain 2.3.3 | SHA-256 correcto |

Se corrigieron estos casos:

- Cantidades como `NaN` e infinito provocaban errores internos.
- La CLI podía redondear una cantidad antes de validarla.
- Una cantidad muy grande podía fallar antes de comprobar el saldo.
- Era posible cambiar el formulario después de revisar el envío.

Las pruebas usan un nodo simulado. No se volvió a ejecutar la red completa de Docker
para esta revisión. Las capturas son de la ejecución original del 19/11/2026.

Hay un workflow de GitHub Actions para Python 3.9/3.12 y Node 22. Los resultados de la
tabla son locales; no se ha confirmado una ejecución remota.

Los comandos para repetir las pruebas están en el [README](../README.md).
