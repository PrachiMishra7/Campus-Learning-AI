import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  BookOpen, FileText, Film, Image as ImageIcon, LayoutDashboard,
  Sparkles, Upload, CheckCircle2, AlertCircle, Loader2, Download,
  Check, X, ArrowRight, ArrowLeft, Layers, Target, Palette, Clapperboard,
  RotateCcw, Trash2, Copy, Clock
} from "lucide-react";

const API = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? "" : "http://localhost:8000");

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, color: "#6366f1" },
  { id: "study", label: "Study Assistant", icon: BookOpen, color: "#10b981" },
  { id: "predictor", label: "Exam Predictor", icon: FileText, color: "#f59e0b" },
  { id: "visual", label: "Visual Studio", icon: ImageIcon, color: "#ec4899" },
  { id: "trailer", label: "Trailer Studio", icon: Film, color: "#06b6d4" },
];

const INFO_THEMES = [
  { name: "Minimal Academic", grad: "linear-gradient(90deg, #f8fafc, #3450c8)" },
  { name: "Modern Gradient", grad: "linear-gradient(90deg, #141046, #78beff)" },
  { name: "Scientific Illustration", grad: "linear-gradient(90deg, #08283c, #50e6c8)" },
  { name: "Corporate Professional", grad: "linear-gradient(90deg, #dce1ea, #0f50a0)" },
  { name: "Colorful Educational", grad: "linear-gradient(90deg, #ff6b6b, #5078ff)" },
];

const VIDEO_STYLES = [
  { name: "Cinematic Academic", grad: "linear-gradient(90deg, #0a0e28, #f0be5a)" },
  { name: "Futuristic Technology", grad: "linear-gradient(90deg, #04081c, #00e6ff)" },
  { name: "Minimal Educational", grad: "linear-gradient(90deg, #e2e8f0, #5a46dc)" },
  { name: "Documentary Style", grad: "linear-gradient(90deg, #28282c, #e8c896)" },
];

function usePersisted(key, initial) {
  const [val, setVal] = useState(() => {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : initial;
    } catch {
      return initial;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch { /* ignore quota */ }
  }, [key, val]);
  return [val, setVal];
}

export default function App() {
  const [page, setPage] = usePersisted("cl_page", "overview");
  const [booting, setBooting] = useState(true);
  const [state, setState] = useState({ docs: [], active_doc: "", stats: {}, recent: [] });
  const [health, setHealth] = useState({ ok: false, message: "Connecting..." });
  const [selectedDoc, setSelectedDoc] = usePersisted("cl_doc", "");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState({ active: false, pct: 0, msg: "" });
  const [error, setError] = useState("");
  const [gallery, setGallery] = useState({ infographics: [], videos: [], summaries: [] });
  const [copied, setCopied] = useState(false);

  // Module 1: Study Assistant
  const [studyTab, setStudyTab] = useState("summary");
  const [sectionIdx, setSectionIdx] = useState(0);
  const [summaryType, setSummaryType] = useState("Exam-Oriented Notes");
  const [summaryOut, setSummaryOut] = usePersisted("cl_summary", "");
  const [quizCfg, setQuizCfg] = useState({ num: 5, difficulty: "Medium", qType: "Multiple-choice questions" });
  const [quiz, setQuiz] = usePersisted("cl_quiz", null);
  const [quizStep, setQuizStep] = useState(0);
  const [quizMode, setQuizMode] = useState("quiz");
  const [flipped, setFlipped] = useState(false);
  const [timedMode, setTimedMode] = useState(false);
  const [timeLeft, setTimeLeft] = useState(0);
  const [answers, setAnswers] = usePersisted("cl_answers", {});
  const [gradeRes, setGradeRes] = usePersisted("cl_grade", null);

  // Module 2: Exam Predictor
  const [predTab, setPredTab] = useState("paper");
  const [syllabusDoc, setSyllabusDoc] = useState("");
  const [paperDocs, setPaperDocs] = useState([]);
  const [predMeta, setPredMeta] = useState({ subject: "Machine Learning", code: "CS301", total_marks: 100, duration: "3 Hours" });
  const [predOut, setPredOut] = usePersisted("cl_pred", null);
  const [showAnswers, setShowAnswers] = useState(false);
  const [unitCfg, setUnitCfg] = useState({ unitIdx: 0, marks: 5, n: 3 });
  const [unitQs, setUnitQs] = useState([]);

  // Module 3: Visual Studio
  const [infoCfg, setInfoCfg] = useState({ theme: "Minimal Academic", aspect: "Portrait 9:16", topic: "", title: "", subtitle: "" });
  const [infoOut, setInfoOut] = useState(null);

  // Module 4: Trailer Studio
  const [vidCfg, setVidCfg] = useState({ style: "Cinematic Academic", duration: 15, title: "", subtitle: "" });
  const [vidOut, setVidOut] = usePersisted("cl_video", null);

  const refreshState = async () => {
    try {
      const [sRes, hRes, gRes] = await Promise.all([
        fetch(`${API}/api/state`).then((r) => r.json()),
        fetch(`${API}/api/health`).then((r) => r.json()),
        fetch(`${API}/api/gallery`).then((r) => r.json()),
      ]);
      setState(sRes);
      setHealth(hRes);
      setGallery(gRes);
      if (!selectedDoc && sRes.active_doc) setSelectedDoc(sRes.active_doc);
      if (!syllabusDoc && sRes.docs.length) {
        const syl = sRes.docs.find((d) => d.name.toLowerCase().includes("syllabus"));
        setSyllabusDoc(syl ? syl.name : sRes.docs[0].name);
      }
      if (!paperDocs.length && sRes.docs.length) {
        setPaperDocs(sRes.docs.filter((d) => d.name.toLowerCase().includes("paper")).map((d) => d.name));
      }
    } catch {
      setHealth({ ok: false, message: "Backend offline (start uvicorn)" });
    }
  };

  useEffect(() => {
    refreshState();
    const timer = setTimeout(() => setBooting(false), 1100);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!timedMode || !quiz || gradeRes || quizMode !== "quiz" || timeLeft <= 0) return;
    const t = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          runPost("/api/quiz/grade", { questions: quiz, answers }, setGradeRes);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [timedMode, quiz, gradeRes, quizMode, timeLeft]);

  useEffect(() => {
    if (!busy) {
      setProgress({ active: false, pct: 0, msg: "" });
      return;
    }
    const id = setInterval(async () => {
      try {
        const p = await fetch(`${API}/api/progress`).then((r) => r.json());
        if (p.active) setProgress(p);
      } catch { /* ignore */ }
    }, 700);
    return () => clearInterval(id);
  }, [busy]);

  const deleteDoc = async (name) => {
    await fetch(`${API}/api/docs/${encodeURIComponent(name)}`, { method: "DELETE" });
    if (selectedDoc === name) setSelectedDoc("");
    refreshState();
  };

  const resetWorkspace = async () => {
    await fetch(`${API}/api/reset`, { method: "POST" });
    localStorage.clear();
    setSummaryOut("");
    setQuiz(null);
    setPredOut(null);
    setVidOut(null);
    setInfoOut(null);
    setAnswers({});
    setGradeRes(null);
    refreshState();
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API}/api/upload`, { method: "POST", body: fd });
    if (!res.ok) {
      const err = await res.json();
      setError(err.detail || "Upload failed");
      return;
    }
    setSelectedDoc(file.name);
    refreshState();
  };

  const runPost = async (path, body, onSuccess) => {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(`${API}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Request failed");
      onSuccess(data);
      refreshState();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const downloadBlob = async (path, body, filename) => {
    const res = await fetch(`${API}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadText = (text, filename) => {
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const currentDocObj = state.docs.find((d) => d.name === selectedDoc);
  const docSections = currentDocObj?.sections || [];
  const maxTopicCount = Math.max(1, ...(predOut?.analysis?.topics?.map((t) => t.count) || [1]));
  const currentQ = quiz?.[quizStep];

  return (
    <div className="app-shell">
      <div className="ambient-orb one" />
      <div className="ambient-orb two" />

      <AnimatePresence>
        {booting && (
          <motion.div
            className="splash"
            initial={{ opacity: 1 }}
            exit={{ opacity: 0, scale: 1.03 }}
            transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
          >
            <div className="splash-logo-wrap">
              <div className="splash-ring" />
              <motion.img
                src="/logo.svg"
                alt="Campus Learning AI"
                style={{ width: 68, height: 68, borderRadius: 16 }}
                initial={{ scale: 0.8, rotate: -6 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              />
            </div>
            <div style={{ fontWeight: 700, fontSize: "1.2rem", letterSpacing: "-0.02em" }}>Campus Learning AI</div>
            <div className="splash-bar"><div className="splash-bar-fill" /></div>
          </motion.div>
        )}
      </AnimatePresence>

      <aside className="sidebar">
        <div className="brand">
          <img src="/logo.svg" alt="Campus Learning AI" style={{ width: 28, height: 28, borderRadius: 8 }} />
          <span>Campus Learning</span>
        </div>

        <div className="nav-section">Workspace</div>
        <div style={{ flex: 1 }}>
          {NAV.map((n) => {
            const Icon = n.icon;
            const active = page === n.id;
            return (
              <button
                key={n.id}
                className={`nav-item ${active ? "active" : ""}`}
                onClick={() => { setPage(n.id); setError(""); }}
              >
                <Icon size={17} color={active ? n.color : "#64748b"} />
                <span style={{ flex: 1 }}>{n.label}</span>
                {active && <span style={{ width: 6, height: 6, borderRadius: "50%", background: n.color }} />}
              </button>
            );
          })}
        </div>

        <div className="card" style={{ padding: 13, fontSize: "0.78rem", borderRadius: 11 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 5 }}>
            {health.ok ? <CheckCircle2 size={14} color="#10b981" /> : <AlertCircle size={14} color="#f59e0b" />}
            <span style={{ color: health.ok ? "#6ee7b7" : "#fde68a", fontWeight: 600 }}>
              {health.ok ? "Groq Connected" : "API Status"}
            </span>
          </div>
          <div style={{ color: "var(--muted)", wordBreak: "break-word", fontSize: "0.75rem" }}>{health.message}</div>
        </div>
      </aside>

      <main className="main">
        <div className="container">
          {error && (
            <div className="card" style={{ borderColor: "rgba(239,68,68,0.5)", background: "rgba(239,68,68,0.08)", marginBottom: 16, color: "#fca5a5" }}>
              {error}
            </div>
          )}

          {busy && (
            <div className="card" style={{ marginBottom: 16, borderColor: "rgba(99,102,241,0.35)", padding: "12px 16px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.83rem", marginBottom: 6 }}>
                <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <Loader2 size={14} className="spin" /> {progress.msg || "Processing request..."}
                </span>
                <span>{progress.active ? `${progress.pct}%` : ""}</span>
              </div>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${progress.active ? progress.pct : 35}%`, background: "#6366f1", transition: "width 0.3s ease" }} />
              </div>
            </div>
          )}

          <AnimatePresence mode="wait">
            <motion.div
              key={page}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            >
              {page === "overview" && (
                <div>
                  <div className="hero-banner">
                    <span className="pill" style={{ background: "rgba(99,102,241,0.18)", color: "#a5b4fc", marginBottom: 10 }}>
                      AI STUDY WORKSPACE
                    </span>
                    <h1 style={{ margin: "4px 0 6px", fontSize: "1.75rem", letterSpacing: "-0.025em" }}>Campus Learning AI</h1>
                    <p style={{ margin: 0, color: "#cbd5e1", fontSize: "0.94rem", maxWidth: 680 }}>
                      Turn lecture notes, syllabi, and past papers into structured summaries, adaptive quizzes, exam predictions, infographics, and video trailers.
                    </p>
                  </div>

                  <div className="grid-5">
                    {[
                      ["Documents", state.stats.documents ?? 0, "#6366f1"],
                      ["Quizzes", state.stats.quizzes ?? 0, "#10b981"],
                      ["Predictions", state.stats.papers ?? 0, "#f59e0b"],
                      ["Infographics", state.stats.infographics ?? 0, "#ec4899"],
                      ["Videos", state.stats.videos ?? 0, "#06b6d4"],
                    ].map(([lbl, val, col]) => (
                      <div key={lbl} className="card" style={{ padding: 16, borderTop: `2px solid ${col}` }}>
                        <div className="stat-val">{val}</div>
                        <div className="stat-lbl">{lbl}</div>
                      </div>
                    ))}
                  </div>

                  <div className="grid-2" style={{ marginBottom: 18 }}>
                    {[
                      ["01", "Study Assistant", "Generate 5 summary formats and interactive scored quizzes.", "study", "#10b981", Layers],
                      ["02", "Exam Predictor", "Analyze past papers and syllabi for topic frequency and gaps.", "predictor", "#f59e0b", Target],
                      ["03", "Visual Studio", "Create themed, cleanly typeset infographics from any document.", "visual", "#ec4899", Palette],
                      ["04", "Trailer Studio", "Produce scripted, multi-scene MP4 educational trailers.", "trailer", "#06b6d4", Clapperboard],
                    ].map(([num, title, desc, target, col, Icon]) => (
                      <motion.div
                        key={num}
                        whileHover={{ y: -3, borderColor: col }}
                        className="card"
                        style={{ cursor: "pointer", display: "flex", flexDirection: "column", justifyContent: "space-between", minHeight: 158 }}
                        onClick={() => setPage(target)}
                      >
                        <div>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <span className="pill" style={{ background: `${col}22`, color: col }}>MODULE {num}</span>
                            <Icon size={18} color={col} />
                          </div>
                          <h3 style={{ margin: "12px 0 6px", fontSize: "1.08rem" }}>{title}</h3>
                          <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.87rem", lineHeight: 1.5 }}>{desc}</p>
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 14, fontSize: "0.82rem", fontWeight: 500, color: col }}>
                          Open module <ArrowRight size={14} />
                        </div>
                      </motion.div>
                    ))}
                  </div>

                  <div className="grid-2">
                    <div className="card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                        <h3 style={{ margin: 0, fontSize: "1rem" }}>Workspace Documents</h3>
                        <button className="btn btn-ghost" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={resetWorkspace}>
                          <RotateCcw size={13} /> Reset
                        </button>
                      </div>
                      <label className="btn btn-ghost" style={{ cursor: "pointer" }}>
                        <Upload size={15} /> Choose PDF, DOCX, PPTX, TXT, CSV
                        <input type="file" hidden onChange={handleUpload} />
                      </label>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 14 }}>
                        {state.docs.map((d) => (
                          <span key={d.name} className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>
                            {d.name}
                            <button
                              onClick={() => deleteDoc(d.name)}
                              title="Remove document"
                              style={{ background: "none", border: "none", color: "#94a3b8", cursor: "pointer", padding: 0, display: "inline-flex" }}
                            >
                              <Trash2 size={12} />
                            </button>
                          </span>
                        ))}
                      </div>
                    </div>
                    <div className="card">
                      <h3 style={{ marginTop: 0, fontSize: "1rem" }}>Recent Activity</h3>
                      {(state.recent.length ? state.recent : ["No activity yet."]).map((r, i) => (
                        <div key={i} style={{ fontSize: "0.84rem", color: "var(--muted)", padding: "5px 0", borderBottom: "1px solid var(--border)" }}>
                          {r}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {page !== "overview" && page !== "predictor" && (
                <div className="card" style={{ marginBottom: 18, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
                    <div>
                      <div style={{ fontSize: "0.72rem", color: "var(--muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>Active Document</div>
                      <select value={selectedDoc} onChange={(e) => { setSelectedDoc(e.target.value); setSectionIdx(0); }} style={{ marginTop: 4, minWidth: 260 }}>
                        {state.docs.map((d) => <option key={d.name} value={d.name}>{d.name} ({d.size})</option>)}
                      </select>
                    </div>
                    {currentDocObj && (
                      <div style={{ display: "flex", gap: 8 }}>
                        <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>{currentDocObj.type}</span>
                        <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>{currentDocObj.chars.toLocaleString()} chars</span>
                        <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>{docSections.length} sections</span>
                      </div>
                    )}
                  </div>
                  <label className="btn btn-ghost">
                    <Upload size={15} /> Upload New
                    <input type="file" hidden onChange={handleUpload} />
                  </label>
                </div>
              )}

              {page === "study" && (
                <div className="card" style={{ borderTop: "2px solid #10b981" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                    <div>
                      <span className="pill" style={{ background: "rgba(16,185,129,0.14)", color: "#6ee7b7" }}>MODULE 01</span>
                      <h2 style={{ margin: "6px 0 0", fontSize: "1.3rem" }}>Smart Study Assistant</h2>
                    </div>
                    <select value={sectionIdx} onChange={(e) => setSectionIdx(Number(e.target.value))} style={{ minWidth: 230 }}>
                      <option value={0}>Entire document</option>
                      {docSections.map((s, i) => <option key={i} value={i + 1}>{i + 1}. {s}</option>)}
                    </select>
                  </div>

                  <div className="tabs">
                    <button className={`tab-btn ${studyTab === "summary" ? "active" : ""}`} onClick={() => setStudyTab("summary")}>Summary</button>
                    <button className={`tab-btn ${studyTab === "quiz" ? "active" : ""}`} onClick={() => setStudyTab("quiz")}>Interactive Quiz</button>
                  </div>

                  {studyTab === "summary" && (
                    <div>
                      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 18 }}>
                        <select value={summaryType} onChange={(e) => setSummaryType(e.target.value)}>
                          {["Quick Summary", "Detailed Summary", "Exam-Oriented Notes", "Bullet-Point Revision Notes", "Unit-Wise Summary"].map((t) => (
                            <option key={t}>{t}</option>
                          ))}
                        </select>
                        <button
                          className="btn"
                          style={{ "--btn-bg": "#10b981" }}
                          disabled={busy || !selectedDoc}
                          onClick={() => runPost("/api/summarize", { doc_name: selectedDoc, summary_type: summaryType, section_index: sectionIdx || null }, (d) => setSummaryOut(d.summary))}
                        >
                          {busy ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />} Generate Summary
                        </button>
                        {summaryOut && (
                          <>
                            <button
                              className="btn btn-ghost"
                              onClick={() => { navigator.clipboard.writeText(summaryOut); setCopied(true); setTimeout(() => setCopied(false), 1800); }}
                            >
                              {copied ? <Check size={15} /> : <Copy size={15} />} {copied ? "Copied" : "Copy"}
                            </button>
                            <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/summary-pdf", { title: selectedDoc, mode: summaryType, text: summaryOut }, "summary.pdf")}>
                              <Download size={15} /> PDF
                            </button>
                            <button className="btn btn-ghost" onClick={() => downloadText(summaryOut, "summary.txt")}>
                              <Download size={15} /> TXT
                            </button>
                          </>
                        )}
                      </div>
                      {summaryOut ? (
                        <div className="md" style={{ background: "#0d1018", padding: 22, borderRadius: 12, border: "1px solid var(--border)" }}>
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>{summaryOut}</ReactMarkdown>
                        </div>
                      ) : (
                        <div className="stage-box" style={{ minHeight: 220 }}>
                          <BookOpen size={28} color="#10b981" style={{ marginBottom: 10 }} />
                          <div>Choose a summary format above and click <b>Generate Summary</b>.</div>
                        </div>
                      )}
                    </div>
                  )}

                  {studyTab === "quiz" && (
                    <div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 18 }}>
                        <select value={quizCfg.num} onChange={(e) => setQuizCfg({ ...quizCfg, num: Number(e.target.value) })}>
                          {[5, 10, 15, 20].map((n) => <option key={n} value={n}>{n} Questions</option>)}
                        </select>
                        <select value={quizCfg.difficulty} onChange={(e) => setQuizCfg({ ...quizCfg, difficulty: e.target.value })}>
                          {["Easy", "Medium", "Hard"].map((d) => <option key={d}>{d}</option>)}
                        </select>
                        <select value={quizCfg.qType} onChange={(e) => setQuizCfg({ ...quizCfg, qType: e.target.value })}>
                          {["Multiple-choice questions", "True or False", "Short-answer questions"].map((t) => <option key={t}>{t}</option>)}
                        </select>
                        <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.84rem", color: "var(--muted)", cursor: "pointer", padding: "0 6px" }}>
                          <input type="checkbox" checked={timedMode} onChange={(e) => setTimedMode(e.target.checked)} />
                          <Clock size={14} /> Timed
                        </label>
                        <button
                          className="btn"
                          style={{ "--btn-bg": "#10b981" }}
                          disabled={busy || !selectedDoc}
                          onClick={() => runPost("/api/quiz", { doc_name: selectedDoc, num_questions: quizCfg.num, difficulty: quizCfg.difficulty, q_type: quizCfg.qType, section_index: sectionIdx || null }, (d) => { setQuiz(d.questions); setAnswers({}); setGradeRes(null); setQuizStep(0); setTimeLeft(d.questions.length * 45); })}
                        >
                          {busy ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />} Create Quiz
                        </button>
                        {quiz && (
                          <>
                            <div className="seg-group">
                              <button className={`seg-btn ${quizMode === "quiz" ? "active" : ""}`} onClick={() => setQuizMode("quiz")}>Quiz</button>
                              <button className={`seg-btn ${quizMode === "flashcards" ? "active" : ""}`} onClick={() => { setQuizMode("flashcards"); setFlipped(false); }}>Flashcards</button>
                            </div>
                            <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/quiz-pdf", { questions: quiz, title: selectedDoc, with_answers: false }, "quiz.pdf")}>
                              <Download size={15} /> Quiz PDF
                            </button>
                            <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/quiz-pdf", { questions: quiz, title: selectedDoc, with_answers: true }, "answer_key.pdf")}>
                              <Download size={15} /> Answer Key PDF
                            </button>
                          </>
                        )}
                      </div>

                      {quizMode === "flashcards" && currentQ && (
                        <div style={{ background: "#0d1018", padding: 24, borderRadius: 12, border: "1px solid var(--border)", textAlign: "center" }}>
                          <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginBottom: 12 }}>
                            Flashcard {quizStep + 1} of {quiz.length} · Click card to flip
                          </div>
                          <div
                            onClick={() => setFlipped(!flipped)}
                            style={{
                              minHeight: 170, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center",
                              padding: 24, borderRadius: 12, cursor: "pointer",
                              background: flipped ? "rgba(16,185,129,0.1)" : "#131722",
                              border: `1px solid ${flipped ? "#10b981" : "var(--border-strong)"}`,
                            }}
                          >
                            <span className="pill" style={{ marginBottom: 10, background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>
                              {flipped ? "ANSWER" : "QUESTION"}
                            </span>
                            <div style={{ fontSize: "1.05rem", fontWeight: 500, maxWidth: 640 }}>
                              {flipped ? currentQ.answer : currentQ.question}
                            </div>
                            {flipped && currentQ.explanation && (
                              <div style={{ marginTop: 10, fontSize: "0.84rem", color: "var(--muted)", maxWidth: 620 }}>{currentQ.explanation}</div>
                            )}
                          </div>
                          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 16 }}>
                            <button className="btn btn-ghost" disabled={quizStep === 0} onClick={() => { setQuizStep((s) => s - 1); setFlipped(false); }}>
                              <ArrowLeft size={15} /> Previous
                            </button>
                            <button className="btn btn-ghost" disabled={quizStep >= quiz.length - 1} onClick={() => { setQuizStep((s) => s + 1); setFlipped(false); }}>
                              Next <ArrowRight size={15} />
                            </button>
                          </div>
                        </div>
                      )}

                      {quizMode === "quiz" && gradeRes && (
                        <div className="card" style={{ marginBottom: 18, background: "rgba(16,185,129,0.1)", borderColor: "rgba(16,185,129,0.35)" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 10 }}>
                            <div style={{ display: "flex", gap: 24, alignItems: "center", flexWrap: "wrap" }}>
                              <div><b style={{ fontSize: "1.6rem", color: "#6ee7b7" }}>{gradeRes.correct}/{gradeRes.total}</b> <span style={{ color: "var(--muted)" }}>Score ({gradeRes.pct}%)</span></div>
                              {gradeRes.revise?.length > 0 && (
                                <div style={{ fontSize: "0.86rem", color: "#fde68a" }}>Topics to revise: {gradeRes.revise.join(", ")}</div>
                              )}
                            </div>
                            <button className="btn btn-ghost" onClick={() => { setGradeRes(null); setAnswers({}); setQuizStep(0); }}>
                              <RotateCcw size={14} /> Retake Quiz
                            </button>
                          </div>
                          {gradeRes.results?.map((r, i) => (
                            <div key={i} style={{ fontSize: "0.84rem", padding: "6px 0", borderTop: "1px solid var(--border)", color: r.ok ? "#86efac" : "#fca5a5" }}>
                              <b>Q{i + 1}:</b> {r.ok ? "Correct" : `Expected "${r.answer}"`} {r.explanation ? `— ${r.explanation}` : ""}
                            </div>
                          ))}
                        </div>
                      )}

                      {quizMode === "quiz" && currentQ && !gradeRes && (
                        <div style={{ background: "#0d1018", padding: 20, borderRadius: 12, border: "1px solid var(--border)" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", color: "var(--muted)", marginBottom: 8 }}>
                            <span>Question {quizStep + 1} of {quiz.length}</span>
                            <span style={{ display: "flex", gap: 12 }}>
                              {timedMode && timeLeft > 0 && <span style={{ color: timeLeft < 30 ? "#f87171" : "#6ee7b7" }}><Clock size={12} /> {Math.floor(timeLeft / 60)}:{String(timeLeft % 60).padStart(2, "0")}</span>}
                              <span>{Object.keys(answers).length} answered</span>
                            </span>
                          </div>
                          <div className="bar-track" style={{ marginBottom: 16 }}>
                            <div className="bar-fill" style={{ width: `${((quizStep + 1) / quiz.length) * 100}%`, background: "#10b981" }} />
                          </div>
                          <div style={{ fontWeight: 600, fontSize: "1.02rem", marginBottom: 14 }}>{quizStep + 1}. {currentQ.question}</div>
                          {currentQ.options ? currentQ.options.map((opt) => (
                            <label key={opt} className={`choice-card ${answers[quizStep] === opt ? "selected" : ""}`}>
                              <input
                                type="radio"
                                name={`q_${quizStep}`}
                                checked={answers[quizStep] === opt}
                                onChange={() => setAnswers({ ...answers, [quizStep]: opt })}
                              />
                              <span>{opt}</span>
                            </label>
                          )) : (
                            <input
                              type="text"
                              placeholder="Type your short answer..."
                              value={answers[quizStep] || ""}
                              onChange={(e) => setAnswers({ ...answers, [quizStep]: e.target.value })}
                              style={{ width: "100%", maxWidth: 540 }}
                            />
                          )}
                          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 18 }}>
                            <button className="btn btn-ghost" disabled={quizStep === 0} onClick={() => setQuizStep((s) => s - 1)}>
                              <ArrowLeft size={15} /> Previous
                            </button>
                            {quizStep < quiz.length - 1 ? (
                              <button className="btn" style={{ "--btn-bg": "#10b981" }} onClick={() => setQuizStep((s) => s + 1)}>
                                Next <ArrowRight size={15} />
                              </button>
                            ) : (
                              <button className="btn" style={{ "--btn-bg": "#10b981" }} onClick={() => runPost("/api/quiz/grade", { questions: quiz, answers }, setGradeRes)}>
                                <Check size={15} /> Submit & Grade Quiz
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {page === "predictor" && (
                <div>
                  <div className="card" style={{ marginBottom: 18, borderTop: "2px solid #f59e0b" }}>
                    <span className="pill" style={{ background: "rgba(245,158,11,0.14)", color: "#fcd34d" }}>MODULE 02</span>
                    <h2 style={{ margin: "6px 0 14px", fontSize: "1.3rem" }}>AI Examination Predictor</h2>
                    <div className="grid-2" style={{ marginBottom: 14 }}>
                      <div>
                        <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 6 }}>Syllabus Document</div>
                        <select value={syllabusDoc} onChange={(e) => setSyllabusDoc(e.target.value)} style={{ width: "100%" }}>
                          {state.docs.map((d) => <option key={d.name} value={d.name}>{d.name}</option>)}
                        </select>
                      </div>
                      <div>
                        <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 6 }}>Past Question Papers (optional)</div>
                        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", paddingTop: 7 }}>
                          {state.docs.filter((d) => d.name !== syllabusDoc).map((d) => (
                            <label key={d.name} style={{ fontSize: "0.86rem", cursor: "pointer", display: "flex", alignItems: "center", gap: 6 }}>
                              <input
                                type="checkbox"
                                checked={paperDocs.includes(d.name)}
                                onChange={(e) => setPaperDocs(e.target.checked ? [...paperDocs, d.name] : paperDocs.filter((x) => x !== d.name))}
                              />
                              {d.name}
                            </label>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 16 }}>
                      <input type="text" placeholder="Subject" value={predMeta.subject} onChange={(e) => setPredMeta({ ...predMeta, subject: e.target.value })} />
                      <input type="text" placeholder="Code" value={predMeta.code} onChange={(e) => setPredMeta({ ...predMeta, code: e.target.value })} style={{ width: 120 }} />
                      <input type="number" placeholder="Marks" value={predMeta.total_marks} onChange={(e) => setPredMeta({ ...predMeta, total_marks: Number(e.target.value) })} style={{ width: 110 }} />
                      <input type="text" placeholder="Duration" value={predMeta.duration} onChange={(e) => setPredMeta({ ...predMeta, duration: e.target.value })} style={{ width: 120 }} />
                    </div>
                    <button
                      className="btn"
                      style={{ "--btn-bg": "#d97706" }}
                      disabled={busy || !syllabusDoc}
                      onClick={() => runPost("/api/predict", { syllabus_doc: syllabusDoc, paper_docs: paperDocs, ...predMeta }, setPredOut)}
                    >
                      {busy ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />} Analyze & Predict Paper
                    </button>
                  </div>

                  {predOut && (
                    <div className="card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                        <div className="seg-group">
                          {[["paper", "Predicted Paper"], ["trends", "Topic Trends"], ["gaps", "Gaps & Repeats"]].map(([k, lbl]) => (
                            <button key={k} className={`seg-btn ${predTab === k ? "active" : ""}`} onClick={() => setPredTab(k)}>{lbl}</button>
                          ))}
                        </div>
                        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                          <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/paper-pdf", { paper: predOut.paper, meta: predOut.meta, has_history: predOut.has_history }, "predicted_paper.pdf")}>
                            <Download size={14} /> Paper PDF
                          </button>
                          <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/paper-key-pdf", { paper: predOut.paper, meta: predOut.meta }, "answer_key.pdf")}>
                            <Download size={14} /> Key PDF
                          </button>
                          <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/analysis-pdf", { analysis: predOut.analysis, meta: predOut.meta, has_history: predOut.has_history }, "topic_analysis.pdf")}>
                            <Download size={14} /> Analysis PDF
                          </button>
                        </div>
                      </div>

                      {predTab === "paper" && (
                        <div>
                          {predOut.paper.important_questions?.length > 0 && (
                            <div className="card" style={{ marginBottom: 16, background: "rgba(245,158,11,0.08)", borderColor: "rgba(245,158,11,0.3)" }}>
                              <h4 style={{ margin: "0 0 8px", color: "#fcd34d" }}>High-Priority Questions</h4>
                              {predOut.paper.important_questions.map((q, i) => (
                                <div key={i} style={{ fontSize: "0.88rem", padding: "4px 0" }}>
                                  • {q.text} <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>U{q.unit}</span>
                                </div>
                              ))}
                            </div>
                          )}
                          <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 10 }}>
                            <button className="btn btn-ghost" onClick={() => setShowAnswers(!showAnswers)}>
                              {showAnswers ? "Hide Model Answers" : "Show Model Answers"}
                            </button>
                          </div>
                          {predOut.paper.sections.map((sec, si) => (
                            <div key={si} style={{ marginBottom: 18 }}>
                              <h4 style={{ color: "#fcd34d", marginBottom: 4 }}>{sec.name}</h4>
                              {sec.instructions && <p style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: 0 }}>{sec.instructions}</p>}
                              {sec.questions.map((q, qi) => (
                                <div key={qi} style={{ padding: "10px 0", borderBottom: "1px solid var(--border)", fontSize: "0.9rem" }}>
                                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                                    <span><b>Q{q.no}.</b> {q.text}</span>
                                    <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1", flexShrink: 0 }}>
                                      {q.marks}m · U{q.unit}
                                    </span>
                                  </div>
                                  {showAnswers && q.answer && (
                                    <div style={{ marginTop: 6, color: "#6ee7b7", fontSize: "0.84rem" }}>Answer: {q.answer}</div>
                                  )}
                                </div>
                              ))}
                            </div>
                          ))}
                        </div>
                      )}

                      {predTab === "trends" && (
                        <div className="grid-2">
                          <div>
                            <h4 style={{ marginTop: 0 }}>Topic Frequency</h4>
                            {predOut.analysis.topics.filter((t) => t.count > 0).slice(0, 12).map((t, i) => (
                              <div key={i} style={{ marginBottom: 11 }}>
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem" }}>
                                  <span>{t.topic} <span style={{ color: "var(--muted)" }}>(U{t.unit})</span></span>
                                  <b>{t.count}x · {t.marks}m</b>
                                </div>
                                <div className="bar-track"><div className="bar-fill" style={{ width: `${(t.count / maxTopicCount) * 100}%` }} /></div>
                              </div>
                            ))}
                          </div>
                          <div>
                            <h4 style={{ marginTop: 0 }}>Unit Breakdown</h4>
                            {predOut.analysis.units.map((u, i) => (
                              <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", padding: "7px 0", borderBottom: "1px solid var(--border)" }}>
                                <span>Unit {u.unit} — {u.title}</span>
                                <span style={{ color: "var(--muted)" }}>{u.questions} Qs · {u.marks}m · {u.covered}/{u.total_topics}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {predTab === "gaps" && (
                        <div>
                          <h4 style={{ marginTop: 0 }}>Not-Recently-Asked Syllabus Topics</h4>
                          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 18 }}>
                            {predOut.analysis.gaps.map((g, i) => (
                              <span key={i} className="pill" style={{ background: "rgba(245,158,11,0.12)", color: "#fcd34d" }}>
                                U{g.unit}: {g.topic}
                              </span>
                            ))}
                          </div>
                          {predOut.units?.length > 0 && (
                            <div className="card" style={{ marginBottom: 16, background: "#0d1018" }}>
                              <h4 style={{ marginTop: 0 }}>Unit-Wise Practice Question Bank</h4>
                              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
                                <select value={unitCfg.unitIdx} onChange={(e) => setUnitCfg({ ...unitCfg, unitIdx: Number(e.target.value) })}>
                                  {predOut.units.map((u, i) => <option key={i} value={i}>Unit {u.unit}: {u.title}</option>)}
                                </select>
                                <select value={unitCfg.marks} onChange={(e) => setUnitCfg({ ...unitCfg, marks: Number(e.target.value) })}>
                                  {[2, 5, 10].map((m) => <option key={m} value={m}>{m} Marks</option>)}
                                </select>
                                <select value={unitCfg.n} onChange={(e) => setUnitCfg({ ...unitCfg, n: Number(e.target.value) })}>
                                  {[3, 5].map((n) => <option key={n} value={n}>{n} Qs</option>)}
                                </select>
                                <button
                                  className="btn"
                                  style={{ "--btn-bg": "#d97706" }}
                                  disabled={busy}
                                  onClick={() => runPost("/api/predict/unitwise", { unit: predOut.units[unitCfg.unitIdx], marks: unitCfg.marks, n: unitCfg.n, units: predOut.units }, (d) => setUnitQs(d.questions || []))}
                                >
                                  <Sparkles size={14} /> Generate Unit Qs
                                </button>
                              </div>
                              {unitQs.map((q, i) => (
                                <div key={i} style={{ padding: "7px 0", borderBottom: "1px solid var(--border)", fontSize: "0.88rem" }}>
                                  <b>Q{i + 1}.</b> {q.text} <span className="pill" style={{ background: "rgba(255,255,255,0.06)", color: "#cbd5e1" }}>{q.marks}m</span>
                                  {q.answer && <div style={{ color: "#6ee7b7", fontSize: "0.82rem", marginTop: 4 }}>Answer: {q.answer}</div>}
                                </div>
                              ))}
                            </div>
                          )}
                          {predOut.analysis.repeated?.length > 0 && (
                            <>
                              <h4>Repeated Questions Across Papers</h4>
                              {predOut.analysis.repeated.map((r, i) => (
                                <div key={i} style={{ fontSize: "0.88rem", padding: "7px 0", borderBottom: "1px solid var(--border)" }}>
                                  {r.text} <span className="pill" style={{ background: "rgba(245,158,11,0.14)", color: "#fcd34d" }}>{r.years.join(", ")}</span>
                                </div>
                              ))}
                            </>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {page === "visual" && (
                <div className="card" style={{ borderTop: "2px solid #ec4899" }}>
                  <span className="pill" style={{ background: "rgba(236,72,153,0.14)", color: "#f9a8d4" }}>MODULE 03</span>
                  <h2 style={{ margin: "6px 0 16px", fontSize: "1.3rem" }}>Visual Learning Studio</h2>

                  <div className="studio-split">
                    <div>
                      <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 8 }}>Theme Palette</div>
                      <div style={{ display: "grid", gap: 8, marginBottom: 14 }}>
                        {INFO_THEMES.map((t) => (
                          <button
                            key={t.name}
                            className={`swatch-card ${infoCfg.theme === t.name ? "active" : ""}`}
                            onClick={() => setInfoCfg({ ...infoCfg, theme: t.name })}
                          >
                            <div className="swatch-bar" style={{ background: t.grad }} />
                            <div style={{ fontSize: "0.83rem", fontWeight: 500 }}>{t.name}</div>
                          </button>
                        ))}
                      </div>
                      <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 6 }}>Aspect Ratio</div>
                      <div className="seg-group" style={{ marginBottom: 14, width: "100%", justifyContent: "space-between" }}>
                        {["Portrait 9:16", "Square 1:1", "Landscape 16:9"].map((a) => (
                          <button key={a} className={`seg-btn ${infoCfg.aspect === a ? "active" : ""}`} onClick={() => setInfoCfg({ ...infoCfg, aspect: a })}>
                            {a.split(" ")[0]}
                          </button>
                        ))}
                      </div>
                      <input
                        type="text"
                        placeholder="Optional focus topic..."
                        value={infoCfg.topic}
                        onChange={(e) => setInfoCfg({ ...infoCfg, topic: e.target.value })}
                        style={{ width: "100%", marginBottom: 8 }}
                      />
                      <input
                        type="text"
                        placeholder="Custom title (optional)"
                        value={infoCfg.title}
                        onChange={(e) => setInfoCfg({ ...infoCfg, title: e.target.value })}
                        style={{ width: "100%", marginBottom: 8 }}
                      />
                      <input
                        type="text"
                        placeholder="Custom subtitle (optional)"
                        value={infoCfg.subtitle}
                        onChange={(e) => setInfoCfg({ ...infoCfg, subtitle: e.target.value })}
                        style={{ width: "100%", marginBottom: 14 }}
                      />
                      <button
                        className="btn"
                        style={{ "--btn-bg": "#db2777", width: "100%", justifyContent: "center" }}
                        disabled={busy || !selectedDoc}
                        onClick={() => runPost("/api/infographic", { doc_name: selectedDoc, ...infoCfg }, setInfoOut)}
                      >
                        {busy ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />} Generate Infographic
                      </button>
                    </div>

                    <div className="stage-box">
                      {infoOut ? (
                        <div style={{ width: "100%" }}>
                          {infoOut.note && <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: 10 }}>{infoOut.note}</div>}
                          <img src={`data:image/png;base64,${infoOut.image_b64}`} alt="Infographic" style={{ maxWidth: "100%", maxHeight: 620, borderRadius: 10, border: "1px solid var(--border)" }} />
                          <div style={{ display: "flex", gap: 10, justifyContent: "center", marginTop: 14 }}>
                            <a className="btn btn-ghost" href={`data:image/png;base64,${infoOut.image_b64}`} download="infographic.png" style={{ textDecoration: "none" }}>
                              <Download size={15} /> Download PNG
                            </a>
                            <a className="btn btn-ghost" href={`${API}/api/file?path=${encodeURIComponent(infoOut.pdf_path)}`} download="infographic.pdf" style={{ textDecoration: "none" }}>
                              <Download size={15} /> Download PDF
                            </a>
                          </div>
                        </div>
                      ) : (
                        <>
                          <Palette size={30} color="#ec4899" style={{ marginBottom: 10 }} />
                          <div>Select a theme and click <b>Generate Infographic</b> to preview here.</div>
                        </>
                      )}
                    </div>
                  </div>
                  {gallery.infographics?.length > 0 && (
                    <div style={{ marginTop: 20 }}>
                      <h4 style={{ marginBottom: 10 }}>Saved Infographics ({gallery.infographics.length})</h4>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: 12 }}>
                        {gallery.infographics.map((g) => (
                          <a key={g.name} href={`${API}/api/file?path=${encodeURIComponent(g.path)}`} target="_blank" rel="noreferrer" style={{ textDecoration: "none", color: "inherit" }}>
                            <div className="card" style={{ padding: 8 }}>
                              <img src={`${API}/api/file?path=${encodeURIComponent(g.path)}`} alt={g.name} style={{ width: "100%", height: 140, objectFit: "cover", borderRadius: 8 }} />
                              <div style={{ fontSize: "0.72rem", color: "var(--muted)", marginTop: 6, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{g.name}</div>
                            </div>
                          </a>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {page === "trailer" && (
                <div className="card" style={{ borderTop: "2px solid #06b6d4" }}>
                  <span className="pill" style={{ background: "rgba(6,182,212,0.14)", color: "#67e8f9" }}>MODULE 04</span>
                  <h2 style={{ margin: "6px 0 16px", fontSize: "1.3rem" }}>AI Learning Trailer Studio</h2>

                  <div className="studio-split">
                    <div>
                      <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 8 }}>Visual Style</div>
                      <div style={{ display: "grid", gap: 8, marginBottom: 14 }}>
                        {VIDEO_STYLES.map((s) => (
                          <button
                            key={s.name}
                            className={`swatch-card ${vidCfg.style === s.name ? "active" : ""}`}
                            style={vidCfg.style === s.name ? { borderColor: "#06b6d4", background: "rgba(6,182,212,0.1)" } : undefined}
                            onClick={() => setVidCfg({ ...vidCfg, style: s.name })}
                          >
                            <div className="swatch-bar" style={{ background: s.grad }} />
                            <div style={{ fontSize: "0.83rem", fontWeight: 500 }}>{s.name}</div>
                          </button>
                        ))}
                      </div>
                      <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: 6 }}>Duration</div>
                      <div className="seg-group" style={{ marginBottom: 14, width: "100%", justifyContent: "space-between" }}>
                        {[15, 30, 45, 60].map((d) => (
                          <button key={d} className={`seg-btn ${vidCfg.duration === d ? "active" : ""}`} onClick={() => setVidCfg({ ...vidCfg, duration: d })}>
                            {d}s
                          </button>
                        ))}
                      </div>
                      <input type="text" placeholder="Custom title (optional)" value={vidCfg.title} onChange={(e) => setVidCfg({ ...vidCfg, title: e.target.value })} style={{ width: "100%", marginBottom: 8 }} />
                      <input type="text" placeholder="Custom subtitle (optional)" value={vidCfg.subtitle} onChange={(e) => setVidCfg({ ...vidCfg, subtitle: e.target.value })} style={{ width: "100%", marginBottom: 14 }} />
                      <button
                        className="btn"
                        style={{ "--btn-bg": "#0891b2", width: "100%", justifyContent: "center" }}
                        disabled={busy || !selectedDoc}
                        onClick={() => runPost("/api/video", { doc_name: selectedDoc, ...vidCfg }, setVidOut)}
                      >
                        {busy ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />} Generate Trailer
                      </button>
                    </div>

                    <div className="stage-box">
                      {vidOut ? (
                        <div style={{ width: "100%", textAlign: "left" }}>
                          {vidOut.note && <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: 10 }}>{vidOut.note}</div>}
                          <video controls src={`${API}/api/file?path=${encodeURIComponent(vidOut.video_path)}`} style={{ width: "100%", borderRadius: 10, border: "1px solid var(--border)" }} />
                          <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
                            <a className="btn btn-ghost" href={`${API}/api/file?path=${encodeURIComponent(vidOut.video_path)}`} download="trailer.mp4" style={{ textDecoration: "none" }}>
                              <Download size={15} /> Download MP4
                            </a>
                            {vidOut.script && (
                              <button className="btn btn-ghost" onClick={() => downloadText(vidOut.script, "trailer_script.txt")}>
                                <Download size={15} /> Script (.txt)
                              </button>
                            )}
                          </div>
                          {vidOut.script && <div className="prose" style={{ marginTop: 14, padding: 14, background: "#0d1018", borderRadius: 10, border: "1px solid var(--border)" }}>{vidOut.script}</div>}
                        </div>
                      ) : (
                        <>
                          <Clapperboard size={30} color="#06b6d4" style={{ marginBottom: 10 }} />
                          <div>Choose a trailer style and duration, then click <b>Generate Trailer</b>.</div>
                        </>
                      )}
                    </div>
                  </div>
                  {gallery.videos?.length > 0 && (
                    <div style={{ marginTop: 20 }}>
                      <h4 style={{ marginBottom: 10 }}>Saved Trailers ({gallery.videos.length})</h4>
                      <div className="grid-2">
                        {gallery.videos.map((v) => (
                          <div key={v.name} className="card" style={{ padding: 12 }}>
                            <video controls src={`${API}/api/file?path=${encodeURIComponent(v.path)}`} style={{ width: "100%", borderRadius: 8 }} />
                            <div style={{ fontSize: "0.76rem", color: "var(--muted)", marginTop: 6 }}>{v.name}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}
