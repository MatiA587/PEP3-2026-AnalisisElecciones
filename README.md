# Team PEAK

## Análisis estadístico de datos electorales de Bolivia (elecciones generales de 2019)

**Equipo:** Team PEAK  
**Materia:** Probabilidad y Estadística — Paralelo 3, Universidad Franz Tamayo.

El proyecto propone un prototipo académico en Python para organizar datos electorales documentados, aplicar estadística descriptiva, comparar registros compatibles, visualizar resultados e identificar observaciones atípicas que merezcan revisión contextual.

> **Límite de interpretación:** una diferencia estadística o un valor atípico no constituye por sí mismo una prueba de fraude o manipulación. El prototipo no sustituye una auditoría electoral ni emite conclusiones jurídicas.

## Estructura de trabajo

```text
PEP3-2026-AnalisisElecciones/
├── datos/
│   └── actas_eg_2019.xlsx
├── scripts/
│   └── auditoria_dataset.py
├── resultados/
│   └── auditoria/             # CSV generados al ejecutar la auditoría
├── requirements.txt
└── README.md
```

El archivo Excel se obtiene del [portal oficial de cómputo OEP 2019](https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html). Guárdalo en `datos/actas_eg_2019.xlsx`. El programa no descarga datos automáticamente; trabaja con el archivo local.

## Ejecutar la auditoría

Desde la raíz del repositorio:

```bash
python -m pip install -r requirements.txt
python scripts/auditoria_dataset.py
```

En Windows también puedes usar `py` en lugar de `python`.

Los reportes CSV se generan en `resultados/auditoria/`. Los indicadores son alertas para revisión y no conclusiones definitivas: diferencias, registros repetidos o valores faltantes pueden requerir interpretación contextual.

## Documentación

- [Plan de cierre para la evaluación](documentacion/plan_cierre_aprobacion.md): alcance, metodología propuesta, fórmulas, arquitectura, pruebas y responsabilidades.
- `documentacion/texto/`: extracciones automáticas de documentos originales. Pueden conservar inconsistencias o versiones antiguas; cotejarlas con los originales.
- `scripts/`: herramientas auxiliares y auditoría del dataset.

## Estado y limitaciones

La documentación describe el diseño propuesto. No se debe afirmar que el prototipo está terminado ni que los datos fueron validados hasta comprobar el código, registrar la fuente y versión del conjunto de datos, y ejecutar las pruebas. La selección de datos y la fecha oficial de entrega deben confirmarse con el equipo y el docente.
