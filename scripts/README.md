# Scripts

Ejecutar siempre desde la raíz del repositorio.

## `analisis_anomalias.py`

Analiza exclusivamente las filas con País = Bolivia y Elección = Presidente y Vicepresidente del archivo oficial `datos/actas_eg_2019.xlsx`.

- **Entrada:** Excel oficial, hoja `Data`.
- **Salida:** tres CSV en `resultados/anomalias/`.
- **Dependencias:** pandas y openpyxl.
- **Reglas:** integridad aritmética, votos contabilizados superiores a inscritos, negativos, faltantes, claves incompletas/duplicadas, participación atípica por departamento y proporción de votos por partido atípica por municipio.
- **Estadística:** regla IQR con mínimo de ocho observaciones por grupo.
- **Importante:** las alertas son señales para revisión, no pruebas de fraude.

```bash
python scripts/analisis_anomalias.py
```

Se puede indicar otra ruta con `--archivo ruta/al/archivo.xlsx`.

## `dashboard.py`

Panel Streamlit para visualizar indicadores, gráficos, tabla de alertas y descargar reportes. Lee por defecto el Excel en `datos/actas_eg_2019.xlsx`; también permite cargar un Excel desde la barra lateral.

```bash
streamlit run scripts/dashboard.py
```

## `auditoria_dataset.py`

Auditoría descriptiva general del Excel completo. Incluye todos los países y los tres tipos de elección; sus resultados son exploratorios y no sustituyen el análisis presidencial filtrado.

```bash
python scripts/auditoria_dataset.py
```

## Pruebas automáticas

Desde la raíz del repositorio:

```bash
python -m unittest discover -s tests -v
```

Las pruebas usan un Excel sintético temporal, no modifican el archivo oficial y verifican el filtro de alcance y algunas reglas aritméticas.

## `convertir_documentos.py`

Convierte PDF y DOCX de `documentacion/originales/` a Markdown en `documentacion/texto/`. Requiere `pypdf` y `python-docx`, que no forman parte de las dependencias del analizador.
