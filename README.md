# Campus Learning AI

An integrated Generative-AI academic learning platform with a **React + FastAPI SaaS web app** (and a built-in **Streamlit** interface), powered by four AI modules and one shared persistent document workspace.

---

## Core Capabilities

Campus Learning AI transforms your own academic documents (**PDF, DOCX, PPTX, TXT, CSV**) into:
1. **Structured Summaries & Interactive Scored Quizzes**
2. **Exam Trend Analysis & Predicted Practice Question Papers**
3. **Themed, Accurately-Typeset Educational Infographics (PNG & PDF)**
4. **Multi-Scene Educational Trailer Videos (MP4 & Script)**

Every workspace starts pre-seeded with ready-to-test academic files in `sample_input/` and automatically persists uploaded documents, stats, and activity across refreshes (`generated/.session_cache.json`).

---

## Modules Overview

| Module | Name | Features | Exports |
|---|---|---|---|
| **01** | **Study Assistant** | 5 summary modes (*Quick Summary*, *Detailed Summary*, *Exam-Oriented Notes*, *Bullet-Point Revision Notes*, *Unit-Wise Summary*) · chapter/section scoping · step-by-step interactive quiz (5/10/15/20 Qs; *Easy/Medium/Hard*; *MCQ / True-False / Short-answer*) · Flashcard flip mode · Retake quiz · automatic grading, scorecards, explanations & topics to revise | Summary `.pdf` / `.txt`, Quiz `.pdf`, Answer Key `.pdf` |
| **02** | **Exam Predictor** | Syllabus unit/topic extraction · past-paper question extraction · topic frequency & marks analysis · unit-wise breakdown · syllabus coverage gaps · repeated-question detection · customizable paper metadata (*Subject, Course Code, Marks, Duration*) · Section A/B predicted paper + model answers | Predicted Paper `.pdf`, Answer Key `.pdf`, Topic Analysis `.pdf` |
| **03** | **Visual Studio** | LLM content planner · AI illustration (Hugging Face FLUX) with built-in offline artwork fallback · Pillow layout engine with auto-fit typography · 5 themes (*Minimal Academic, Modern Gradient, Scientific Illustration, Corporate Professional, Colorful Educational*) · 3 aspect ratios (*9:16, 1:1, 16:9*) · optional focus topic | High-res `.png` & `.pdf` |
| **04** | **Trailer Studio** | LLM scene & script planner · 4 visual styles (*Cinematic Academic, Futuristic Technology, Minimal Educational, Documentary Style*) · 15/30/45/60s durations · custom title/subtitle · MoviePy + Pillow rendering with transitions & optional music | `.mp4` video & `.txt` script |

---

## Architecture

```text
campus-learning-ai/
├── frontend/               # React + Vite + Framer Motion + Lucide SaaS UI
├── backend/main.py         # FastAPI REST API wrapping all Python modules & exports
├── app.py                  # Standalone Streamlit UI (alternative interface)
├── modules/
│   ├── summarizer.py       # Map-reduce document summarisation
│   ├── quiz_generator.py   # Quiz generation, validation & grading
│   ├── question_predictor.py # Syllabus extraction, paper analysis & prediction
│   ├── infographic_generator.py # Content plan + Pillow infographic composition
│   └── video_generator.py  # Trailer scene planning & script builder
├── services/
│   ├── llm_service.py      # Groq API client with retries & JSON repair
│   ├── document_processor.py # PDF, DOCX, PPTX, TXT, CSV text extraction
│   ├── image_service.py    # Hugging Face Inference API + offline fallback art
│   ├── video_service.py    # MoviePy + Pillow MP4 renderer
│   └── export_service.py   # ReportLab PDF generators
├── utils/                  # Prompt templates, chunking, font & wrapping helpers
├── sample_input/           # Pre-seeded notes, syllabus, and 2023/2024 past papers
├── tests/                  # Smoke & UI automated tests
├── config.py               # Environment & path configuration
└── requirements.txt        # Python dependencies
```

---

## Installation

### 1. Python Environment
```powershell
cd campus-learning-ai
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment Variables
```powershell
copy .env.example .env          # macOS/Linux: cp .env.example .env
```
Edit `.env`:
```env
GROQ_API_KEY=gsk_...                    # Required: https://console.groq.com/keys
GROQ_MODEL=openai/gpt-oss-120b          # Or openai/gpt-oss-20b for faster responses
IMAGE_API_KEY=hf_...                    # Optional: https://huggingface.co/settings/tokens
```

### 3. Frontend Dependencies
```powershell
cd frontend
npm install
```

---

## Running the App

### Option A: React + FastAPI SaaS App (Recommended)
Open two terminals inside `campus-learning-ai/`:

**Terminal 1 — FastAPI Backend (`http://localhost:8000`):**
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — React Frontend (`http://localhost:5173`):**
```powershell
cd frontend
npm run dev
```

### Option B: Streamlit App (`http://localhost:8501`)
```powershell
streamlit run app.py
```

---

## API Endpoints (FastAPI)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Validates Groq API key and active model |
| `GET` | `/api/state` | Returns loaded documents, sections, stats, and recent activity |
| `POST` | `/api/upload` | Uploads and extracts text from PDF/DOCX/PPTX/TXT/CSV |
| `POST` | `/api/summarize` | Generates summary for a document or specific section |
| `POST` | `/api/quiz` | Generates MCQ / True-False / Short-answer quiz |
| `POST` | `/api/quiz/grade` | Grades submitted quiz answers and returns topics to revise |
| `POST` | `/api/predict` | Runs syllabus + past-paper analysis and generates a practice paper |
| `POST` | `/api/infographic` | Generates PNG + PDF infographic |
| `POST` | `/api/video` | Renders MP4 trailer video and script |
| `POST` | `/api/export/*` | Streams downloadable PDFs (`summary-pdf`, `quiz-pdf`, `paper-pdf`, `paper-key-pdf`, `analysis-pdf`) |

---

## Deployment (Render / Docker)

The repository includes a multi-stage `Dockerfile`, `.dockerignore`, and `render.yaml` to deploy both the React frontend and FastAPI backend as **one single Web Service**:

1. Push your code to GitHub.
2. In [Render](https://dashboard.render.com), click **New +** → **Blueprint** (or **Web Service** with **Language: Docker**).
3. Connect `PrachiMishra7/Campus-Learning-AI` (`main` branch).
4. Set environment variables: `GROQ_API_KEY`, `GROQ_MODEL` (e.g. `openai/gpt-oss-120b`), and optional `IMAGE_API_KEY`.
5. Click **Deploy**. FastAPI serves the built React app at `/` and the API at `/api/*`.

---

## Tests

```powershell
python tests/smoke_test.py
python tests/ui_test.py
```

---

## Limitations & Troubleshooting
- Scanned/image-only PDFs are not OCR'd; very large documents are automatically chunked/condensed.
- Exam predictions are heuristic study practice material, **not** actual exam questions.
- **404 `model_not_found`**: Check which models are enabled on your Groq key and update `GROQ_MODEL` in `.env`.
- **MP4 fails to render**: Ensure `moviepy==1.0.3` and `imageio-ffmpeg` are installed in the active `.venv`.
