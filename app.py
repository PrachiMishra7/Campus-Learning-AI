"""Campus Learning AI - one Streamlit app, four Generative-AI modules, shared document manager."""
import json
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import config
from modules import infographic_generator as ig
from modules import question_predictor as qp
from modules import quiz_generator as qg
from modules import summarizer, video_generator as vg
from services import document_processor as dp
from services import export_service as ex
from services import image_service, llm_service
from utils.helpers import human_size, safe_filename, timestamp
from utils.text_chunker import split_sections

st.set_page_config(page_title="Campus Learning AI", page_icon="🎓", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}
html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
.stApp { background-color: #0b0d12; color: #f8fafc; }
.block-container > div { animation: fadeInUp 0.35s cubic-bezier(0.16, 1, 0.3, 1); }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.75rem; padding-bottom: 3rem; max-width: 1200px; }
section[data-testid="stSidebar"] { background-color: #10131a; border-right: 1px solid #1e2330; }
h1, h2, h3, h4 { color: #f8fafc !important; letter-spacing: -0.025em; font-weight: 600; }

.hero {
    padding: 28px 32px;
    border-radius: 12px;
    background-color: #161922;
    border: 1px solid #262b38;
    margin-bottom: 24px;
}
.hero h1 { margin: 0 0 6px 0; font-size: 1.9rem; font-weight: 700; color: #ffffff !important; }
.hero p { margin: 0; color: #9ca3af; font-size: 0.98rem; line-height: 1.5; }

.mod-card {
    padding: 20px;
    border-radius: 12px;
    background-color: #161922;
    border: 1px solid #232734;
    min-height: 175px;
    transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s ease, background-color 0.2s ease, box-shadow 0.2s ease;
}
.mod-card:hover {
    transform: translateY(-3px);
    border-color: #3b82f6;
    background-color: #1a1e29;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
}
.mod-card .num { color: #60a5fa; font-weight: 600; font-size: 0.75rem; letter-spacing: 0.06em; text-transform: uppercase; }
.mod-card .ic { font-size: 1.6rem; margin: 6px 0 4px; }
.mod-card h4 { margin: 4px 0 6px; color: #f9fafb; font-size: 1.05rem; }
.mod-card p { color: #9ca3af; font-size: 0.88rem; line-height: 1.45; margin: 0; }

.stat {
    padding: 16px;
    border-radius: 10px;
    background-color: #161922;
    border: 1px solid #232734;
    text-align: left;
}
.stat b { font-size: 1.65rem; color: #f9fafb; display: block; font-weight: 600; }
.stat span { color: #9ca3af; font-size: 0.8rem; }

.pagehead {
    padding: 18px 22px;
    border-radius: 12px;
    background-color: #161922;
    border: 1px solid #232734;
    border-left: 3px solid #3b82f6;
    margin-bottom: 20px;
}
.pagehead h2 { margin: 0; font-size: 1.45rem; }
.pagehead p { margin: 4px 0 0; color: #9ca3af; font-size: 0.92rem; }

.stButton>button, .stDownloadButton>button {
    border-radius: 8px;
    border: 1px solid #2e3446;
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 500;
    padding: 0.45rem 1rem;
    transition: background-color 0.15s ease, border-color 0.15s ease;
}
.stButton>button:hover, .stDownloadButton>button:hover {
    background-color: #1d4ed8;
    border-color: #3b82f6;
}

div[data-testid="stExpander"], .stTabs [data-baseweb="tab-panel"] {
    border-radius: 10px;
}

.note {
    padding: 12px 16px;
    border-left: 3px solid #3b82f6;
    background-color: #161922;
    border-top: 1px solid #232734;
    border-right: 1px solid #232734;
    border-bottom: 1px solid #232734;
    border-radius: 8px;
    color: #d1d5db;
    font-size: 0.9rem;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

PAGES = ["Overview", "Study Assistant", "Exam Predictor",
         "Visual Studio", "Trailer Studio", "About"]

# ---------------------------------------------------------------- state
_CACHE_FILE = Path(__file__).resolve().parent / "generated" / ".session_cache.json"
DEFAULTS = {"docs": {}, "active_doc": None, "doc_sigs": set(), "stats": dict(documents=0, quizzes=0, papers=0, infographics=0, videos=0),
            "recent": [], "summary": None, "quiz": None, "m2": {}, "info": None, "video": None}


def _load_state():
    if "_loaded_cache" in st.session_state:
        return
    st.session_state["_loaded_cache"] = True
    if _CACHE_FILE.exists():
        try:
            data = json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
            st.session_state.docs = data.get("docs", {})
            st.session_state.active_doc = data.get("active_doc")
            st.session_state.doc_sigs = set(data.get("doc_sigs", []))
            st.session_state.stats.update(data.get("stats", {}))
            st.session_state.recent = data.get("recent", [])
            if data.get("page") in PAGES:
                st.session_state.page = data["page"]
            for key in ("summary", "quiz", "m2"):
                if key in data and data[key] is not None:
                    st.session_state[key] = data[key]
        except Exception:
            pass


def _save_state():
    try:
        _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "docs": st.session_state.docs,
            "active_doc": st.session_state.active_doc,
            "doc_sigs": list(st.session_state.doc_sigs),
            "stats": st.session_state.stats,
            "recent": st.session_state.recent,
            "page": st.session_state.page,
            "summary": st.session_state.summary,
            "quiz": st.session_state.quiz,
            "m2": st.session_state.m2,
        }
        _CACHE_FILE.write_text(json.dumps(payload, ensure_ascii=False, default=str), encoding="utf-8")
    except Exception:
        pass


def _seed_sample_data():
    sample_dir = Path(__file__).resolve().parent / "sample_input"
    if not sample_dir.exists():
        return
    for p in sorted(sample_dir.glob("*.txt")):
        try:
            text = p.read_text(encoding="utf-8")
            st.session_state.docs[p.name] = dict(
                text=text, size=len(text.encode("utf-8")), type="TXT", status="Sample ✅", chars=len(text)
            )
            st.session_state.doc_sigs.add(f"{p.name}:{len(text.encode('utf-8'))}")
        except Exception:
            pass
    if st.session_state.docs:
        st.session_state.active_doc = "sample_notes.txt" if "sample_notes.txt" in st.session_state.docs else next(iter(st.session_state.docs))
        st.session_state.stats["documents"] = len(st.session_state.docs)
        st.session_state.recent.append(f"{time.strftime('%H:%M')} · Seed · Loaded {len(st.session_state.docs)} sample documents")
        _save_state()


for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v
_load_state()
if not st.session_state.docs and not _CACHE_FILE.exists():
    _seed_sample_data()
if "page" not in st.session_state:
    st.session_state.page = PAGES[0]


def log(kind, label):
    st.session_state.recent.insert(0, f"{time.strftime('%H:%M')} · {kind} · {label}")
    st.session_state.recent = st.session_state.recent[:8]
    _save_state()


def header(icon, title, sub):
    st.markdown(f'<div class="pagehead"><h2>{icon} {title}</h2><p>{sub}</p></div>', unsafe_allow_html=True)


def need_llm() -> bool:
    if not llm_service.is_configured():
        st.error("🔑 GROQ_API_KEY is not configured. Copy `.env.example` to `.env`, add your key, and restart the app.")
        return False
    return True


def progress_bar():
    bar = st.progress(0.0, text="Starting...")
    return lambda f, msg="Working...": bar.progress(min(max(float(f), 0.0), 1.0), text=msg), bar


# ---------------------------------------------------------------- shared document manager
def ingest(uploaded) -> bool:
    data = uploaded.getvalue()
    sig = f"{uploaded.name}:{len(data)}"
    if sig in st.session_state.doc_sigs:
        st.session_state.active_doc = uploaded.name
        return True
    try:
        text = dp.extract_text(data, uploaded.name)
    except dp.DocumentError as e:
        st.error(f"❌ {uploaded.name}: {e}")
        return False
    st.session_state.docs[uploaded.name] = dict(text=text, size=len(data), type=uploaded.name.rsplit(".", 1)[-1].upper(),
                                                status="Processed ✅", chars=len(text))
    st.session_state.doc_sigs.add(sig)
    st.session_state.active_doc = uploaded.name
    st.session_state.stats["documents"] += 1
    log("Document", uploaded.name)
    _save_state()
    return True


def document_panel(key, allow_upload=True):
    """Shared selector + uploader. Returns (name, text) or None."""
    docs = st.session_state.docs
    with st.expander("📂 Document manager", expanded=not docs):
        if allow_upload:
            up = st.file_uploader("Upload PDF, DOCX, PPTX, TXT or CSV", type=["pdf", "docx", "pptx", "txt", "csv"], key=f"up_{key}")
            if up is not None:
                ingest(up)
        if docs:
            names = list(docs)
            idx = names.index(st.session_state.active_doc) if st.session_state.active_doc in names else 0
            sel = st.selectbox("Use an already uploaded document", names, index=idx, key=f"sel_{key}")
            st.session_state.active_doc = sel
            d = docs[sel]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("File", sel if len(sel) < 18 else sel[:15] + "...")
            c2.metric("Type", d["type"])
            c3.metric("Size", human_size(d["size"]))
            c4.metric("Status", d["status"])
            st.text_area("Extracted text preview", d["text"][:2500] + ("..." if len(d["text"]) > 2500 else ""), height=130,
                         disabled=True, key=f"prev_{key}_{sel}")
            if len(d["text"]) > 40000:
                st.caption("ℹ️ Large document: content is processed in chunks automatically.")
    if not docs:
        st.info("Upload a document (or use `sample_input/sample_notes.txt`) to begin.")
        return None
    return st.session_state.active_doc, docs[st.session_state.active_doc]["text"]


# ---------------------------------------------------------------- pages
def go(page):
    st.session_state.page = page
    _save_state()


def page_home():
    st.markdown('<div class="hero"><h1>Campus Learning AI</h1><p>Turn lecture notes, syllabi, and past papers into '
                'structured summaries, adaptive quizzes, exam predictions, infographics, and video trailers.</p></div>',
                unsafe_allow_html=True)
    s = st.session_state.stats
    cols = st.columns(5)
    for c, (lab, key) in zip(cols, [("Documents", "documents"), ("Quizzes", "quizzes"), ("Question papers", "papers"),
                                    ("Infographics", "infographics"), ("Videos", "videos")]):
        c.markdown(f'<div class="stat"><b>{s[key]}</b><span>{lab}</span></div>', unsafe_allow_html=True)
    st.write("")
    cards = [("01", "Study Assistant", "Generate 5 summary formats and interactive scored quizzes from your notes.", PAGES[1]),
             ("02", "Exam Predictor", "Analyze past papers and syllabi for topic frequency, gaps, and practice papers.", PAGES[2]),
             ("03", "Visual Studio", "Create themed, cleanly typeset infographics from any uploaded document.", PAGES[3]),
             ("04", "Trailer Studio", "Produce scripted, multi-scene MP4 educational trailers.", PAGES[4])]
    for row in (cards[:2], cards[2:]):
        for c, (num, name, desc, page) in zip(st.columns(2), row):
            with c:
                st.markdown(f'<div class="mod-card"><div class="num">MODULE {num}</div><h4>{name}</h4><p>{desc}</p></div>',
                            unsafe_allow_html=True)
                st.button(f"Open {name}", key=f"open_{num}", on_click=go, args=(page,), use_container_width=True)
    st.write("")
    a, b = st.columns([1, 1])
    with a:
        st.subheader("⬆️ Upload a document")
        up = st.file_uploader("PDF / DOCX / PPTX / TXT / CSV", type=["pdf", "docx", "pptx", "txt", "csv"], key="up_home")
        if up is not None and ingest(up):
            st.success(f"Ready: {up.name}")
    with b:
        st.subheader("🕑 Recently generated")
        for r in st.session_state.recent or ["Nothing yet - open a module to get started."]:
            st.markdown(f"- {r}")


def page_summarizer():
    header("📚", "Smart Study Assistant", "Module 1 · AI summaries and interactive quizzes from your academic material")
    doc = document_panel("m1")
    if not doc:
        return
    name, text = doc
    secs = split_sections(text)
    scopes = ["Entire document"] + [f"{i + 1}. {t}" for i, (t, _) in enumerate(secs)]
    scope = st.selectbox("Chapter / section", scopes)
    scoped = text if scope == "Entire document" else secs[scopes.index(scope) - 1][1]
    t1, t2 = st.tabs(["📝 Summary", "❓ Quiz"])
    with t1:
        mode = st.selectbox("Summary type", list(__import__("utils.prompt_templates", fromlist=["x"]).SUMMARY_MODES))
        if st.button("Generate summary", key="gen_sum") and need_llm():
            cb, bar = progress_bar()
            try:
                out = summarizer.summarize(scoped, mode, cb)
                st.session_state.summary = dict(mode=mode, text=out, doc=name)
                (config.SUBDIRS["summaries"] / f"{safe_filename(name)}_{timestamp()}.txt").write_text(out, encoding="utf-8")
                log("Summary", f"{mode} · {name}")
            except Exception as e:
                st.error(f"❌ {e}")
            bar.empty()
        s = st.session_state.summary
        if s:
            st.markdown(f"**{s['mode']}** · _{s['doc']}_")
            st.markdown(s["text"])
            c1, c2 = st.columns(2)
            c1.download_button("⬇️ Summary (TXT)", s["text"], f"summary_{safe_filename(s['doc'])}.txt", use_container_width=True)
            c2.download_button("⬇️ Summary (PDF)", ex.summary_pdf(s["doc"], s["mode"], s["text"]),
                               f"summary_{safe_filename(s['doc'])}.pdf", "application/pdf", use_container_width=True)
    with t2:
        c1, c2, c3 = st.columns(3)
        n = c1.selectbox("Number of questions", [5, 10, 15, 20], index=1)
        diff = c2.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
        qtype = c3.selectbox("Question type", list(qg.TYPES))
        if st.button("Generate quiz", key="gen_quiz") and need_llm():
            with st.spinner("Writing questions from your document..."):
                try:
                    items = qg.generate_quiz(scoped, n, diff, qtype)
                    st.session_state.quiz = dict(items=items, idx=0, answers={}, done=False, doc=name, diff=diff)
                    st.session_state.stats["quizzes"] += 1
                    log("Quiz", f"{len(items)} {qtype} · {name}")
                except Exception as e:
                    st.error(f"❌ {e}")
        quiz_ui()


def quiz_ui():
    q = st.session_state.quiz
    if not q:
        return
    items, title = q["items"], f"Quiz - {q['doc']}"
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Quiz (PDF)", ex.quiz_pdf(items, title), "quiz.pdf", "application/pdf", use_container_width=True)
    d2.download_button("⬇️ Answer key (PDF)", ex.quiz_pdf(items, title, True), "quiz_answer_key.pdf", "application/pdf", use_container_width=True)
    if not q["done"]:
        i = q["idx"]
        item = items[i]
        st.progress((i) / len(items), text=f"Question {i + 1} of {len(items)}")
        st.markdown(f"### {item['question']}")
        if item["type"] == "short":
            ans = st.text_area("Your answer", key=f"ans_{i}")
        else:
            ans = st.radio("Choose one", item["options"], index=None, key=f"ans_{i}")
        last = i == len(items) - 1

        def nxt():
            q["answers"][i] = st.session_state.get(f"ans_{i}")
            if last:
                q["done"] = True
            else:
                q["idx"] += 1
        st.button("Finish quiz ✅" if last else "Next question ➡️", on_click=nxt, key=f"next_{i}")
        return
    g = qg.grade(items, q["answers"])
    st.subheader("📊 Performance report")
    m = st.columns(4)
    m[0].metric("Score", f"{g['correct']}/{g['total']}")
    m[1].metric("Accuracy", f"{g['pct']}%")
    m[2].metric("Correct", g["correct"])
    m[3].metric("Incorrect", g["incorrect"])
    st.markdown("**Topics requiring revision:** " + (", ".join(g["revise"]) if g["revise"] else "None - great work! 🎉"))
    for i, r in enumerate(g["results"], 1):
        with st.expander(f"{'✅' if r['ok'] else '❌'} Q{i}. {r['question']}"):
            st.write(f"**Your answer:** {r['your'] or '—'}")
            st.write(f"**Correct answer:** {r['answer']}")
            if r["explanation"]:
                st.info(r["explanation"])
    if st.button("🔁 Retake quiz"):
        q.update(idx=0, answers={}, done=False)
        for k in [k for k in st.session_state if str(k).startswith("ans_")]:
            del st.session_state[k]
        st.rerun()


def _read_many(files):
    out = []
    for f in files or []:
        try:
            out.append((f.name, dp.extract_text(f.getvalue(), f.name)))
        except dp.DocumentError as e:
            st.error(f"❌ {f.name}: {e}")
    return out


def page_predictor():
    header("📝", "AI Examination Predictor", "Module 2 · Previous-paper trend analysis → predicted practice paper")
    st.markdown('<div class="note">⚠️ Results are AI-generated <b>practice predictions</b>, not the real exam and not guaranteed to appear.</div>',
                unsafe_allow_html=True)
    st.write("")
    c = st.columns(4)
    inst = c[0].text_input("Institution", "University Name")
    subject = c[1].text_input("Subject name", "Machine Learning")
    code = c[2].text_input("Subject code", "CS501")
    n_units = c[3].number_input("Number of units", 1, 10, 5)
    c = st.columns(4)
    total = c[0].number_input("Total marks", 10, 200, 100)
    duration = c[1].text_input("Duration", "3 Hours")
    n_a = c[2].number_input("Section A: # of questions", 1, 20, 10)
    marks_a = c[3].selectbox("Section A marks each", [2, 3], 0)
    c = st.columns(3)
    n_b = c[0].number_input("Section B: # of questions", 1, 15, 6)
    marks_b = c[1].selectbox("Section B marks each", [5, 10], 0)
    dist = c[2].text_input("Marks distribution note", "Equal weight to all units")
    calc = n_a * marks_a + n_b * marks_b
    if calc != total:
        st.warning(f"Section A + B add up to {calc} marks but total marks is {total}. Adjust either so they match.")
    syl = st.file_uploader("Current syllabus (required)", type=["pdf", "docx", "txt"], key="m2_syl")
    papers = st.file_uploader("Previous year question papers (optional but recommended)", type=["pdf", "docx", "txt"],
                              accept_multiple_files=True, key="m2_papers")
    extra = st.file_uploader("Question banks / class notes (optional)", type=["pdf", "docx", "txt"], accept_multiple_files=True, key="m2_extra")
    if st.button("🔍 Analyse documents & build topic analysis") and need_llm():
        if not syl:
            st.error("Please upload the syllabus first.")
        else:
            cb, bar = progress_bar()
            try:
                cb(0.05, "Reading syllabus")
                sname, stext = _read_many([syl])[0]
                units = qp.extract_syllabus(stext, n_units)
                questions, ps = [], _read_many(list(papers) + list(extra))
                for i, (pname, ptext) in enumerate(ps, 1):
                    cb(0.15 + 0.7 * i / max(len(ps), 1), f"Extracting questions: {pname}")
                    _, qs = qp.extract_questions(ptext, pname)
                    questions += qs
                cb(0.9, "Mapping questions to syllabus")
                analysis = qp.analyse(units, questions)
                st.session_state.m2 = dict(units=units, analysis=analysis, history=bool(questions), paper=None)
                log("Analysis", f"{subject}: {len(questions)} questions mapped")
            except Exception as e:
                st.error(f"❌ {e}")
            bar.empty()
    m2 = st.session_state.m2
    if not m2.get("analysis"):
        return
    an, units = m2["analysis"], m2["units"]
    if not m2["history"]:
        st.warning("No previous papers were uploaded - output will be **syllabus-based practice**, not historical trend analysis.")
    tabs = st.tabs(["📊 Analysis dashboard", "🧾 Predicted paper", "🎯 Unit-wise questions"])
    with tabs[0]:
        df = pd.DataFrame(an["topics"])
        top = df[df["count"] > 0].sort_values("count", ascending=False).head(15)
        if m2["history"] and len(top):
            st.plotly_chart(px.bar(top, x="count", y="topic", color="unit", orientation="h", title="Most repeated topics",
                                   template="plotly_dark").update_layout(yaxis=dict(autorange="reversed")), use_container_width=True)
            st.plotly_chart(px.bar(df, x="topic", y="count", color=df["unit"].astype(str), title="Unit-wise topic frequency",
                                   template="plotly_dark"), use_container_width=True)
            if an["year_unit"]:
                yu = pd.DataFrame(an["year_unit"])
                st.plotly_chart(px.line(yu, x="year", y="count", color=yu["unit"].astype(str), markers=True,
                                        title="Previous-paper trend (questions per unit per year)", template="plotly_dark"), use_container_width=True)
        elif m2["history"]:
            st.info("Questions were extracted but none matched syllabus topics closely.")
        ud = pd.DataFrame(an["units"])
        ud["coverage_%"] = (100 * ud["covered"] / ud["total_topics"]).round(1)
        st.plotly_chart(px.bar(ud, x="title", y="coverage_%", title="Syllabus coverage by unit (% of topics seen in past papers)",
                               template="plotly_dark", range_y=[0, 100]), use_container_width=True)
        st.plotly_chart(px.pie(ud, names="title", values=ud["marks"].where(ud["marks"] > 0, ud["total_topics"]),
                               title="Unit-wise importance", template="plotly_dark"), use_container_width=True)
        st.write("**Topics not recently asked:** " + (", ".join(g["topic"] for g in an["gaps"][:20]) or "none"))
        if an["repeated"]:
            st.write("**Questions repeated across years:**")
            for r in an["repeated"][:8]:
                st.markdown(f"- {r['text']} _({', '.join(r['years'])})_")
        meta = dict(subject=subject, code=code)
        st.download_button("⬇️ Topic analysis report (PDF)", ex.analysis_pdf(an, meta, m2["history"]), "topic_analysis.pdf",
                           "application/pdf")
    meta = dict(institution=inst, subject=subject, code=code, total_marks=total, duration=duration, n_a=n_a, marks_a=marks_a,
                n_b=n_b, marks_b=marks_b, distribution=dist)
    with tabs[1]:
        if st.button("✨ Generate (new) predicted paper") and need_llm():
            with st.spinner("Composing the practice paper..."):
                try:
                    m2["paper"] = qp.generate_paper(meta, an, units, m2["history"])
                    st.session_state.stats["papers"] += 1
                    log("Paper", f"{subject} predicted paper")
                except Exception as e:
                    st.error(f"❌ {e}")
        p = m2.get("paper")
        if p:
            st.markdown(f"#### {inst}\n**{subject} ({code})** · Max marks: {total} · {duration}")
            st.caption("AI-generated practice prediction - not the actual examination paper.")
            for sec in p["sections"]:
                st.markdown(f"##### {sec['name']}  \n_{sec.get('instructions', '')}_")
                for q in sec["questions"]:
                    st.markdown(f"**Q{q['no']}.** {q['text']} — _[{q['marks']} marks · Unit {q.get('unit', '-')}]_")
            if p.get("important_questions"):
                st.markdown("##### ⭐ Suggested important questions")
                for q in p["important_questions"]:
                    st.markdown(f"- {q['text']} _(Unit {q.get('unit', '-')})_")
            c1, c2 = st.columns(2)
            c1.download_button("⬇️ Predicted paper (PDF)", ex.paper_pdf(p, meta, m2["history"]), "predicted_paper.pdf",
                               "application/pdf", use_container_width=True)
            c2.download_button("⬇️ Answer key (PDF)", ex.answer_key_pdf(p, meta), "answer_key.pdf", "application/pdf",
                               use_container_width=True)
    with tabs[2]:
        c = st.columns(3)
        u = c[0].selectbox("Unit", units, format_func=lambda x: f"Unit {x['unit']} - {x['title']}")
        mk = c[1].selectbox("Marks per question", [2, 5, 10])
        nq = c[2].number_input("How many", 1, 10, 4)
        if st.button("Generate unit-wise questions") and need_llm():
            with st.spinner("Generating..."):
                try:
                    m2["unitq"] = qp.generate_unitwise(u, mk, nq, units)
                except Exception as e:
                    st.error(f"❌ {e}")
        for q in m2.get("unitq", []):
            st.markdown(f"**Q{q.get('no', '')}.** {q['text']} _[{q.get('marks')} marks]_")
            with st.expander("Model answer"):
                st.write(q.get("answer", "-"))


def page_infographic():
    header("🎨", "Visual Learning Studio", "Module 3 · LLM content + illustration + Pillow typesetting = accurate infographics")
    doc = document_panel("m3")
    if not doc:
        return
    name, text = doc
    c = st.columns(3)
    topic = c[0].text_input("Optional custom topic")
    theme = c[1].selectbox("Theme", list(ig.THEMES), index=1)
    aspect = c[2].selectbox("Aspect ratio", list(ig.ASPECTS))

    def make(new_plan):
        cb, bar = progress_bar()
        try:
            info = st.session_state.info if (st.session_state.info and not new_plan) else {}
            if new_plan or not info:
                cb(0.1, "Understanding the document...")
                info = dict(plan=ig.build_plan(text, topic), art=None, note="", doc=name)
                st.session_state.stats["infographics"] += 1
                log("Infographic", f"{name}")
            cb(0.4, "Creating illustration...")
            art, note = ig.get_illustration(info["plan"], theme, aspect)
            info.update(art=art, note=note)
            cb(0.8, "Composing infographic...")
            info["img"] = ig.render_infographic(info["plan"], theme, aspect, art)
            info.update(theme=theme, aspect=aspect)
            (config.SUBDIRS["infographics"] / f"{safe_filename(name)}_{timestamp()}.png").write_bytes(ex.image_to_png(info["img"]))
            st.session_state.info = info
        except Exception as e:
            st.error(f"❌ {e}")
        bar.empty()
    b1, b2 = st.columns(2)
    if b1.button("🎨 Generate infographic", use_container_width=True) and need_llm():
        make(True)
    if b2.button("🔄 Re-render with current theme / ratio", use_container_width=True) and st.session_state.info:
        make(False)
    info = st.session_state.info
    if info and info.get("img"):
        st.image(info["img"], use_column_width=True)
        st.caption(f"{info['theme']} · {info['aspect']} · Illustration: {info['note']}")
        c1, c2 = st.columns(2)
        c1.download_button("⬇️ Download PNG", ex.image_to_png(info["img"]), "infographic.png", "image/png", use_container_width=True)
        c2.download_button("⬇️ Download PDF", ex.image_to_pdf(info["img"]), "infographic.pdf", "application/pdf", use_container_width=True)
        with st.expander("Infographic content plan (LLM output)"):
            st.json(info["plan"])


def page_video():
    header("🎬", "AI Learning Trailer Studio", "Module 4 · Script → scenes → a real, playable MP4 trailer")
    doc = document_panel("m4")
    if not doc:
        return
    name, text = doc
    c = st.columns(4)
    title = c[0].text_input("Video title (optional)")
    sub = c[1].text_input("Subtitle (optional)")
    dur = c[2].selectbox("Duration (seconds)", [15, 30, 45, 60], index=1)
    style = c[3].selectbox("Style", list(vg.video_service.STYLES))
    if st.button("🎬 Generate trailer (script + video)") and need_llm():
        cb, bar = progress_bar()
        try:
            cb(0.02, "Writing script and scenes...")
            plan = vg.build_trailer_plan(text, title, sub, dur, style)
            out = config.SUBDIRS["videos"] / f"trailer_{safe_filename(name)}_{timestamp()}.mp4"
            _, notes = vg.render(plan, style, out, cb)
            st.session_state.video = dict(plan=plan, bytes=out.read_bytes(), notes=notes, style=style)
            st.session_state.stats["videos"] += 1
            log("Video", f"{plan['title']} ({plan['duration']}s)")
        except Exception as e:
            st.error(f"❌ Video generation failed: {e}")
        bar.empty()
    v = st.session_state.video
    if v:
        st.video(v["bytes"])
        st.caption(f"Duration: {v['plan']['duration']}s · Style: {v['style']} · " + " ".join(v["notes"]))
        c1, c2 = st.columns(2)
        c1.download_button("⬇️ Download MP4", v["bytes"], "trailer.mp4", "video/mp4", use_container_width=True)
        c2.download_button("⬇️ Trailer script (TXT)", vg.script_text(v["plan"]), "trailer_script.txt", use_container_width=True)
        st.subheader("Scene breakdown")
        st.dataframe(pd.DataFrame([{"Scene": s["number"], "Duration (s)": s["duration"], "Text": s["text"], "Caption": s.get("caption", ""),
                                    "Visual": s.get("visual_description", ""), "Background": s.get("background_style", ""),
                                    "Transition": s["transition"]} for s in v["plan"]["scenes"]]), use_container_width=True, hide_index=True)
        with st.expander("Script"):
            st.text(vg.script_text(v["plan"]))


def page_about():
    header("ℹ️", "About Project", "Campus Learning AI - B.Tech CSE Generative AI CIA-3")
    st.markdown("""
**Campus Learning AI** is a single Streamlit application containing four independent Generative-AI modules that share one document manager.

| Module | Purpose | Key technology |
|---|---|---|
| 1 Smart Study Assistant | Summaries (5 modes) + scored quiz | Groq LLM, map-reduce chunking |
| 2 AI Examination Predictor | Paper trend analysis + practice paper | LLM extraction, Plotly, ReportLab |
| 3 Visual Learning Studio | Themed infographics | LLM plan, image API/local art, Pillow |
| 4 AI Learning Trailer Studio | Educational MP4 trailer | LLM script, Pillow frames, MoviePy |

**Honesty by design:** failed image/LLM calls are reported, never faked; predictions are labelled as practice, not the real exam.
""")
    ok, msg = llm_service.validate_connection() if llm_service.is_configured() else (False, "GROQ_API_KEY not set")
    st.write(f"**Groq status:** {'🟢' if ok else '🔴'} {msg}")
    st.write(f"**Image API:** {'🟢 ' + config.IMAGE_MODEL if image_service.ai_available() else '🟡 not configured - local artwork fallback'}")


# ---------------------------------------------------------------- sidebar + router
with st.sidebar:
    st.markdown("## 🎓 Campus Learning AI")
    st.caption("Generative AI study suite")
    st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    st.write(("🟢" if llm_service.is_configured() else "🔴") + " Groq API key " + ("set" if llm_service.is_configured() else "missing"))
    st.write(("🟢" if image_service.ai_available() else "🟡") + " Image API " + ("set" if image_service.ai_available() else "(local fallback)"))
    st.caption(f"📄 {len(st.session_state.docs)} document(s) loaded")

{PAGES[0]: page_home, PAGES[1]: page_summarizer, PAGES[2]: page_predictor, PAGES[3]: page_infographic,
 PAGES[4]: page_video, PAGES[5]: page_about}[st.session_state.page]()
