"""Module 2 - previous-paper analysis, syllabus mapping and practice-paper prediction."""
import re

from services import llm_service
from utils import prompt_templates as pt
from utils.text_chunker import chunk_text, sample_context

_STOP = set("the a an of and or to in on for with is are be by from as at that this these those what which explain describe "
            "discuss write short note define differentiate between briefly give examples list state how why when where "
            "compare using with into about its their your you can does".split())


def _tokens(s):
    out = []
    for w in re.findall(r"[a-z0-9]+", s.lower()):
        if w in _STOP or len(w) < 3:
            continue
        out.append(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out


def extract_syllabus(text, n_units):
    data = llm_service.chat_json(pt.syllabus_prompt(sample_context(text, 12000), n_units), pt.SYSTEM_STUDY, 0.1, 3000)
    raw_units = data.get("units", data) if isinstance(data, dict) else data
    if isinstance(raw_units, dict):
        raw_units = list(raw_units.values())
    units = []
    for i, u in enumerate(raw_units if isinstance(raw_units, list) else [], 1):
        if isinstance(u, str):
            u = {"unit": i, "title": u, "topics": [u]}
        if not isinstance(u, dict):
            continue
        topics = [str(t).strip() for t in u.get("topics", []) if str(t).strip()]
        if topics:
            units.append({"unit": int(u.get("unit", i)) if str(u.get("unit", i)).isdigit() else i,
                          "title": str(u.get("title", f"Unit {i}")), "topics": topics})
    if not units:
        raise llm_service.LLMError("Could not find units/topics in the syllabus. Check the uploaded file.")
    return units


def extract_questions(text, label):
    """Extract questions from one paper -> (year_label, [{text, marks, year}])."""
    year = (re.search(r"(20\d\d|19\d\d)", label) or [None])[0]
    qs = []
    for chunk in chunk_text(text, 7000, 200)[:4]:
        d = llm_service.chat_json(pt.questions_prompt(chunk, label), pt.SYSTEM_STUDY, 0.0, 3500)
        year = year or str(d.get("year") or "").strip() or None
        for q in d.get("questions", []):
            t = str(q.get("text", "")).strip()
            if len(t) > 8:
                m = q.get("marks", 0)
                qs.append({"text": t, "marks": int(m) if str(m).isdigit() else 0})
    year = year or label
    for q in qs:
        q["year"] = year
    return year, qs


def match_topic(question, units):
    qt, ql, best, bs = set(_tokens(question)), question.lower(), (None, None), 0.0
    for u in units:
        for t in u["topics"]:
            tt = set(_tokens(t))
            if not tt:
                continue
            score = 1.5 if t.lower() in ql else len(qt & tt) / len(tt)
            if score > bs:
                bs, best = score, (u["unit"], t)
    return best if bs >= 0.5 else (None, None)


def _jacc(a, b):
    a, b = set(_tokens(a)), set(_tokens(b))
    return len(a & b) / len(a | b) if a and b else 0


def analyse(units, questions):
    rows = {(u["unit"], t): {"unit": u["unit"], "topic": t, "count": 0, "marks": 0, "years": set()}
            for u in units for t in u["topics"]}
    unit_stats = {u["unit"]: {"questions": 0, "marks": 0, "seen": set()} for u in units}
    year_unit, unmatched = {}, []
    for q in questions:
        unit, topic = match_topic(q["text"], units)
        if topic is None:
            unmatched.append(q)
            continue
        r = rows[(unit, topic)]
        r["count"] += 1
        r["marks"] += q["marks"]
        r["years"].add(q["year"])
        us = unit_stats[unit]
        us["questions"] += 1
        us["marks"] += q["marks"]
        us["seen"].add(topic)
        year_unit[(q["year"], unit)] = year_unit.get((q["year"], unit), 0) + 1
    topics = [{**r, "years": sorted(r["years"])} for r in rows.values()]
    unit_rows = [{"unit": u["unit"], "title": u["title"], "questions": unit_stats[u["unit"]]["questions"],
                  "marks": unit_stats[u["unit"]]["marks"], "total_topics": len(u["topics"]),
                  "covered": len(unit_stats[u["unit"]]["seen"])} for u in units]
    repeated = []
    for i, a in enumerate(questions):
        for b in questions[i + 1:]:
            if a["year"] != b["year"] and _jacc(a["text"], b["text"]) >= 0.6:
                if not any(_jacc(r["text"], a["text"]) >= 0.8 for r in repeated):
                    repeated.append({"text": a["text"], "years": sorted({a["year"], b["year"]})})
    return {"topics": topics, "units": unit_rows, "gaps": [t for t in topics if t["count"] == 0],
            "repeated": repeated, "unmatched": len(unmatched), "total_questions": len(questions),
            "year_unit": [{"year": y, "unit": u, "count": c} for (y, u), c in sorted(year_unit.items())]}


def analysis_text(analysis, units):
    top = sorted(analysis["topics"], key=lambda r: -r["count"])[:12]
    lines = ["Most frequent topics: " + "; ".join(f"{t['topic']} (Unit {t['unit']}, {t['count']}x)" for t in top if t["count"])]
    lines.append("Unit weightage (marks): " + "; ".join(f"Unit {u['unit']}={u['marks']}" for u in analysis["units"]))
    lines.append("Not recently asked: " + ", ".join(g["topic"] for g in analysis["gaps"][:15]))
    lines.append("Repeated questions: " + " | ".join(r["text"][:80] for r in analysis["repeated"][:5]))
    return "\n".join(lines)


def syllabus_text(units):
    return "\n".join(f"Unit {u['unit']} - {u['title']}: " + ", ".join(u["topics"]) for u in units)


def generate_paper(meta, analysis, units, has_history):
    data = llm_service.chat_json(pt.paper_prompt(meta, analysis_text(analysis, units), syllabus_text(units), has_history),
                                 pt.SYSTEM_STUDY.replace("Use ONLY the provided document", "Use the provided analysis and syllabus"),
                                 0.6, 7000)
    secs = [s for s in data.get("sections", []) if s.get("questions")]
    if not secs:
        raise llm_service.LLMError("The model returned an empty paper. Please click Generate again.")
    for s in secs:
        for i, q in enumerate(s["questions"], 1):
            q.setdefault("no", i)
            q.setdefault("marks", 0)
    return {"sections": secs, "important_questions": data.get("important_questions", [])}


def generate_unitwise(unit, marks, n, units):
    data = llm_service.chat_json(pt.unitwise_prompt(unit, marks, n, syllabus_text(units)), "You are an expert examiner.", 0.6, 3500)
    return data.get("questions", [])
