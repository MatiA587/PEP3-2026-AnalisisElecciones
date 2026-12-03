# Resultados

El análisis presidencial genera CSV en `resultados/anomalias/` al ejecutar `python scripts/analisis_anomalias.py`. Los reportes generados no se versionan; solo se conserva la estructura de carpetas.

Todos los CSV usan UTF-8 con BOM (`utf-8-sig`) para abrir correctamente en Excel.

## Reportes del análisis oficial

| Archivo | Contenido |
| --- | --- |
| `actas_con_alertas.csv` | Registros que activan una o más reglas, con indicadores y motivos |
| `resumen_anomalias.csv` | Conteo por cada control y total de actas analizadas |
| `alertas_por_departamento.csv` | Conteos de alertas y estadísticas de participación por departamento |

El análisis filtra exclusivamente `País = Bolivia` y `Elección = Presidente y Vicepresidente`. No utiliza datos preliminares TREP.

## Panel visual

Ejecutar desde la raíz:

```bash
streamlit run scripts/dashboard.py
```

El panel presenta indicadores principales, resumen de controles, alertas por departamento, distribución de participación, tabla filtrable y descargas CSV.

## Interpretación

- Las alertas aritméticas y de calidad priorizan registros para revisión.
- IQR identifica valores atípicos respecto de un grupo; no prueba que sean incorrectos.
- Votos contabilizados inferiores a inscritos no se marcan por sí solos, ya que pueden corresponder a abstención.
- La verificación final de una diferencia requiere revisar el acta original.

Los reportes de la auditoría descriptiva general (`resultados/auditoria/`) son exploratorios y pueden incluir elecciones legislativas y registros del exterior. Para las conclusiones del proyecto se debe usar el análisis filtrado de `resultados/anomalias/`.
