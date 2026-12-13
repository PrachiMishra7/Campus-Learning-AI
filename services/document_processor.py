"""Extract plain text from PDF, DOCX, PPTX, TXT and CSV uploads."""
import io
import re

import config

SUPPORTED = {".pdf", ".docx", ".txt", ".pptx", ".csv"}


class DocumentError(Exception):
    """Raised with a student-friendly message when a document cannot be processed."""


def _clean(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_text(data: bytes, filename: str) -> str:
    ext = "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in SUPPORTED:
        raise DocumentError(f"Unsupported format '{ext or filename}'. Use PDF, DOCX, PPTX, TXT or CSV.")
    if not data:
        raise DocumentError("The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise DocumentError(f"File is larger than {config.MAX_UPLOAD_MB} MB. Please upload a smaller file.")
    try:
        if ext == ".pdf":
            text = _pdf(data)
        elif ext == ".docx":
            text = _docx(data)
        elif ext == ".pptx":
            text = _pptx(data)
        elif ext == ".csv":
            text = _csv(data)
        else:
            text = data.decode("utf-8", errors="replace")
    except DocumentError:
        raise
    except Exception as e:  # corrupted / password-protected files
        raise DocumentError(f"Could not read '{filename}' - the file may be corrupted or protected ({type(e).__name__}).")
    text = _clean(text)
    if len(text) < 20:
        raise DocumentError("No readable text found (scanned image PDFs need OCR, which is not included).")
    return text


def _pdf(data: bytes) -> str:
    import pymupdf
    doc = pymupdf.open(stream=data, filetype="pdf")
    if doc.needs_pass:
        raise DocumentError("This PDF is password protected.")
    return "\n\n".join(page.get_text() for page in doc)


def _docx(data: bytes) -> str:
    from docx import Document
    d = Document(io.BytesIO(data))
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(parts)


def _pptx(data: bytes) -> str:
    from pptx import Presentation
    prs, out = Presentation(io.BytesIO(data)), []
    for i, slide in enumerate(prs.slides, 1):
        out.append(f"Slide {i}")
        for shape in slide.shapes:
            if shape.has_text_frame:
                out.extend(p.text for p in shape.text_frame.paragraphs if p.text.strip())
        if slide.has_notes_slide:
            out.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(out)


def _csv(data: bytes) -> str:
    import pandas as pd
    df = pd.read_csv(io.BytesIO(data))
    note = f"CSV with {len(df)} rows and columns: {', '.join(map(str, df.columns))}\n"
    return note + df.head(300).to_string(index=False)
