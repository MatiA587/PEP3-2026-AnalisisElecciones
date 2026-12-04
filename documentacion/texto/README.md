# Documentos convertidos a Markdown

Esta carpeta contiene versiones de texto generadas desde los archivos originales de `documentacion/originales/`.

Desde la raíz del repositorio ejecuta:

```bash
python -m pip install -r requirements.txt
python scripts/convertir_documentos.py
```

Los archivos Markdown son derivados de consulta; los originales no se modifican. Si un PDF contiene páginas escaneadas sin capa de texto, será necesario aplicar OCR por separado.
