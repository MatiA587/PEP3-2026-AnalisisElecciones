# Scripts

Ejecutar siempre desde la raíz del repositorio.

## `auditoria_dataset.py`

Audita la integridad aritmética y documental de `datos/actas_eg_2019.xlsx` (hoja `Data`).

- **Entrada:** `datos/actas_eg_2019.xlsx`. Si no existe, el script se detiene con un mensaje indicando dónde colocarlo.
- **Salida:** 9 CSV en `resultados/auditoria/` (descritos en `resultados/README.md`).
- **Dependencias:** `pandas` y `openpyxl` (`pip install -r requirements.txt`).
- **Comprobaciones:**
  1. Columnas obligatorias presentes (si falta alguna, el script se detiene y las lista).
  2. Duplicados de la clave `País + Código Mesa + Elección` (se reportan, no se eliminan).
  3. `Votos Válidos` frente a la suma de las 9 organizaciones.
  4. Votos válidos + blancos + nulos frente a `Inscritos` (alerta solo si el conteo supera a los inscritos).
  5. Valores nulos y cadenas vacías por columna.
- **Decisiones de diseño:** `Código Mesa` se lee como texto porque es un identificador; las columnas numéricas se convierten con `errors="coerce"` (un valor no numérico pasa a nulo y queda registrado en el reporte de faltantes).

```bash
python -m pip install -r requirements.txt
python scripts/auditoria_dataset.py
```

## `convertir_documentos.py`

Convierte los PDF y DOCX de `documentacion/originales/` a Markdown en `documentacion/texto/` (un `.md` por documento, con el mismo nombre).

- **Dependencias:** `pypdf` y `python-docx`. **No están en `requirements.txt`**; instálalas aparte:

  ```bash
  python -m pip install pypdf python-docx
  ```

- Los PDF se separan por página (`## Página N`). Del DOCX se extraen párrafos y tablas.
- Si una página no tiene texto extraíble (PDF escaneado) lo indica en el Markdown.
- Si un documento falla, el script informa cuál y termina con error.
- Los `.md` resultantes son extracciones automáticas: pueden perder el formato original. Consulta siempre el original.

## Ejecución automática

`.github/workflows/convertir-documentos.yml` ejecuta `convertir_documentos.py` en cada `push` a `main` (salvo que solo cambien archivos de `documentacion/texto/`) y guarda los `.md` actualizados con un commit del bot `github-actions`. También puede lanzarse a mano desde la pestaña *Actions* (`workflow_dispatch`). Haz `git pull` antes de trabajar para recibir esos commits.
