"""Offline smoke test: runs every module end-to-end with the LLM mocked, so no API key is needed.
Run:  python tests/smoke_test.py
It verifies document extraction, quiz grading, topic analysis, PDF exports, infographic rendering
(all themes/ratios) and real MP4 rendering."""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import infographic_generator as ig, question_predictor as qp, quiz_generator as qg, summarizer, video_generator as vg  # noqa: E402
from services import document_processor as dp, export_service as ex, llm_service  # noqa: E402

PLAN = {"title": "Machine Learning Essentials", "subtitle": "From data to decisions in five ideas",
        "sections": [{"heading": h, "description": "Models learn patterns from data and improve with experience over time.",
                      "key_fact": "Learning improves performance P on task T."} for h in
                     ["Types of Learning", "Supervised Algorithms", "Unsupervised Methods", "Neural Networks", "Generative AI", "Ethics"]],
        "keywords": ["supervised", "clustering", "backpropagation", "overfitting", "RAG", "bias"],
        "process_flow": ["Collect", "Preprocess", "Train", "Evaluate", "Deploy"],
        "takeaway": "Good data and honest evaluation matter more than complex models.", "illustration_prompt": "neural network"}
SCENES = {"title": "ML Trailer", "subtitle": "Learn", "scenes": [
    {"number": i + 1, "duration": 3, "text": t, "caption": "A short caption explaining the idea.", "visual_description": "network",
     "background_style": "dark", "transition": tr} for i, (t, tr) in enumerate(
        [("Data Becomes Knowledge", "crossfade"), ("Supervised Learning", "slide"), ("Neural Networks", "fade"), ("Learn. Build. Lead.", "crossfade")])]}


def fake_json(prompt, *a, **k):
    if "infographic" in prompt:
        return PLAN
    if "trailer" in prompt:
        return SCENES
    if "extract the units" in prompt:
        return {"units": [{"unit": 1, "title": "Intro", "topics": ["overfitting", "bias-variance trade-off", "supervised learning"]},
                          {"unit": 2, "title": "Algorithms", "topics": ["decision trees", "confusion matrix", "support vector machines"]}]}
    if "Extract every exam question" in prompt:
        return {"year": "", "questions": [{"text": "Define overfitting.", "marks": 2}, {"text": "Explain decision trees.", "marks": 10}]}
    if "practice end-semester" in prompt:
        return {"sections": [{"name": "Section A", "instructions": "Answer all", "questions": [
            {"no": 1, "text": "Define overfitting.", "marks": 2, "unit": 1, "topic": "overfitting", "answer": "Memorising noise."}]}],
                "important_questions": [{"text": "Explain bias-variance.", "unit": 1}]}
    return {"questions": [
        {"question": "What is overfitting?", "options": ["A", "B", "C", "D"], "answer": "B", "explanation": "x", "topic": "Intro"},
        {"question": "Sigmoid outputs?", "options": ["0-1", "-1-1", "0-inf", "any"], "answer": "0-1", "explanation": "y", "topic": "Unit2"}]}


llm_service.chat_json = fake_json
llm_service.chat = lambda *a, **k: "## Topic\n- Machine learning learns from data.\n- **Overfitting** hurts generalisation."
ok = lambda m: print("PASS", m)  # noqa: E731

text = dp.extract_text((ROOT / "sample_input/sample_notes.txt").read_bytes(), "sample_notes.txt")
assert len(text) > 1000
ok("document extraction (TXT)")
for bad, name in [(b"", "a.txt"), (b"abc", "a.xyz"), (b"%PDF-1.4 garbage", "a.pdf")]:
    try:
        dp.extract_text(bad, name)
        raise SystemExit("should have failed")
    except dp.DocumentError:
        pass
ok("error handling: empty / unsupported / corrupted PDF")
# build real docx/pptx/pdf and read them back
from docx import Document
from pptx import Presentation
d = Document(); d.add_paragraph("Hello neural networks and deep learning content here."); b = io.BytesIO(); d.save(b)
assert "neural" in dp.extract_text(b.getvalue(), "t.docx")
p = Presentation(); s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = "Backpropagation overview slide"; b = io.BytesIO(); p.save(b)
assert "Backpropagation" in dp.extract_text(b.getvalue(), "t.pptx")
pdf = ex.summary_pdf("T", "Quick", "## Heading\n- point one is long enough to read fine here")
assert "Heading" in dp.extract_text(pdf, "t.pdf")
ok("DOCX / PPTX / PDF extraction")

assert summarizer.summarize(text, "Quick Summary")
assert summarizer.summarize(text * 4, "Unit-Wise Summary")
ok("summaries (direct + large/unit-wise)")
quiz = qg.generate_quiz(text, 5, "Easy", "Multiple-choice questions")
g = qg.grade(quiz, {0: quiz[0]["answer"], 1: "wrong"})
assert g["correct"] == 1 and g["total"] == 2 and g["revise"]
assert ex.quiz_pdf(quiz, "Q")[:4] == b"%PDF" and ex.quiz_pdf(quiz, "Q", True)[:4] == b"%PDF"
ok("quiz generation, grading, PDF + answer key")

units = qp.extract_syllabus("x", 2)
qs = []
for yr in ("2023", "2024"):
    _, q = qp.extract_questions("paper text " * 5, f"paper_{yr}.txt"); qs += q
an = qp.analyse(units, qs)
assert any(t["count"] for t in an["topics"]) and an["repeated"]
meta = dict(institution="Uni", subject="ML", code="CS501", total_marks=100, duration="3 Hours", n_a=1, marks_a=2, n_b=1, marks_b=5, distribution="")
paper = qp.generate_paper(meta, an, units, True)
for blob in (ex.paper_pdf(paper, meta, True), ex.answer_key_pdf(paper, meta), ex.analysis_pdf(an, meta, True)):
    assert blob[:4] == b"%PDF"
ok("question prediction analysis + 3 PDFs")

out = ROOT / "sample_outputs"; out.mkdir(exist_ok=True)
plan = ig.build_plan("x")
for theme in ig.THEMES:
    for asp in ig.ASPECTS:
        art, note = ig.get_illustration(plan, theme, asp)
        img = ig.render_infographic(plan, theme, asp, art)
        assert img.size == ig.ASPECTS[asp]
art, _ = ig.get_illustration(plan, "Modern Gradient", "Portrait 9:16")
ig.render_infographic(plan, "Modern Gradient", "Portrait 9:16", art).save(out / "sample_infographic_portrait.png")
ig.render_infographic(plan, "Minimal Academic", "Landscape 16:9", ig.get_illustration(plan, "Minimal Academic", "Landscape 16:9")[0]).save(out / "sample_infographic_landscape.png")
open(out / "sample_infographic.pdf", "wb").write(ex.image_to_pdf(ig.render_infographic(plan, "Modern Gradient", "Square 1:1", art)))
ok("infographic: 5 themes x 3 ratios, PNG/PDF")

tp = vg.build_trailer_plan("x", "", "", 15, "Cinematic Academic")
assert abs(tp["duration"] - 15) < 1.5, tp["duration"]
for style in vg.video_service.STYLES:
    path = out / f"sample_trailer_{style.split()[0].lower()}.mp4" if style == "Cinematic Academic" else Path("/tmp") / f"t_{style[:4]}.mp4"
    prog = []
    vg.render(tp, style, path, lambda f, m="": prog.append(f))
    assert path.stat().st_size > 20000 and prog
(out / "sample_trailer_script.txt").write_text(vg.script_text(tp))
ok("video: 4 styles rendered to MP4 with progress")
print("\nALL TESTS PASSED")
