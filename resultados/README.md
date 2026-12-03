# Resultados

Los reportes CSV se generan en `resultados/auditoria/` al ejecutar `python scripts/auditoria_dataset.py`. No se versionan los reportes generados (ver `.gitignore`); solo se conserva `.gitkeep` para que la carpeta exista.

Todos los CSV se guardan con codificación UTF-8 con BOM (`utf-8-sig`) para que Excel muestre bien las tildes.

## Qué contiene cada archivo

| Archivo | Contenido | Se lee así |
| --- | --- | --- |
| `resumen_general.csv` | Una fila con totales: filas, columnas y valores distintos de país, departamento, municipio, mesa, elección y estado de acta | Descripción global del dataset |
| `registros_por_pais.csv` | Número de filas por país | Cobertura geográfica |
| `registros_por_departamento_bolivia.csv` | Filas por departamento, solo `País = Bolivia` | |
| `registros_por_municipio.csv` | Filas por país, departamento y municipio | |
| `registros_por_tipo_eleccion.csv` | Filas por tipo de elección | |
| `posibles_duplicados.csv` | Filas que repiten la clave `País + Código Mesa + Elección` | Vacío (solo encabezado) = sin repeticiones. Nunca se borran automáticamente |
| `diferencias_votos_validos_partidos.csv` | Filas donde `Votos Válidos` ≠ suma de las 9 organizaciones | Incluye la columna `diferencia_validos_vs_partidos` (válidos − suma) |
| `conteo_supera_inscritos.csv` | Filas donde válidos + blancos + nulos > `Inscritos` | Que el total sea menor que los inscritos es abstención y no se reporta |
| `valores_faltantes_por_columna.csv` | Por columna: valores nulos y cadenas vacías o solo espacios | Ver la nota de abajo |

> **Nota sobre `valores_faltantes_por_columna.csv`:** el script añade las columnas derivadas antes de generar este reporte, por lo que las cuatro últimas filas (`suma_votos_partidos`, `diferencia_validos_vs_partidos`, `total_votos_emitidos_contabilizados`, `diferencia_inscritos_vs_votos`) no son columnas del Excel original. Ver `documentacion/diccionario_datos.md`.

## Cifras de la última verificación

Ejecución del 3 dic. 2026 con Python 3.12.3, pandas 3.0.6 y openpyxl 3.1.5, sobre el archivo cuyo SHA-256 figura en `datos/README.md`. Si cambias el archivo o el script, vuelve a ejecutar y actualiza esta tabla.

| Indicador | Valor |
| --- | --- |
| Filas / columnas | 68.140 / 26 |
| Países distintos | 34 |
| Mesas distintas (`Código Mesa`) | 34.555 |
| Filas por elección | Presidente y Vicepresidente 34.555 · Diputados Uninominales 32.769 · Diputados Especiales 816 |
| Filas repetidas por clave | 0 |
| Filas con valores nulos | Solo `Circunscripción` (34.555 vacías) |
| Filas con válidos ≠ suma de organizaciones | 3.616 (Uninominales 2.620 · Presidente 950 · Especiales 46) |
| … de ellas, en Bolivia | 3.559 |
| … signo de la diferencia | 3.083 con válidos > suma; 533 con válidos < suma; rango de −209 a +183 |
| Filas con conteo > inscritos | 316 (Uninominales 269 · Presidente 42 · Especiales 5); 315 en Bolivia y 1 en Brasil |
| … exceso sobre inscritos | de 1 a 122 votos; mediana 15 |

## Cómo interpretar estas cifras

- Los conteos mezclan los tres tipos de elección y todos los países, tal como procesa el script. Para conclusiones sobre la elección presidencial en Bolivia hay que filtrar `País = Bolivia` y `Elección = Presidente y Vicepresidente` (33.048 filas), como indica `documentacion/plan_analisis_integridad.md`.
- Una diferencia aritmética en un acta puede deberse a un error de digitación o transcripción, a una corrección posterior o a la forma en que se carga el dato. Solo se puede aclarar cotejando con el acta original.
- Estas cifras son alertas para revisión; no demuestran fraude ni intención.
