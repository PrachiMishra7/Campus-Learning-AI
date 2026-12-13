"""Chunking utilities so large documents can be processed piece by piece."""
import re


def chunk_text(text: str, max_chars: int = 6000, overlap: int = 250) -> list:
    """Split text into chunks on paragraph boundaries (with a small overlap)."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []
    chunks, cur = [], ""
    for para in re.split(r"\n\s*\n|\n", text):
        if len(cur) + len(para) + 1 > max_chars and cur:
            chunks.append(cur.strip())
            cur = cur[-overlap:] + "\n"
        while len(para) > max_chars:  # very long paragraph
            chunks.append(para[:max_chars])
            para = para[max_chars - overlap:]
        cur += para + "\n"
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


_HEAD = re.compile(r"^\s*((unit|chapter|module|section|topic)\s*[-:]?\s*([0-9]+|[ivx]+)\b.*|[0-9]{1,2}\.\s+[A-Z][^\n]{3,70})$",
                   re.IGNORECASE)


def split_sections(text: str) -> list:
    """Heuristically split text into (title, body) sections by Unit/Chapter/numbered headings."""
    sections, title, buf = [], None, []
    for line in text.splitlines():
        if _HEAD.match(line) and len(line) < 90:
            if title is not None and "".join(buf).strip():
                sections.append((title, "\n".join(buf).strip()))
            elif title is None and "".join(buf).strip():
                sections.append(("Introduction", "\n".join(buf).strip()))
            title, buf = line.strip(), []
        else:
            buf.append(line)
    if title is not None and "".join(buf).strip():
        sections.append((title, "\n".join(buf).strip()))
    if len(sections) < 2:  # no headings detected -> equal parts
        parts = chunk_text(text, 5000, 0)
        return [(f"Part {i + 1}", p) for i, p in enumerate(parts)] if len(parts) > 1 else []
    return sections


def sample_context(text: str, max_chars: int = 12000) -> str:
    """Return up to max_chars of text sampled evenly across the whole document."""
    if len(text) <= max_chars:
        return text
    chunks = chunk_text(text, 3000, 0)
    n = max(1, max_chars // 3000)
    step = len(chunks) / n
    return "\n\n".join(chunks[int(i * step)] for i in range(n))
