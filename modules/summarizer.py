"""Module 1A - AI summarisation (map-reduce for large documents)."""
from services import llm_service
from utils import prompt_templates as pt
from utils.text_chunker import chunk_text, split_sections

DIRECT_LIMIT = 11000


def _condense(text, progress=None):
    chunks = chunk_text(text, 6000, 200)[:12]
    notes = []
    for i, c in enumerate(chunks, 1):
        notes.append(llm_service.chat(pt.condense_prompt(c, i, len(chunks)), pt.SYSTEM_STUDY, 0.2, 700))
        if progress:
            progress(i / (len(chunks) + 1), f"Reading part {i}/{len(chunks)}")
    return "\n\n".join(notes)


def summarize(text, mode, progress=None):
    """Return markdown summary for the chosen mode."""
    if mode == "Unit-Wise Summary":
        secs = split_sections(text)[:10]
        if secs:
            parts = []
            for i, (title, body) in enumerate(secs, 1):
                body = body[:9000]
                parts.append(f"## {title}\n" + llm_service.chat(
                    "Summarise this unit in a short paragraph followed by 3-5 key bullet points ('- ').\n\n" + body,
                    pt.SYSTEM_STUDY, 0.2, 700))
                if progress:
                    progress(i / len(secs), f"Summarising section {i}/{len(secs)}")
            return "\n\n".join(parts)
    source = text if len(text) <= DIRECT_LIMIT else _condense(text, progress)
    if progress:
        progress(0.95, "Writing final summary")
    return llm_service.chat(pt.summary_prompt(mode, source), pt.SYSTEM_STUDY, 0.3, 2500)
