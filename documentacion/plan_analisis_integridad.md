# Plan de análisis de integridad y consistencia electoral — Bolivia 2019

## Objetivo

Examinar de forma reproducible las consistencias aritméticas, documentales y estadísticas del dataset de actas de las elecciones generales de 2019, y contrastar los hallazgos con fuentes oficiales y análisis publicados. El análisis no presupone fraude ni ausencia de fraude.

## Alcance y unidad de análisis

- Dataset de trabajo: `datos/actas_eg_2019.xlsx`, hoja `Data`.
- El archivo contiene 68.140 registros y 26 columnas; mezcla 34 países y tres categorías: Presidente y Vicepresidente, Diputados Uninominales y Diputados Especiales.
- Para inferencias nacionales presidenciales, filtrar **País = Bolivia** y **Elección = Presidente y Vicepresidente** (33.048 filas/mesas en la inspección inicial). No mezclar esos registros con las elecciones legislativas ni con el voto exterior.
- Las observaciones por mesa no son automáticamente independientes: considerar estructura geográfica y posibles agrupaciones.

## Fases

### 1. Validación y trazabilidad
- Registrar nombre, tamaño, hoja, fecha de descarga y hash del archivo fuente.
- Confirmar nombres/tipos de columnas, identificadores, unicidad de la clave `País + Código Mesa + Elección` y valores faltantes.
- Mantener datos originales intactos; crear variables derivadas y reportes separados.

### 2. Controles aritméticos descriptivos
- Comparar suma de votos de partidos con `Votos Válidos`.
- Comparar válidos + blancos + nulos con inscritos; distinguir abstención (total menor) de un exceso (total mayor).
- Revisar negativos, valores imposibles, actas repetidas y diferencias por país, elección, departamento y mesa.
- Reportar magnitud, dirección y distribución de las discrepancias. No etiquetar una diferencia como fraude sin cotejo con acta.

### 3. Contraste documental mesa a mesa
- Obtener imágenes oficiales de actas y, donde exista, los registros publicados de TREP y cómputo.
- Comparar transcripción de cada campo con el acta física/digital y registrar la fuente, URL, mesa, campo discrepante y evidencia.
- Diferenciar corrección documentada, error de digitación, cambio entre sistemas y diferencia no explicada.
- No usar listados agregados como sustituto de actas originales cuando se pretende probar un cambio de datos.

### 4. Comparación de sistemas y cronología
- Contrastar TREP frente a cómputo oficial únicamente con capturas/descargas versionadas y verificables.
- Documentar hora, porcentaje de actas procesadas, cobertura y reglas de inclusión de cada corte.
- No comparar cortes con coberturas o composición territorial diferentes sin controlar esa diferencia.

### 5. Estadística exploratoria
- Describir participación, distribución de votos por partido, variación geográfica y comportamiento de mesas.
- Analizar tendencias por secuencia de publicación solo si se recupera una secuencia auténtica y completa; el orden de carga no equivale necesariamente al orden geográfico ni a una muestra aleatoria.
- Usar análisis de sensibilidad y comparar hipótesis alternativas; no extrapolar de forma automática el último porcentaje de actas.
- Evitar inferir comportamiento individual desde datos agregados (falacia ecológica).

### 6. Síntesis y clasificación
Clasificar resultados en:
1. consistente/no se detecta discrepancia en la prueba;
2. discrepancia aritmética o de transcripción;
3. irregularidad documental/procedimental corroborada;
4. anomalía no explicada que requiere investigación adicional.

Una anomalía estadística por sí sola no prueba intención, autoría ni efecto determinante sobre el resultado.

## Fuentes de contraste iniciales

- OEP/TSE: fuente primaria de resultados y actas. Portal de resultados 2019: https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html
- OEA, informe final y anexos: https://www.oas.org/es/sap/deco/informe-bolivia-2019/
- CEPR, análisis de elecciones 2019: https://cepr.net/es/publications/analisis-de-las-elecciones-de-bolivia-en-2019/
- CEPR, revisión crítica del informe OEA: https://cepr.net/es/publications/observando-a-los-observadores-la-oea-y-las-elecciones-bolivianas-de-2019/

Las fuentes tienen enfoques y conclusiones divergentes. Se documentarán sus afirmaciones y métodos por separado, y se evaluará qué afirmaciones puede verificar directamente el dataset.

## Entregables previstos

- Reportes de calidad y consistencia por tipo de elección.
- Tabla de discrepancias priorizadas para cotejo con actas.
- Registro de evidencias y fuentes con trazabilidad.
- Informe final con métodos, limitaciones, resultados replicables y conclusiones proporcionales a la evidencia.
