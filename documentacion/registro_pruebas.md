# Registro de pruebas

Este es el registro que exige la sección 5 de [`plan_cierre_aprobacion.md`](plan_cierre_aprobacion.md): para cada prueba se anotan entrada, resultado esperado, resultado observado, estado, fecha y responsable.

**Regla:** una prueba solo pasa a «Aprobada» o «Fallida» después de ejecutarse. Mientras tanto queda como «Pendiente». No se declara un «porcentaje de acierto» sin un conjunto etiquetado de referencia.

| ID | Prueba | Datos de entrada | Resultado esperado | Resultado observado | Estado | Fecha | Responsable |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | Importación de archivo válido | | Filas importadas = filas del archivo de prueba | | Pendiente | | |
| P02 | Columnas requeridas ausentes | | Mensaje claro con las columnas faltantes; no se genera análisis | | Pendiente | | |
| P03 | Duplicados y valores faltantes | | Se cuentan y reportan; no se eliminan | | Pendiente | | |
| P04 | Diferencias conocidas | Fixture manual pequeño | Cada diferencia coincide con el valor calculado a mano | | Pendiente | | |
| P05 | Porcentaje con denominador cero | | Resultado «no definido», sin infinito ni error | | Pendiente | | |
| P06 | Z-score con dispersión cero | | No se calcula y se explica por qué | | Pendiente | | |
| P07 | Umbral de anomalía | Fixture numérico diseñado | Se marcan exactamente los casos previstos | | Pendiente | | |
| P08 | Unión entre fuentes | | Se informa cuántos registros emparejan y cuántos quedan sin pareja | | Pendiente | | |
| P09 | Reproducibilidad | Misma entrada y configuración | Mismos indicadores y marcas en dos ejecuciones | | Pendiente | | |
| P10 | Gráficos y salida | | Títulos, unidades, n y variables coinciden con el análisis | | Pendiente | | |

## Observaciones previas (no sustituyen a las pruebas)

Comprobaciones manuales hechas el 3 dic. 2026 sobre `datos/actas_eg_2019.xlsx` (SHA-256 en `datos/README.md`):

- El archivo tiene 68.140 filas y 26 columnas, como indica `plan_analisis_integridad.md`.
- Hay 33.048 filas con `País = Bolivia` y `Elección = Presidente y Vicepresidente`, como indica ese mismo plan.
- La clave `País + Código Mesa + Elección` no tiene repeticiones.
- `python scripts/auditoria_dataset.py` termina sin errores y genera 9 CSV (cifras en `resultados/README.md`).

Estas observaciones podrían respaldar P01 y P03, pero para registrarlas como aprobadas hace falta definir el archivo de prueba y el resultado esperado.
