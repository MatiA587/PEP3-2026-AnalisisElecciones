# Plan de análisis de integridad y anomalías — Bolivia 2019

## Objetivo y alcance aprobado por el equipo

Desarrollar un sistema en Python que utilice exclusivamente los resultados oficiales de las Elecciones Generales de Bolivia 2019 para Presidente y Vicepresidente, limitado a registros de Bolivia. El propósito es identificar inconsistencias aritméticas, datos faltantes y patrones estadísticamente atípicos que merezcan revisión contextual.

**Fuera del alcance:** datos preliminares TREP, comparación TREP/cómputo, análisis de Diputados, afirmaciones de fraude, autenticación de actas o conclusiones jurídicas.

## Datos

- Archivo: `datos/actas_eg_2019.xlsx`, hoja `Data`.
- Filtro del programa: `País = Bolivia` y `Elección = Presidente y Vicepresidente`.
- La inspección inicial del repositorio identificó 33.048 registros presidenciales de Bolivia. Este conteo debe reconfirmarse al ejecutar el programa con el archivo cuya huella SHA-256 está documentada en `datos/README.md`.
- La unidad de observación es una fila/mesa electoral. Considerar agrupaciones territoriales al interpretar resultados.

## Pruebas implementadas

1. **Integridad aritmética:** comparar Votos Válidos con la suma de las nueve organizaciones políticas.
2. **Votos sobre inscritos:** señalar cuando válidos + blancos + nulos supera Inscritos. Un total inferior no se marca por sí solo, pues puede reflejar abstención.
3. **Calidad:** identificar valores negativos, datos numéricos faltantes y claves incompletas.
4. **Duplicados:** revisar la clave País + Código Mesa + Elección.
5. **Participación atípica:** votos contabilizados / inscritos, con regla IQR por departamento.
6. **Distribución atípica:** proporción de cada partido sobre votos válidos, con regla IQR por municipio.

Las pruebas estadísticas requieren grupos de al menos ocho observaciones. IQR se define como Q3 − Q1; se señala un valor fuera de Q1 − 1,5×IQR y Q3 + 1,5×IQR. Es una regla exploratoria y no un umbral de irregularidad.

## Productos

- CSV de actas señaladas y motivos.
- Resumen de controles y conteos.
- Resumen por departamento.
- Panel visual con métricas, gráficos, filtros y descarga de reportes.
- Metodología y límites documentados en `documentacion/metodologia_anomalias.md`.

## Validación pendiente

Antes de presentar resultados finales:
- Ejecutar el programa sobre el Excel oficial y registrar fecha, versión de Python/dependencias y SHA-256.
- Revisar nombres exactos de columnas y casos límite.
- Probar con datos sintéticos controlados cada regla: discrepancia aritmética, votos superiores a inscritos, faltantes, negativos, duplicados y valores IQR.
- Comparar manualmente una muestra de resultados calculados.
- Cotejar alertas prioritarias con imágenes oficiales de actas cuando estén disponibles.

## Interpretación

Una alerta es una señal para revisar, no una prueba de fraude o manipulación. "Sin alertas" solo significa que las reglas implementadas no detectaron un patrón marcado. Las diferencias deben contrastarse con el acta original y el contexto correspondiente. El sistema no calcula una probabilidad de fraude ni atribuye intención o autoría.
