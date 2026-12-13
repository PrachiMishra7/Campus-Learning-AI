"""Module 1B - quiz generation, validation and grading."""
from services import llm_service
from utils import prompt_templates as pt
from utils.text_chunker import sample_context

TYPES = {"Multiple-choice questions": "mcq", "True or False": "tf", "Short-answer questions": "short"}


def _clean(item, kind):
    q = str(item.get("question", "")).strip()
    if not q:
        return None
    out = {"type": kind, "question": q, "explanation": str(item.get("explanation", "")),
           "topic": str(item.get("topic", "General")) or "General"}
    ans = str(item.get("answer", "")).strip()
    if kind == "mcq":
        opts = [str(o).strip() for o in item.get("options", [])][:4]
        if len(opts) != 4:
            return None
        if ans.upper()[:1] in "ABCD" and len(ans) <= 2:  # letter -> option text
            ans = opts["ABCD".index(ans.upper()[0])]
        if ans not in opts:
            m = [o for o in opts if o.lower() == ans.lower()]
            if not m:
                return None
            ans = m[0]
        out.update(options=opts, answer=ans)
    elif kind == "tf":
        a = "True" if ans.lower().startswith("t") else "False"
        out.update(options=["True", "False"], answer=a)
    else:
        out.update(answer=ans, keywords=[str(k) for k in item.get("keywords", [])])
    return out


def generate_quiz(text, n, difficulty, qtype_label):
    kind = TYPES[qtype_label]
    data = llm_service.chat_json(pt.quiz_prompt(sample_context(text, 11000), n, difficulty, qtype_label),
                                 pt.SYSTEM_STUDY, 0.5, 6000)
    items = data.get("questions", data) if isinstance(data, dict) else data
    quiz = [c for c in (_clean(i, kind) for i in items if isinstance(i, dict)) if c]
    if not quiz:
        raise llm_service.LLMError("The model did not return usable questions. Please try again.")
    return quiz[:n]


def is_correct(item, ans) -> bool:
    if ans is None or str(ans).strip() == "":
        return False
    if item["type"] in ("mcq", "tf"):
        return str(ans).strip().lower() == item["answer"].strip().lower()
    kws = [k.lower() for k in item.get("keywords", [])]
    if not kws:
        return False
    return sum(k in str(ans).lower() for k in kws) / len(kws) >= 0.5


def grade(items, answers):
    results = [{"question": q["question"], "your": answers.get(i), "answer": q["answer"], "ok": is_correct(q, answers.get(i)),
                "explanation": q.get("explanation", ""), "topic": q.get("topic", "General")} for i, q in enumerate(items)]
    correct = sum(r["ok"] for r in results)
    total = len(items)
    revise = sorted({r["topic"] for r in results if not r["ok"]})
    return {"correct": correct, "incorrect": total - correct, "total": total,
            "pct": round(100 * correct / total, 1) if total else 0, "results": results, "revise": revise}
