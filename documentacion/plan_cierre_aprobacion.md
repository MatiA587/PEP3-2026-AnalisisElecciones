# Plan de cierre para la evaluación — Team PEAK

> Documento de trabajo actualizado al 3 de diciembre de 2026. Las fechas de entrega deben confirmarse con el docente.

## 1. Proyecto y alcance acordado

**Nombre:** Análisis estadístico de datos electorales de Bolivia (elecciones generales de 2019).  
**Equipo:** Team PEAK.  
**Materia:** Probabilidad y Estadística — Paralelo 3, Universidad Franz Tamayo.

**Objetivo general:** desarrollar un sistema en Python que analice los resultados oficiales de Bolivia para Presidente y Vicepresidente de las Elecciones Generales 2019, identifique inconsistencias aritméticas, datos faltantes y patrones estadísticamente atípicos, y presente informes y un panel visual.

**Alcance confirmado:** exclusivamente datos oficiales; únicamente Bolivia y la elección de Presidente y Vicepresidente. No se utilizarán datos preliminares TREP ni se compararán sistemas o cortes. Las elecciones de Diputados quedan fuera del análisis.

**Límite:** el sistema identifica registros que requieren revisión. No determina fraude, intención, autoría ni consecuencias jurídicas.

## 2. Datos y trazabilidad

- Archivo principal: `datos/actas_eg_2019.xlsx`.
- Hoja: `Data`.
- Fuente indicada en el repositorio: portal oficial de cómputo OEP 2019, https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html
- Filtro de análisis: País = Bolivia; Elección = Presidente y Vicepresidente.
- La inspección previa registró 33.048 filas presidenciales de Bolivia; el programa debe reconfirmar el total al ejecutarse.

El Excel original debe conservarse sin modificaciones. Antes de la entrega, registrar hash SHA-256, fecha de consulta/descarga, tamaño, versión de Python y dependencias.

## 3. Funcionalidades implementadas en el repositorio

| Componente | Función |
| --- | --- |
| `scripts/auditoria_dataset.py` | Auditoría descriptiva general del Excel completo. Sus resultados no deben confundirse con el análisis presidencial filtrado. |
| `scripts/analisis_anomalias.py` | Filtra Bolivia / Presidente y Vicepresidente, calcula indicadores y genera reportes CSV. |
| `scripts/dashboard.py` | Panel Streamlit con indicadores, gráficos, tabla de alertas y descargas. |
| `documentacion/metodologia_anomalias.md` | Define reglas, niveles de revisión y limitaciones. |

### Controles previstos en el analizador

1. Diferencia entre votos válidos y suma de las nueve organizaciones políticas.
2. Votos válidos + blancos + nulos superiores a inscritos.
3. Valores numéricos negativos y faltantes.
4. Claves incompletas o duplicadas.
5. Participación atípica por departamento mediante IQR.
6. Proporciones de votos por partido atípicas por municipio mediante IQR.

Los grupos IQR requieren al menos ocho observaciones. Los umbrales son exploratorios, no criterios jurídicos ni pruebas de irregularidad.

## 4. Instalación y ejecución

Desde la raíz del repositorio:

```bash
python -m pip install -r requirements.txt
python scripts/analisis_anomalias.py
streamlit run scripts/dashboard.py
```

Reportes esperados:
- `resultados/anomalias/actas_con_alertas.csv`
- `resultados/anomalias/resumen_anomalias.csv`
- `resultados/anomalias/alertas_por_departamento.csv`

## 5. Pruebas pendientes antes de declarar el sistema terminado

| ID | Prueba | Criterio de aceptación |
| --- | --- | --- |
| P01 | Lectura del Excel | Se lee la hoja Data y se informa el total filtrado. |
| P02 | Columnas ausentes | El programa informa qué columnas faltan y detiene el análisis. |
| P03 | Suma de votos | Diferencias calculadas coinciden con casos comprobados manualmente. |
| P04 | Votos sobre inscritos | Señala únicamente cuando válidos + blancos + nulos supera inscritos. |
| P05 | Faltantes y negativos | Reporta casos sin borrar ni corregir filas. |
| P06 | Duplicados | Detecta claves repetidas con País + Código Mesa + Elección. |
| P07 | IQR | En datos sintéticos controlados marca exactamente los valores extremos esperados. |
| P08 | Panel | Abre, presenta los indicadores y permite descargar CSV. |
| P09 | Reproducibilidad | Misma entrada y dependencias producen los mismos resultados. |
| P10 | Validación manual | Se coteja una muestra de registros y alertas con cálculos independientes. |

**Estado:** los componentes iniciales ya fueron añadidos al repositorio, pero las pruebas P01–P10 todavía deben ejecutarse y registrarse con evidencia. No presentar los resultados como validados hasta completar esta fase.

## 6. Entregables finales

- Código fuente del analizador y panel visual.
- Dataset oficial con su ficha de procedencia y hash.
- Tres reportes CSV generados por el sistema.
- Capturas del panel y explicación de los gráficos.
- Informe metodológico con fórmulas, resultados, limitaciones y ejemplos de alertas.
- Registro de pruebas con resultados observados.

## 7. Lista de cierre

- [ ] Ejecutar instalación en un entorno limpio.
- [ ] Ejecutar analizador con el Excel oficial.
- [ ] Corregir errores de columnas, tipos o cálculos que aparezcan.
- [ ] Ejecutar y registrar P01–P10.
- [ ] Revisar manualmente una muestra de alertas.
- [ ] Generar capturas del panel y guardar los CSV.
- [ ] Actualizar los conteos finales y el hash del archivo en la documentación.
- [ ] Confirmar con el docente fecha y formato de entrega.
- [ ] Revisar el informe final para no confundir anomalías estadísticas con pruebas de fraude.

## 8. Interpretación responsable

"Sin alertas" significa únicamente que ninguna regla implementada se activó. Una observación atípica puede tener explicaciones legítimas. Las alertas deben contrastarse con las imágenes oficiales de actas y el contexto territorial. El sistema no calcula una probabilidad de fraude ni clasifica mesas como fraudulentas.
