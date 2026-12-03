# Dataset

Coloca aquí el archivo Excel original descargado del portal oficial OEP 2019 y renómbralo `actas_eg_2019.xlsx`.

Fuente: https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html


| Campo | Valor |
| --- | --- |
| Archivo | `actas_eg_2019.xlsx` |
| Hoja de trabajo | `Data` |
| Contenido | 68.140 filas × 26 columnas; una fila por acta (mesa) y tipo de elección |
| Tamaño | 7.285.966 bytes |
| SHA-256 | `3cb53ca340e6721a23286f384c1faf3ecb673f58aa929900745326468e8e1a89` |
| Fuente | Portal oficial de cómputo OEP 2019: https://computo2019.oep.org.bo/simobol_2019_3_Computo/resultados.html |
| Fecha de descarga | 3/12/26 |
| Licencia / condiciones de uso | **Pendiente de comprobar** en el portal del OEP |

El archivo se conserva tal como se descargó: no se edita. Las columnas calculadas se generan en memoria y en los reportes de `resultados/auditoria/`.

## Verificar que tienes el mismo archivo

```bash
# Linux / macOS
sha256sum datos/actas_eg_2019.xlsx

# Windows (PowerShell)
Get-FileHash datos\actas_eg_2019.xlsx -Algorithm SHA256
```

Si el resultado no coincide con la huella de arriba, el archivo fue modificado o es otra versión; las cifras de `resultados/README.md` no serían comparables.

El significado de cada columna está en [`documentacion/diccionario_datos.md`](../documentacion/diccionario_datos.md).
