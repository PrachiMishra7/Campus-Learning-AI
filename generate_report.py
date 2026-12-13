"""Builds Campus_Learning_AI_Project_Report.pdf. Embeds any screenshots found in ./screenshots."""
import io
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import PageBreak, Spacer

from services.export_service import H1, H2, SMALL, P, _build, _head

ROOT = Path(__file__).resolve().parent
SHOTS = [("00_dashboard.png", "Home dashboard"), ("01_summarizer_quiz.png", "Module 1 - Smart Study Assistant"),
         ("02_question_predictor.png", "Module 2 - AI Examination Predictor"), ("03_infographic.png", "Module 3 - Visual Learning Studio"),
         ("04_video_trailer.png", "Module 4 - AI Learning Trailer Studio")]


def architecture_png():
    from utils.helpers import get_font
    img = Image.new("RGB", (1500, 760), "white")
    d = ImageDraw.Draw(img)
    f, fb = get_font(26), get_font(28, True)

    def box(x, y, w, h, t, fill):
        d.rounded_rectangle([x, y, x + w, y + h], 18, fill=fill, outline=(40, 40, 110), width=3)
        for i, l in enumerate(t.split("\n")):
            d.text((x + w / 2, y + h / 2 + (i - (t.count("\n")) / 2) * 32), l, font=fb if i == 0 else f, fill=(20, 20, 60), anchor="mm")

    def arrow(x1, y1, x2, y2):
        d.line([x1, y1, x2, y2], fill=(90, 70, 200), width=5)
        d.polygon([(x2, y2), (x2 - 14, y2 - 10 if y2 == y1 else y2 - 14), (x2 - 14 if y2 == y1 else x2 + 10, y2 + 10 if y2 == y1 else y2 - 14)], fill=(90, 70, 200))

    box(40, 300, 260, 140, "Student\nUpload / download", (225, 232, 255))
    box(380, 270, 340, 200, "Streamlit UI (app.py)\nDashboard + 4 pages\nShared document store", (205, 215, 255))
    arrow(300, 370, 380, 370)
    for i, (t, c) in enumerate([("Summarizer + Quiz", (235, 225, 255)), ("Question Predictor", (235, 225, 255)),
                                ("Infographic", (235, 225, 255)), ("Video Trailer", (235, 225, 255))]):
        box(800, 40 + i * 175, 280, 120, "Module\n" + t, c)
        arrow(720, 370, 800, 100 + i * 175)
    for i, t in enumerate(["Groq LLM", "Image API / local art", "PDF / PNG / MP4 export"]):
        box(1180, 130 + i * 210, 290, 100, "Service\n" + t, (255, 240, 215))
        arrow(1080, 100 + i * 175 + (0 if i == 0 else 175 * i * .6), 1180, 180 + i * 210)
    b = io.BytesIO()
    img.save(b, "PNG")
    b.seek(0)
    return b


def scaled(path, maxw=16.5 * cm, maxh=21 * cm):
    w, h = Image.open(path).size
    s = min(maxw / w, maxh / h)
    return RLImage(str(path), w * s, h * s)


s = _head("Campus Learning AI", "An Integrated Generative AI Learning Platform - B.Tech CSE CIA-3 Project Report")
s += [P("1. Application overview", H2), P("Campus Learning AI is a single Streamlit web application with four Generative-AI modules sharing one "
      "document manager: (1) Smart Summarizer & Quiz Generator, (2) End-Sem Question Predictor, (3) AI Infographic Generator and "
      "(4) AI Video Trailer Generator. Every output is grounded in the uploaded document and is downloadable (TXT, PDF, PNG, MP4)."),
      P("2. Technology stack", H2),
      P("Streamlit; Python 3.10+; Groq API (llama-3.3-70b-versatile); PyMuPDF, python-docx, python-pptx, pandas; Plotly; ReportLab; "
        "Pillow; MoviePy; Hugging Face Inference API (optional illustrations)."),
      P("3. Architecture", H2), RLImage(architecture_png(), 16.5 * cm, 8.4 * cm),
      P("Layers: UI (app.py) -> modules (business logic) -> services (LLM, documents, images, video, export) -> utils (chunking, prompts).", SMALL),
      P("4. Modules", H2)]
for t, d in [("Module 1 - Smart Study Assistant", "Extracts text from PDF/DOCX/PPTX/TXT, offers five summary styles (map-reduce chunking for long files) and builds MCQ, True/False or short-answer quizzes. The quiz UI shows one question at a time and ends with score, accuracy, explanations and topics to revise."),
             ("Module 2 - AI Examination Predictor", "The LLM extracts syllabus units/topics and past-paper questions; Python computes topic frequency, unit weightage, repeated questions and coverage gaps (Plotly charts). A practice paper (Section A/B), answer key and analysis report are generated. Output is labelled as practice prediction, and as syllabus-based when no past papers exist."),
             ("Module 3 - Visual Learning Studio", "The LLM creates an infographic plan (title, 4-6 sections, key facts, keywords, process flow, takeaway). An illustration comes from an image API or a local generator, and Pillow typesets all text so spelling is always correct. Five themes, three aspect ratios, PNG/PDF export."),
             ("Module 4 - AI Learning Trailer Studio", "The LLM writes a scene-by-scene script; Pillow renders frames with zoom/pan and animated text; MoviePy encodes a real MP4 with crossfade, fade or slide transitions and optional music.")]:
    s += [P(f"**{t}.** {d}")]
s += [P("5. Implementation details", H2),
      P("Prompts are centralised in utils/prompt_templates.py; JSON responses are parsed and validated (invalid MCQs are dropped). API keys "
        "come from .env. Errors (missing key, corrupted PDF, rate limits, image API failure) show clear messages and never fake results. "
        "Offline tests (tests/smoke_test.py, tests/ui_test.py) exercise every module with a mocked LLM.")]
s += [P("6. Results", H2), P("Included sample outputs (sample_outputs/): rendered infographic (PNG/PDF) and a rendered MP4 trailer produced by the real "
                             "pipeline. AI-text outputs require your Groq key, so capture them when you run the app.")]
for f in ("sample_infographic_portrait.png",):
    p = ROOT / "sample_outputs" / f
    if p.exists():
        s += [scaled(p, 8 * cm, 14 * cm), P("Sample infographic (Modern Gradient, 9:16)", SMALL)]
s += [PageBreak(), P("7. Screenshots of the running application", H2)]
for fn, cap in SHOTS:
    p = ROOT / "screenshots" / fn
    if p.exists():
        s += [P(cap, H2), scaled(p), Spacer(1, 10)]
    else:
        s += [P(f"[{cap}: add screenshots/{fn} and re-run generate_report.py]", SMALL)]
s += [P("8. Limitations", H2), P("No OCR for scanned PDFs; keyword-based topic matching; predictions are practice material, not the real exam; "
                                  "free API rate limits; video rendering time grows with duration.")]
out = ROOT / "Campus_Learning_AI_Project_Report.pdf"
out.write_bytes(_build(s, "Campus Learning AI Report"))
print("wrote", out)
