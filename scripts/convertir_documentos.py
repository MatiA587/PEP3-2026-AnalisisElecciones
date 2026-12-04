#!/usr/bin/env python3
"""Convierte documentos PDF y DOCX de documentacion/originales a Markdown."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "documentacion" / "originales"
DEST = ROOT / "documentacion" / "texto"

def slug(name: str) -> str:
    name = Path(name).stem
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")
    return name

def pdf_to_md(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Falta pypdf. Instala dependencias con: pip install -r requirements.txt") from exc
    reader = PdfReader(str(path))
    chunks = [f"# {path.stem}\n", f"> Fuente: `{path.name}`\n", f"> Páginas: {len(reader.pages)}\n"]
    for index, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        chunks.append(f"\n## Página {index}\n\n{text if text else '_No se pudo extraer texto de esta página (posiblemente escaneada)._'}\n")
    return "\n".join(chunks)

def docx_to_md(path: Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("Falta python-docx. Instala dependencias con: pip install -r requirements.txt") from exc
    doc = Document(str(path))
    chunks = [f"# {path.stem}\n", f"> Fuente: `{path.name}`\n"]
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style = paragraph.style.name if paragraph.style else ""
        if style.lower().startswith("heading"):
            level = re.search(r"(\d+)", style)
            n = min(int(level.group(1)), 6) if level else 2
            chunks.append(f"{'#' * n} {text}\n")
        else:
            chunks.append(text + "\n")
    for ti, table in enumerate(doc.tables, 1):
        chunks.append(f"\n## Tabla {ti}\n")
        for row in table.rows:
            chunks.append("| " + " | ".join(cell.text.replace("\n", " ").strip() for cell in row.cells) + " |")
        chunks.append("\n")
    return "\n".join(chunks)

def main() -> int:
    if not SOURCE.exists():
        print(f"No existe la carpeta: {SOURCE}", file=sys.stderr)
        return 1
    DEST.mkdir(parents=True, exist_ok=True)
    files = sorted([*SOURCE.glob("*.pdf"), *SOURCE.glob("*.docx"), *SOURCE.glob("*.PDF"), *SOURCE.glob("*.DOCX")])
    if not files:
        print(f"No se encontraron PDF ni DOCX en {SOURCE}")
        return 0
    converted = 0
    for path in files:
        try:
            content = pdf_to_md(path) if path.suffix.lower() == ".pdf" else docx_to_md(path)
            target = DEST / f"{slug(path.name)}.md"
            target.write_text(content.rstrip() + "\n", encoding="utf-8")
            print(f"OK: {path.name} -> {target.relative_to(ROOT)}")
            converted += 1
        except Exception as error:
            print(f"ERROR: {path.name}: {error}", file=sys.stderr)
    print(f"Conversión finalizada: {converted}/{len(files)} documento(s).")
    return 0 if converted == len(files) else 2

if __name__ == "__main__":
    raise SystemExit(main())
