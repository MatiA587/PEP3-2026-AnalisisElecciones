# Diccionario de datos — `datos/actas_eg_2019.xlsx`

Hoja `Data`: 68.140 filas y 26 columnas. Cada fila es el resultado de una mesa para un tipo de elección. La clave que usa la auditoría es **`País` + `Código Mesa` + `Elección`**; en la verificación del 3 dic. 2026 no hubo repeticiones de esa clave.

Los nombres de las organizaciones se contrastaron con la separata oficial incluida en `documentacion/fuentes/`. El resto de descripciones se deducen de los nombres de las columnas y de los datos; confirmar cualquier duda con la fuente del OEP.

## Columnas del Excel

| # | Columna | Tipo | Descripción | Observaciones |
| --- | --- | --- | --- | --- |
| 1 | `País` | texto | País donde está el recinto | 34 valores distintos |
| 2 | `Número departamento` | entero | Código numérico del departamento | |
| 3 | `Departamento` | texto | Departamento (o división equivalente en el exterior) | 84 valores distintos |
| 4 | `Provincia` | texto | Provincia | |
| 5 | `Número municipio` | entero | Código numérico del municipio | |
| 6 | `Municipio` | texto | Municipio | 441 valores distintos |
| 7 | `Circunscripción` | decimal | Circunscripción electoral | Vacía en 34.555 filas, la misma cantidad que filas de Presidente y Vicepresidente |
| 8 | `Localidad` | texto | Localidad | |
| 9 | `Recinto` | texto | Recinto de votación | |
| 10 | `Número Mesa` | entero | Número de mesa dentro del recinto | |
| 11 | `Código Mesa` | entero largo (18 dígitos) | Identificador de la mesa | Es un identificador, no una cantidad: el script lo lee como texto |
| 12 | `Elección` | texto | Tipo de elección | Tres valores: `Presidente y Vicepresidente` (34.555 filas), `Diputados Uninominales` (32.769) y `Diputados Especiales` (816) |
| 13 | `Inscritos` | entero | Ciudadanos habilitados en la mesa | |
| 14 | `CC` | entero | Votos de Comunidad Ciudadana | |
| 15 | `FPV` | entero | Votos de Frente para la Victoria | |
| 16 | `MTS` | entero | Votos de Movimiento Tercer Sistema | |
| 17 | `UCS` | entero | Votos de Unidad Cívica Solidaridad | |
| 18 | `MAS - IPSP` | entero | Votos de Movimiento al Socialismo-Instrumento Político por la Soberanía de los Pueblos | El nombre de la columna lleva espacios alrededor del guion |
| 19 | `21F` | entero | Votos de Bolivia Dice No (21 F) | |
| 20 | `PDC` | entero | Votos de Partido Demócrata Cristiano | |
| 21 | `MNR` | entero | Votos de Movimiento Nacionalista Revolucionario | |
| 22 | `PAN-BOL` | entero | Votos de Partido de Acción Nacional Boliviano | |
| 23 | `Votos Válidos` | entero | Votos válidos declarados en el acta | La auditoría lo compara con la suma de las 9 organizaciones |
| 24 | `Blancos` | entero | Votos en blanco | |
| 25 | `Nulos` | entero | Votos nulos | |
| 26 | `Estado acta` | texto | Estado del acta en el cómputo | Un único valor en todo el archivo: `Computada` |

## Columnas derivadas (las crea `scripts/auditoria_dataset.py`; no existen en el Excel)

| Columna | Fórmula | Cómo leerla |
| --- | --- | --- |
| `suma_votos_partidos` | suma de las 9 columnas de organizaciones | |
| `diferencia_validos_vs_partidos` | `Votos Válidos` − `suma_votos_partidos` | Positiva: el acta declara más votos válidos que los sumados por organización. Negativa: declara menos |
| `total_votos_emitidos_contabilizados` | `Votos Válidos` + `Blancos` + `Nulos` | |
| `diferencia_inscritos_vs_votos` | `Inscritos` − `total_votos_emitidos_contabilizados` | Positiva: hay abstención (normal). Negativa: el conteo supera a los inscritos (se reporta como alerta) |

## Cuidados al usar los datos

- Para análisis presidencial nacional, filtrar `País = Bolivia` y `Elección = Presidente y Vicepresidente` (33.048 filas). No mezclar con diputaciones ni con el voto en el exterior.
- Las mesas de un mismo recinto o municipio no son observaciones independientes.
- Un valor que no cuadra es una señal para cotejar con el acta, no una prueba de irregularidad.
