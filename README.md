# Team PEAK — Auditoría estadística electoral de Bolivia 2019

## Objetivo

Desarrollar un prototipo reproducible que analice exclusivamente los **resultados oficiales** de las Elecciones Generales de Bolivia de 2019 para Presidente y Vicepresidente. El sistema identifica inconsistencias aritméticas, datos faltantes y patrones estadísticamente atípicos que merecen revisión.

**No se utilizan datos preliminares TREP ni se comparan dos sistemas electorales.** Una alerta estadística no demuestra fraude, manipulación ni intención; los hallazgos requieren contraste con las actas originales y su contexto.

## Datos

- Archivo: `datos/actas_eg_2019.xlsx`
- Hoja: `Data`
- Filtro: `País = Bolivia` y `Elección = Presidente y Vicepresidente`
- Fuente indicada en el repositorio: portal oficial de cómputo OEP 2019: https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html

El Excel original se conserva sin modificaciones. El programa filtra y calcula indicadores en memoria.

## Controles del sistema

1. Diferencia entre votos válidos y suma de las nueve organizaciones políticas.
2. Votos válidos + blancos + nulos superiores a inscritos.
3. Valores numéricos negativos o faltantes.
4. Claves incompletas o duplicadas.
5. Participación atípica mediante IQR dentro del departamento.
6. Proporciones de votos por partido atípicas mediante IQR dentro del municipio.

Los grupos estadísticos requieren al menos ocho mesas. Los resultados son alertas exploratorias y no conclusiones de irregularidad.

## Instalación y ejecución

Desde la raíz del repositorio:

```bash
python -m pip install -r requirements.txt
python scripts/analisis_anomalias.py
```

Los reportes se generan en `resultados/anomalias/`.

Para abrir el panel visual:

```bash
streamlit run scripts/dashboard.py
```

El panel muestra indicadores, controles, gráficos, actas señaladas y opciones para descargar reportes CSV. Si el Excel no está en la ruta predeterminada, se puede cargar desde el panel.

## Estructura relevante

```text
datos/
  actas_eg_2019.xlsx
scripts/
  auditoria_dataset.py
  analisis_anomalias.py
  dashboard.py
documentacion/
  metodologia_anomalias.md
  diccionario_datos.md
  fuentes_datos.md
resultados/
  auditoria/
  anomalias/
```

## Interpretación responsable

- "Sin alertas" significa únicamente que las reglas implementadas no señalaron ese registro.
- Una alerta de IQR indica un valor poco frecuente dentro de su grupo de comparación, no que sea incorrecto.
- La abstención normal (votos contabilizados inferiores a inscritos) no se marca como anomalía por sí sola.
- Toda discrepancia importante debe revisarse contra la imagen oficial del acta, documentando la mesa, campo y evidencia.

## Documentación

- `documentacion/metodologia_anomalias.md`: reglas, niveles de revisión, salidas y limitaciones.
- `documentacion/diccionario_datos.md`: campos del Excel y variables derivadas.
- `documentacion/fuentes_datos.md`: procedencia y trazabilidad de fuentes.
