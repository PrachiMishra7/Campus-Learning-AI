"""FastAPI backend wrapping Campus Learning AI modules without changing core logic."""
import base64
import json
import sys
import traceback
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402
load_dotenv(ROOT / ".env", override=True)

import config  # noqa: E402
from modules import infographic_generator as ig  # noqa: E402
from modules import question_predictor as qp  # noqa: E402
from modules import quiz_generator as qg  # noqa: E402
from modules import summarizer, video_generator as vg  # noqa: E402
from services import document_processor as dp  # noqa: E402
from services import export_service as ex  # noqa: E402
from services import llm_service  # noqa: E402
from utils.helpers import human_size, safe_filename, timestamp  # noqa: E402
from utils.text_chunker import split_sections  # noqa: E402

app = FastAPI(title="Campus Learning AI API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CACHE_FILE = ROOT / "generated" / ".session_cache.json"
PROGRESS = {"active": False, "pct": 0.0, "msg": ""}
STATE = {
    "docs": {},
    "active_doc": None,
    "stats": {"documents": 0, "quizzes": 0, "papers": 0, "infographics": 0, "videos": 0},
    "recent": [],
}


def _set_progress(frac: float, msg: str = "Working..."):
    PROGRESS["active"] = True
    PROGRESS["pct"] = round(min(max(float(frac), 0.0), 1.0) * 100, 1)
    PROGRESS["msg"] = msg


def _save_state():
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(STATE, ensure_ascii=False), encoding="utf-8")


def _load_or_seed():
    if CACHE_FILE.exists():
        try:
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            STATE["docs"] = data.get("docs", {})
            STATE["active_doc"] = data.get("active_doc")
            STATE["stats"].update(data.get("stats", {}))
            STATE["recent"] = data.get("recent", [])
        except Exception:
            pass
    if not STATE["docs"]:
        sample_dir = ROOT / "sample_input"
        if sample_dir.exists():
            for p in sorted(sample_dir.glob("*.txt")):
                text = p.read_text(encoding="utf-8")
                STATE["docs"][p.name] = {
                    "text": text,
                    "size": len(text.encode("utf-8")),
                    "type": "TXT",
                    "status": "Sample",
                    "chars": len(text),
                }
            if STATE["docs"]:
                STATE["active_doc"] = "sample_notes.txt" if "sample_notes.txt" in STATE["docs"] else next(iter(STATE["docs"]))
                STATE["stats"]["documents"] = len(STATE["docs"])
                STATE["recent"].insert(0, f"Seed · Loaded {len(STATE['docs'])} sample documents")
                _save_state()


_load_or_seed()


class SummarizeReq(BaseModel):
    doc_name: str
    summary_type: str = "Exam-Oriented Notes"
    section_index: Optional[int] = None


class QuizReq(BaseModel):
    doc_name: str
    num_questions: int = 5
    difficulty: str = "Medium"
    q_type: str = "Multiple-choice questions"
    section_index: Optional[int] = None


class PredictReq(BaseModel):
    syllabus_doc: str
    paper_docs: List[str] = []
    subject: str = "Subject"
    code: str = "CS101"
    total_marks: int = 100
    duration: str = "3 Hours"


class InfographicReq(BaseModel):
    doc_name: str
    theme: str = "Minimal Academic"
    aspect: str = "Portrait 9:16"
    topic: str = ""
    title: str = ""
    subtitle: str = ""


class UnitwiseReq(BaseModel):
    unit: dict
    marks: int = 5
    n: int = 3
    units: List[dict] = []


class VideoReq(BaseModel):
    doc_name: str
    style: str = "Cinematic Academic"
    duration: int = 15
    title: str = ""
    subtitle: str = ""


def _get_text(doc_name: str, section_index: Optional[int] = None) -> str:
    if doc_name not in STATE["docs"]:
        raise HTTPException(status_code=404, detail=f"Document '{doc_name}' not found")
    text = STATE["docs"][doc_name]["text"]
    if section_index is not None and section_index > 0:
        secs = split_sections(text)
        if 0 <= section_index - 1 < len(secs):
            return secs[section_index - 1][1]
    return text


@app.get("/api/health")
def health():
    ok, msg = llm_service.validate_connection()
    return {"ok": ok, "message": msg, "model": config.GROQ_MODEL}


@app.get("/api/progress")
def get_progress():
    return PROGRESS


@app.get("/api/gallery")
def get_gallery():
    infographics = sorted(config.SUBDIRS["infographics"].glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
    videos = sorted(config.SUBDIRS["videos"].glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    summaries = sorted(config.SUBDIRS["summaries"].glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {
        "infographics": [{"name": p.name, "path": str(p)} for p in infographics[:12]],
        "videos": [{"name": p.name, "path": str(p)} for p in videos[:12]],
        "summaries": [{"name": p.name, "path": str(p)} for p in summaries[:12]],
    }


@app.delete("/api/docs/{doc_name}")
def delete_doc(doc_name: str):
    if doc_name in STATE["docs"]:
        del STATE["docs"][doc_name]
        if STATE["active_doc"] == doc_name:
            STATE["active_doc"] = next(iter(STATE["docs"]), None)
        _save_state()
    return {"ok": True}


@app.post("/api/reset")
def reset_workspace():
    STATE["docs"] = {}
    STATE["active_doc"] = None
    STATE["stats"] = {"documents": 0, "quizzes": 0, "papers": 0, "infographics": 0, "videos": 0}
    STATE["recent"] = []
    if CACHE_FILE.exists():
        CACHE_FILE.unlink()
    _load_or_seed()
    return {"ok": True}


@app.get("/api/state")
def get_state():
    docs_meta = [
        {
            "name": name,
            "type": d["type"],
            "size": human_size(d["size"]),
            "chars": d["chars"],
            "status": d["status"],
            "preview": d["text"][:1200],
            "sections": [t for t, _ in split_sections(d["text"])],
        }
        for name, d in STATE["docs"].items()
    ]
    live_stats = {
        "documents": len(STATE["docs"]),
        "quizzes": max(STATE["stats"].get("quizzes", 0), len(list(config.SUBDIRS["quizzes"].glob("*.*"))) - (1 if (config.SUBDIRS["quizzes"] / ".gitkeep").exists() else 0)),
        "papers": max(STATE["stats"].get("papers", 0), len(list(config.SUBDIRS["papers"].glob("*.*"))) - (1 if (config.SUBDIRS["papers"] / ".gitkeep").exists() else 0)),
        "infographics": max(STATE["stats"].get("infographics", 0), len(list(config.SUBDIRS["infographics"].glob("*.png")))),
        "videos": max(STATE["stats"].get("videos", 0), len(list(config.SUBDIRS["videos"].glob("*.mp4")))),
    }
    return {
        "docs": docs_meta,
        "active_doc": STATE["active_doc"],
        "stats": live_stats,
        "recent": STATE["recent"],
    }


@app.post("/api/upload")
async def upload_doc(file: UploadFile = File(...)):
    data = await file.read()
    try:
        text = dp.extract_text(data, file.filename)
    except dp.DocumentError as e:
        raise HTTPException(status_code=400, detail=str(e))
    STATE["docs"][file.filename] = {
        "text": text,
        "size": len(data),
        "type": file.filename.rsplit(".", 1)[-1].upper(),
        "status": "Processed",
        "chars": len(text),
    }
    STATE["active_doc"] = file.filename
    STATE["stats"]["documents"] += 1
    STATE["recent"].insert(0, f"Document · {file.filename}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    return {"ok": True, "name": file.filename}


@app.post("/api/summarize")
def api_summarize(req: SummarizeReq):
    text = _get_text(req.doc_name, req.section_index)
    _set_progress(0.15, "Summarizing document...")
    try:
        res = summarizer.summarize(text, req.summary_type, progress=_set_progress)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        PROGRESS["active"] = False
    try:
        out_md = config.SUBDIRS["summaries"] / f"{safe_filename(req.doc_name)}_{timestamp()}.md"
        out_md.write_text(res, encoding="utf-8")
    except Exception:
        pass
    STATE["recent"].insert(0, f"Summary · {req.doc_name}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    return {"summary": res}


@app.post("/api/quiz")
def api_quiz(req: QuizReq):
    text = _get_text(req.doc_name, req.section_index)
    try:
        questions = qg.generate_quiz(text, req.num_questions, req.difficulty, req.q_type)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    STATE["stats"]["quizzes"] += 1
    try:
        out_q = config.SUBDIRS["quizzes"] / f"{safe_filename(req.doc_name)}_{timestamp()}.json"
        out_q.write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    STATE["recent"].insert(0, f"Quiz · {req.doc_name}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    return {"questions": questions}


@app.post("/api/predict")
def api_predict(req: PredictReq):
    syl_text = _get_text(req.syllabus_doc)
    try:
        units = qp.extract_syllabus(syl_text, 5)
        all_questions = []
        for pname in req.paper_docs:
            if pname in STATE["docs"]:
                _, qs = qp.extract_questions(STATE["docs"][pname]["text"], pname)
                all_questions.extend(qs)
        analysis = qp.analyse(units, all_questions)
        meta = {
            "subject": req.subject,
            "code": req.code,
            "total_marks": req.total_marks,
            "duration": req.duration,
            "n_a": 5,
            "marks_a": 2,
            "n_b": 5,
            "marks_b": 10,
        }
        paper = qp.generate_paper(meta, analysis, units, bool(all_questions))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    STATE["stats"]["papers"] += 1
    STATE["recent"].insert(0, f"Prediction · {req.syllabus_doc}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    return {"units": units, "analysis": analysis, "paper": paper, "meta": meta, "has_history": bool(all_questions)}


@app.post("/api/predict/unitwise")
def api_unitwise(req: UnitwiseReq):
    try:
        qs = qp.generate_unitwise(req.unit, req.marks, req.n, req.units or [req.unit])
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    return {"questions": qs}


@app.post("/api/infographic")
def api_infographic(req: InfographicReq):
    text = _get_text(req.doc_name)
    try:
        plan = ig.build_plan(text, req.topic)
        if req.title.strip():
            plan["title"] = req.title.strip()
        if req.subtitle.strip():
            plan["subtitle"] = req.subtitle.strip()
        art, note = ig.get_illustration(plan, req.theme, req.aspect)
        img = ig.render_infographic(plan, req.theme, req.aspect, art)
        out_png = config.SUBDIRS["infographics"] / f"{safe_filename(req.doc_name)}_{timestamp()}.png"
        out_pdf = config.SUBDIRS["infographics"] / f"{safe_filename(req.doc_name)}_{timestamp()}.pdf"
        img.save(out_png)
        out_pdf.write_bytes(ex.image_to_pdf(img))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    img_b64 = base64.b64encode(out_png.read_bytes()).decode("ascii")
    STATE["stats"]["infographics"] += 1
    STATE["recent"].insert(0, f"Infographic · {req.doc_name}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    return {"image_b64": img_b64, "pdf_path": str(out_pdf), "note": note or ""}


@app.post("/api/video")
def api_video(req: VideoReq):
    text = _get_text(req.doc_name)
    _set_progress(0.1, "Planning trailer scenes...")
    try:
        plan = vg.build_trailer_plan(text, req.title, req.subtitle, req.duration, req.style)
        out_mp4 = config.SUBDIRS["videos"] / f"{safe_filename(req.doc_name)}_{timestamp()}.mp4"
        video_path, note = vg.render(plan, req.style, str(out_mp4), progress=_set_progress)
        script = vg.script_text(plan)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        PROGRESS["active"] = False
    STATE["stats"]["videos"] += 1
    STATE["recent"].insert(0, f"Video · {req.doc_name}")
    STATE["recent"] = STATE["recent"][:10]
    _save_state()
    note_str = " · ".join(note) if isinstance(note, list) else (note or "")
    return {"video_path": str(video_path), "script": script, "note": note_str}


@app.post("/api/quiz/grade")
def api_grade(payload: dict):
    items = payload.get("questions", [])
    raw_ans = payload.get("answers", {})
    answers = {int(k): v for k, v in raw_ans.items()}
    return qg.grade(items, answers)


@app.post("/api/export/summary-pdf")
def api_export_summary(payload: dict):
    pdf_bytes = ex.summary_pdf(payload.get("title", "Summary"), payload.get("mode", "Notes"), payload.get("text", ""))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=summary.pdf"})


@app.post("/api/export/quiz-pdf")
def api_export_quiz(payload: dict):
    pdf_bytes = ex.quiz_pdf(payload.get("questions", []), payload.get("title", "Quiz"), with_answers=bool(payload.get("with_answers", False)))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=quiz.pdf"})


@app.post("/api/export/paper-pdf")
def api_export_paper(payload: dict):
    pdf_bytes = ex.paper_pdf(payload["paper"], payload["meta"], bool(payload.get("has_history", False)))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=predicted_paper.pdf"})


@app.post("/api/export/paper-key-pdf")
def api_export_paper_key(payload: dict):
    pdf_bytes = ex.answer_key_pdf(payload["paper"], payload["meta"])
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=paper_answer_key.pdf"})


@app.post("/api/export/analysis-pdf")
def api_export_analysis(payload: dict):
    pdf_bytes = ex.analysis_pdf(payload["analysis"], payload["meta"], bool(payload.get("has_history", False)))
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=topic_analysis.pdf"})


@app.get("/api/file")
def get_file(path: str):
    p = Path(path).resolve()
    if not p.exists() or ROOT not in p.parents:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(p)


DIST_DIR = ROOT / "frontend" / "dist"
if DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(DIST_DIR), html=True), name="frontend")
