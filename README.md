# 🎓 Campus Learning AI
An integrated Generative-AI learning platform (B.Tech CSE · Generative AI · CIA-3): **one Streamlit app, four AI modules, one shared document manager.**

## 1. Introduction
Campus Learning AI turns a student's own academic documents (PDF, DOCX, PPTX, TXT, CSV) into summaries, quizzes, predicted practice papers, infographics and a trailer video.

## 2. Problem statement
Students spend hours condensing notes, creating practice questions and guessing exam focus areas. Generic chatbots hallucinate and do not produce exportable study material from *their* documents.

## 3. Objectives
- Ground every output in the uploaded document (no invented facts).
- Provide four independent GenAI tools behind one dashboard.
- Produce real, downloadable outputs (TXT, PDF, PNG, MP4).
- Work with free tools, and degrade gracefully (honest errors + local fallbacks).

## 4. Features
| Module | Features |
|---|---|
| 1 Smart Study Assistant | 5 summary types · chapter selection · quiz (5/10/15/20 Qs, Easy/Medium/Hard, MCQ / True-False / Short) · one-question-at-a-time UI · score, accuracy, topics to revise · TXT/PDF/quiz/answer-key downloads |
| 2 AI Examination Predictor | syllabus + past-paper upload · question extraction · topic frequency & repeated questions · syllabus coverage gaps · Plotly dashboard · predicted paper (Section A/B) · unit-wise 2/5/10-mark questions · paper + answer key + analysis PDFs |
| 3 Visual Learning Studio | LLM content plan · AI or local illustration · Pillow typesetting (always-correct spelling) · 5 themes · 3 aspect ratios · PNG + PDF |
| 4 AI Learning Trailer Studio | LLM script + scenes · real MP4 via MoviePy/Pillow · 4 styles · 15/30/45/60 s · zoom/pan, text fades, crossfade/fade/slide transitions · optional music · MP4 + script TXT |

## 5. Technology stack
Streamlit · Python 3.10+ · Groq API (`llama-3.3-70b-versatile`) · PyMuPDF · python-docx · python-pptx · pandas · Plotly · ReportLab · Pillow · MoviePy 1.0.3 · Hugging Face Inference API (optional images).

## 6. Architecture
```
 app.py (Streamlit UI, session state, shared document manager)
   ├── modules/    summarizer · quiz_generator · question_predictor · infographic_generator · video_generator
   ├── services/   llm_service (Groq) · document_processor · image_service · video_service · export_service
   └── utils/      text_chunker · prompt_templates · helpers
 Uploaded file → extract text → chunk → LLM (JSON/Markdown) → Python post-processing → UI + export
```

## 7. Module notes
- **Large documents** are chunked (`utils/text_chunker.py`) and condensed map-reduce style.
- **Module 2** uses the LLM only to *extract* units/topics/questions; frequency, matching and repeated-question detection are plain Python so results are explainable. Without past papers it clearly switches to *syllabus-based practice*.
- **Module 3/4** never ask an image model to write text. Text is drawn with Pillow, so spelling is always correct.
- If the image API is missing/failing, a local generated illustration is used **and the UI tells you**.

## 8. Installation
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate          macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

## 9. Environment variables
```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Edit `.env`:
```
GROQ_API_KEY=...            # free key: https://console.groq.com/keys
IMAGE_API_KEY=...           # optional: Hugging Face token (https://huggingface.co/settings/tokens)
```

## 10. Run
```bash
streamlit run app.py
```
Open http://localhost:8501. Try `sample_input/` files (notes, syllabus, two past papers).

Self-tests (no API key needed): `python tests/smoke_test.py` and `python tests/ui_test.py`.

## 11. Screenshots
Save 4 screenshots in `screenshots/` as `01_summarizer_quiz.png`, `02_question_predictor.png`, `03_infographic.png`, `04_video_trailer.png` (plus optional `00_dashboard.png`), then run `python generate_report.py` to rebuild `Campus_Learning_AI_Project_Report.pdf` with them embedded.

## 12. Limitations
- Scanned/image-only PDFs are not OCR'd. Very long documents are sampled/chunked, so tiny details may be missed.
- Predictions are heuristic practice material, **not** the real exam.
- Topic matching is keyword-based; unusual wording can be mismatched.
- Short-answer quiz grading is keyword-based.
- Video has no music unless you add a licensed file to `assets/music/`; rendering a 60 s video takes ~1-3 minutes on a laptop.
- Free API tiers have rate limits.

## 13. Future enhancements
OCR for scans · embeddings/FAISS retrieval · AI narration (TTS) · user accounts and saved history · LLM-graded short answers.

## 14. References
Streamlit, Groq, MoviePy, ReportLab, Pillow, PyMuPDF documentation; Hugging Face Inference API; Lewis et al., *Retrieval-Augmented Generation*, NeurIPS 2020.

## Troubleshooting
- *"GROQ_API_KEY is missing"* → create `.env` and restart Streamlit.
- *MP4 won't render* → `pip install --upgrade imageio-ffmpeg` (bundles ffmpeg).
- *Rate limit* → wait a minute; the app auto-retries.
