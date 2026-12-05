# Caso de revisión electoral: Mesa 90341

**Proyecto:** PEP3-2026-AnalisisElecciones — Team Peak  
**Fecha de documentación:** 05/12/2026  
**Estado:** Documentado; pendiente de revisión metodológica y clasificación definitiva  
**Fuente de datos:** `data/raw/actas_eg_2019.xlsx`, hoja `Data`  
**Acta:** valores cotejados visualmente por el investigador; no se adjunta aquí una verificación independiente de la imagen.

## Identificación

- Número de mesa: 90341
- Código completo: `100320935300000101`
- Departamento: Pando
- Provincia: Madre de Dios
- Municipio: Sena
- Localidad: El Turi (Comunidad Indígena)
- Recinto: U.E. El Turi (Rio Manurape)
- Inscritos reportados en Excel: 205
- Tipo de elección en la fila de Excel: Diputados Especiales

## Bloque A — Presidente y Vicepresidente

| Partido / concepto | Votos |
|---|---:|
| CC | 39 |
| FPV | 1 |
| MTS | 6 |
| UCS | 0 |
| MAS-IPSP | 100 |
| 21F | 14 |
| PDC | 7 |
| MNR | 8 |
| PAN-BOL | 0 |
| **Suma de partidos calculada** | **175** |
| Votos válidos declarados | 194 |
| Blancos | 10 |
| Nulos | 10 |

**Control aritmético:** 194 − 175 = **19** votos de diferencia entre suma partidaria y válidos declarados.  
**Total válido + blanco + nulo:** 194 + 10 + 10 = **214**. Si los 205 inscritos reportados son aplicables a este bloque, el total supera esa cifra en 9. Esta comparación queda condicionada a confirmar la regla y el denominador aplicables.

## Bloque B — Diputado por Circunscripción Especial 7

| Partido / concepto | Votos |
|---|---:|
| CC | 37 |
| FPV | 0 |
| MTS | 0 |
| UCS | 0 |
| MAS-IPSP | 85 |
| 21F | 0 |
| PDC | 0 |
| MNR | 0 |
| PAN-BOL | 0 |
| **Suma de partidos calculada** | **122** |
| Votos válidos declarados | 194 |
| Blancos | 69 |
| Nulos | 3 |

**Control aritmético:** 194 − 122 = **72** votos de diferencia entre suma partidaria y válidos declarados.  
**Total válido + blanco + nulo:** 194 + 69 + 3 = **266**.  
**Diferencia frente a inscritos reportados:** 266 − 205 = **61**.

## Hallazgos y estado

1. Según el cotejo comunicado por el investigador, los valores transcritos coinciden visualmente con los valores del acta.
2. Se observan diferencias aritméticas entre suma de votos partidarios y votos válidos declarados en ambos bloques (19 y 72, respectivamente).
3. En el bloque especial, el total de válidos, blancos y nulos (266) supera los 205 inscritos reportados por 61.
4. Los dos bloques son elecciones distintas y deben conservarse separados; no se suman ni se mezclan sus cifras.
5. La coincidencia de transcripción con el acta no resuelve la consistencia aritmética ni establece la causa de la discrepancia.

## Clasificación provisional

**Alerta aritmética / caso de revisión documental.** No es una conclusión de fraude, manipulación ni responsabilidad. La causa no está determinada.

## Pendientes

- Confirmar en documentación oficial las reglas de cómputo aplicables a válidos, blancos, nulos e inscritos para cada elección.
- Confirmar que el campo `Inscritos` y su denominador son comparables con el total calculado en el bloque especial.
- Conservar una referencia verificable a la imagen oficial del acta (URL/identificador y fecha de consulta) en el expediente del caso.
- Comparar este caso con los resultados agregados de las validaciones del dataset; no usar un caso aislado para generalizar.

## Uso en el proyecto

Este caso sirve como ejemplo documentado para probar y explicar las alertas de:
- diferencia entre suma de partidos y votos válidos;
- total de votos superior a inscritos;
- trazabilidad entre dataset, revisión visual y conclusión provisional.

El dataset original debe permanecer inalterado. Los registros revisados y las anotaciones se almacenan como resultados de auditoría, no sobrescribiendo `data/raw`.
