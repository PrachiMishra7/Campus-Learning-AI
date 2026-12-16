import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  BookOpen, FileText, Film, Image as ImageIcon, LayoutDashboard,
  Sparkles, Upload, CheckCircle2, AlertCircle, Loader2, Download, Check, X
} from "lucide-react";

const API = "http://localhost:8000";

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "study", label: "Study Assistant", icon: BookOpen },
  { id: "predictor", label: "Exam Predictor", icon: FileText },
  { id: "visual", label: "Visual Studio", icon: ImageIcon },
  { id: "trailer", label: "Trailer Studio", icon: Film },
];

export default function App() {
  const [page, setPage] = useState("overview");
  const [state, setState] = useState({ docs: [], active_doc: "", stats: {}, recent: [] });
  const [health, setHealth] = useState({ ok: false, message: "Connecting..." });
  const [selectedDoc, setSelectedDoc] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Study Assistant state
  const [studyTab, setStudyTab] = useState("summary");
  const [sectionIdx, setSectionIdx] = useState(0);
  const [summaryType, setSummaryType] = useState("Exam-Oriented Notes");
  const [summaryOut, setSummaryOut] = useState("");
  const [quizCfg, setQuizCfg] = useState({ num: 5, difficulty: "Medium", qType: "Multiple-choice questions" });
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [gradeRes, setGradeRes] = useState(null);

  // Exam Predictor state
  const [syllabusDoc, setSyllabusDoc] = useState("");
  const [paperDocs, setPaperDocs] = useState([]);
  const [predMeta, setPredMeta] = useState({ subject: "Machine Learning", code: "CS301", total_marks: 100, duration: "3 Hours" });
  const [predOut, setPredOut] = useState(null);
  const [showAnswers, setShowAnswers] = useState(false);

  // Visual Studio state
  const [infoCfg, setInfoCfg] = useState({ theme: "Minimal Academic", aspect: "Portrait 9:16", topic: "" });
  const [infoOut, setInfoOut] = useState(null);

  // Trailer Studio state
  const [vidCfg, setVidCfg] = useState({ style: "Cinematic Academic", duration: 15, title: "", subtitle: "" });
  const [vidOut, setVidOut] = useState(null);

  const refreshState = async () => {
    try {
      const [sRes, hRes] = await Promise.all([
        fetch(`${API}/api/state`).then((r) => r.json()),
        fetch(`${API}/api/health`).then((r) => r.json()),
      ]);
      setState(sRes);
      setHealth(hRes);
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
  }, []);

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

  const currentDocObj = state.docs.find((d) => d.name === selectedDoc);
  const docSections = currentDocObj?.sections || [];
  const maxTopicCount = Math.max(1, ...(predOut?.analysis?.topics?.map((t) => t.count) || [1]));

  const downloadText = (text, filename) => {
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-dot" />
          <span>Campus Learning AI</span>
        </div>
        <div style={{ flex: 1 }}>
          {NAV.map((n) => {
            const Icon = n.icon;
            return (
              <button
                key={n.id}
                className={`nav-item ${page === n.id ? "active" : ""}`}
                onClick={() => { setPage(n.id); setError(""); }}
              >
                <Icon size={17} />
                {n.label}
              </button>
            );
          })}
        </div>

        <div className="card" style={{ padding: 12, fontSize: "0.78rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
            {health.ok ? <CheckCircle2 size={14} color="#22c55e" /> : <AlertCircle size={14} color="#f59e0b" />}
            <span style={{ color: health.ok ? "#86efac" : "#fde68a", fontWeight: 500 }}>
              {health.ok ? "API Connected" : "API Status"}
            </span>
          </div>
          <div style={{ color: "var(--muted)", wordBreak: "break-word" }}>{health.message}</div>
        </div>
      </aside>

      <main className="main">
        <div className="container">
          {error && (
            <div className="card" style={{ borderColor: "#ef4444", background: "rgba(239,68,68,0.08)", marginBottom: 16 }}>
              {error}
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
                  <div className="card" style={{ marginBottom: 18 }}>
                    <h1 style={{ margin: "0 0 6px", fontSize: "1.65rem" }}>Campus Learning AI</h1>
                    <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.95rem" }}>
                      Turn lecture notes, syllabi, and past papers into structured summaries, adaptive quizzes, exam predictions, infographics, and video trailers.
                    </p>
                  </div>

                  <div className="grid-5">
                    {[
                      ["Documents", state.stats.documents ?? 0],
                      ["Quizzes", state.stats.quizzes ?? 0],
                      ["Predictions", state.stats.papers ?? 0],
                      ["Infographics", state.stats.infographics ?? 0],
                      ["Videos", state.stats.videos ?? 0],
                    ].map(([lbl, val]) => (
                      <div key={lbl} className="card" style={{ padding: 16 }}>
                        <div className="stat-val">{val}</div>
                        <div className="stat-lbl">{lbl}</div>
                      </div>
                    ))}
                  </div>

                  <div className="grid-2" style={{ marginBottom: 18 }}>
                    {[
                      ["01", "Study Assistant", "Generate 5 summary formats and interactive scored quizzes.", "study"],
                      ["02", "Exam Predictor", "Analyze past papers and syllabi for topic frequency and gaps.", "predictor"],
                      ["03", "Visual Studio", "Create themed, cleanly typeset infographics from any document.", "visual"],
                      ["04", "Trailer Studio", "Produce scripted, multi-scene MP4 educational trailers.", "trailer"],
                    ].map(([num, title, desc, target]) => (
                      <motion.div
                        key={num}
                        whileHover={{ y: -3, borderColor: "#3b82f6" }}
                        className="card"
                        style={{ cursor: "pointer" }}
                        onClick={() => setPage(target)}
                      >
                        <span className="pill">MODULE {num}</span>
                        <h3 style={{ margin: "10px 0 6px" }}>{title}</h3>
                        <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.88rem" }}>{desc}</p>
                      </motion.div>
                    ))}
                  </div>

                  <div className="grid-2">
                    <div className="card">
                      <h3 style={{ marginTop: 0 }}>Upload Document</h3>
                      <label className="btn btn-ghost" style={{ cursor: "pointer" }}>
                        <Upload size={16} /> Choose PDF, DOCX, PPTX, TXT, CSV
                        <input type="file" hidden onChange={handleUpload} />
                      </label>
                      <div style={{ marginTop: 12, color: "var(--muted)", fontSize: "0.85rem" }}>
                        Loaded: {state.docs.map((d) => d.name).join(", ") || "None"}
                      </div>
                    </div>
                    <div className="card">
                      <h3 style={{ marginTop: 0 }}>Recent Activity</h3>
                      {(state.recent.length ? state.recent : ["No activity yet."]).map((r, i) => (
                        <div key={i} style={{ fontSize: "0.85rem", color: "var(--muted)", padding: "4px 0" }}>• {r}</div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {page !== "overview" && page !== "predictor" && (
                <div className="card" style={{ marginBottom: 18, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
                  <div>
                    <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>Active Document</div>
                    <select value={selectedDoc} onChange={(e) => setSelectedDoc(e.target.value)} style={{ marginTop: 4, minWidth: 260 }}>
                      {state.docs.map((d) => <option key={d.name} value={d.name}>{d.name} ({d.size})</option>)}
                    </select>
                  </div>
                  <label className="btn btn-ghost">
                    <Upload size={15} /> Upload New
                    <input type="file" hidden onChange={handleUpload} />
                  </label>
                </div>
              )}

              {page === "study" && (
                <div className="card">
                  <div className="tabs">
                    <button className={`tab-btn ${studyTab === "summary" ? "active" : ""}`} onClick={() => setStudyTab("summary")}>Summary</button>
                    <button className={`tab-btn ${studyTab === "quiz" ? "active" : ""}`} onClick={() => setStudyTab("quiz")}>Interactive Quiz</button>
                  </div>

                  <div style={{ marginBottom: 14 }}>
                    <select value={sectionIdx} onChange={(e) => setSectionIdx(Number(e.target.value))} style={{ minWidth: 260 }}>
                      <option value={0}>Entire document</option>
                      {docSections.map((s, i) => <option key={i} value={i + 1}>{i + 1}. {s}</option>)}
                    </select>
                  </div>

                  {studyTab === "summary" && (
                    <div>
                      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 16 }}>
                        <select value={summaryType} onChange={(e) => setSummaryType(e.target.value)}>
                          {["Quick Summary", "Detailed Summary", "Exam-Oriented Notes", "Bullet-Point Revision Notes", "Unit-Wise Summary"].map((t) => (
                            <option key={t}>{t}</option>
                          ))}
                        </select>
                        <button
                          className="btn"
                          disabled={busy || !selectedDoc}
                          onClick={() => runPost("/api/summarize", { doc_name: selectedDoc, summary_type: summaryType, section_index: sectionIdx || null }, (d) => setSummaryOut(d.summary))}
                        >
                          {busy ? <Loader2 size={15} /> : <Sparkles size={15} />} Generate Summary
                        </button>
                        {summaryOut && (
                          <>
                            <button
                              className="btn btn-ghost"
                              onClick={() => downloadBlob("/api/export/summary-pdf", { title: selectedDoc, mode: summaryType, text: summaryOut }, "summary.pdf")}
                            >
                              <Download size={15} /> PDF
                            </button>
                            <button
                              className="btn btn-ghost"
                              onClick={() => downloadText(summaryOut, "summary.txt")}
                            >
                              <Download size={15} /> TXT
                            </button>
                          </>
                        )}
                      </div>
                      {summaryOut && (
                        <div className="md">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>{summaryOut}</ReactMarkdown>
                        </div>
                      )}
                    </div>
                  )}

                  {studyTab === "quiz" && (
                    <div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
                        <select value={quizCfg.num} onChange={(e) => setQuizCfg({ ...quizCfg, num: Number(e.target.value) })}>
                          {[5, 10, 15, 20].map((n) => <option key={n} value={n}>{n} Questions</option>)}
                        </select>
                        <select value={quizCfg.difficulty} onChange={(e) => setQuizCfg({ ...quizCfg, difficulty: e.target.value })}>
                          {["Easy", "Medium", "Hard"].map((d) => <option key={d}>{d}</option>)}
                        </select>
                        <select value={quizCfg.qType} onChange={(e) => setQuizCfg({ ...quizCfg, qType: e.target.value })}>
                          {["Multiple-choice questions", "True or False", "Short-answer questions"].map((t) => <option key={t}>{t}</option>)}
                        </select>
                        <button
                          className="btn"
                          disabled={busy || !selectedDoc}
                          onClick={() => runPost("/api/quiz", { doc_name: selectedDoc, num_questions: quizCfg.num, difficulty: quizCfg.difficulty, q_type: quizCfg.qType, section_index: sectionIdx || null }, (d) => { setQuiz(d.questions); setAnswers({}); setGradeRes(null); })}
                        >
                          {busy ? <Loader2 size={15} /> : <Sparkles size={15} />} Create Quiz
                        </button>
                        {quiz && (
                          <>
                            <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/quiz-pdf", { questions: quiz, title: selectedDoc, with_answers: false }, "quiz.pdf")}>
                              <Download size={15} /> Quiz PDF
                            </button>
                            <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/quiz-pdf", { questions: quiz, title: selectedDoc, with_answers: true }, "answer_key.pdf")}>
                              <Download size={15} /> Answer Key PDF
                            </button>
                          </>
                        )}
                      </div>

                      {gradeRes && (
                        <div className="card" style={{ marginBottom: 16, background: "rgba(59,130,246,0.08)", borderColor: "rgba(59,130,246,0.35)" }}>
                          <div style={{ display: "flex", gap: 24, alignItems: "center", flexWrap: "wrap" }}>
                            <div><b style={{ fontSize: "1.4rem" }}>{gradeRes.correct}/{gradeRes.total}</b> <span style={{ color: "var(--muted)" }}>Score ({gradeRes.pct}%)</span></div>
                            {gradeRes.revise?.length > 0 && (
                              <div style={{ fontSize: "0.86rem", color: "#fde68a" }}>Topics to revise: {gradeRes.revise.join(", ")}</div>
                            )}
                          </div>
                        </div>
                      )}

                      {quiz?.map((q, idx) => (
                        <div key={idx} style={{ marginBottom: 14, paddingBottom: 12, borderBottom: "1px solid var(--border)" }}>
                          <div style={{ fontWeight: 500, marginBottom: 8 }}>{idx + 1}. {q.question}</div>
                          {q.options ? q.options.map((opt) => (
                            <label key={opt} style={{ display: "block", fontSize: "0.88rem", color: "var(--muted)", cursor: "pointer", padding: "3px 0" }}>
                              <input
                                type="radio"
                                name={`q_${idx}`}
                                checked={answers[idx] === opt}
                                onChange={() => setAnswers({ ...answers, [idx]: opt })}
                                style={{ marginRight: 8 }}
                              />
                              {opt}
                            </label>
                          )) : (
                            <input
                              type="text"
                              placeholder="Type your short answer..."
                              value={answers[idx] || ""}
                              onChange={(e) => setAnswers({ ...answers, [idx]: e.target.value })}
                              style={{ width: "100%", maxWidth: 520 }}
                            />
                          )}
                          {gradeRes?.results?.[idx] && (
                            <div style={{ fontSize: "0.83rem", marginTop: 6, color: gradeRes.results[idx].ok ? "#4ade80" : "#f87171", display: "flex", alignItems: "center", gap: 6 }}>
                              {gradeRes.results[idx].ok ? <Check size={14} /> : <X size={14} />}
                              <span>
                                {gradeRes.results[idx].ok ? "Correct" : `Answer: ${gradeRes.results[idx].answer}`}
                                {gradeRes.results[idx].explanation ? ` — ${gradeRes.results[idx].explanation}` : ""}
                              </span>
                            </div>
                          )}
                        </div>
                      ))}

                      {quiz && (
                        <button className="btn" onClick={() => runPost("/api/quiz/grade", { questions: quiz, answers }, setGradeRes)}>
                          Submit & Grade Quiz
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )}

              {page === "predictor" && (
                <div>
                  <div className="card" style={{ marginBottom: 18 }}>
                    <h3 style={{ marginTop: 0 }}>AI Examination Predictor</h3>
                    <div className="grid-2" style={{ marginBottom: 14 }}>
                      <div>
                        <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginBottom: 6 }}>Syllabus Document</div>
                        <select value={syllabusDoc} onChange={(e) => setSyllabusDoc(e.target.value)} style={{ width: "100%" }}>
                          {state.docs.map((d) => <option key={d.name} value={d.name}>{d.name}</option>)}
                        </select>
                      </div>
                      <div>
                        <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginBottom: 6 }}>Past Question Papers (optional)</div>
                        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", paddingTop: 6 }}>
                          {state.docs.filter((d) => d.name !== syllabusDoc).map((d) => (
                            <label key={d.name} style={{ fontSize: "0.86rem", cursor: "pointer" }}>
                              <input
                                type="checkbox"
                                checked={paperDocs.includes(d.name)}
                                onChange={(e) => setPaperDocs(e.target.checked ? [...paperDocs, d.name] : paperDocs.filter((x) => x !== d.name))}
                                style={{ marginRight: 6 }}
                              />
                              {d.name}
                            </label>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
                      <input type="text" placeholder="Subject" value={predMeta.subject} onChange={(e) => setPredMeta({ ...predMeta, subject: e.target.value })} />
                      <input type="text" placeholder="Course Code" value={predMeta.code} onChange={(e) => setPredMeta({ ...predMeta, code: e.target.value })} style={{ width: 120 }} />
                      <input type="number" placeholder="Total Marks" value={predMeta.total_marks} onChange={(e) => setPredMeta({ ...predMeta, total_marks: Number(e.target.value) })} style={{ width: 110 }} />
                      <input type="text" placeholder="Duration" value={predMeta.duration} onChange={(e) => setPredMeta({ ...predMeta, duration: e.target.value })} style={{ width: 120 }} />
                    </div>
                    <button
                      className="btn"
                      disabled={busy || !syllabusDoc}
                      onClick={() => runPost("/api/predict", { syllabus_doc: syllabusDoc, paper_docs: paperDocs, ...predMeta }, setPredOut)}
                    >
                      {busy ? <Loader2 size={15} /> : <Sparkles size={15} />} Analyze & Predict Paper
                    </button>
                  </div>

                  {predOut && (
                    <div style={{ display: "grid", gap: 16 }}>
                      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                        <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/paper-pdf", { paper: predOut.paper, meta: predOut.meta, has_history: predOut.has_history }, "predicted_paper.pdf")}>
                          <Download size={15} /> Predicted Paper PDF
                        </button>
                        <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/paper-key-pdf", { paper: predOut.paper, meta: predOut.meta }, "answer_key.pdf")}>
                          <Download size={15} /> Answer Key PDF
                        </button>
                        <button className="btn btn-ghost" onClick={() => downloadBlob("/api/export/analysis-pdf", { analysis: predOut.analysis, meta: predOut.meta, has_history: predOut.has_history }, "topic_analysis.pdf")}>
                          <Download size={15} /> Analysis Report PDF
                        </button>
                      </div>

                      <div className="grid-2">
                        <div className="card">
                          <h4 style={{ marginTop: 0 }}>Topic Frequency</h4>
                          {predOut.analysis.topics.filter((t) => t.count > 0).slice(0, 10).map((t, i) => (
                            <div key={i} style={{ marginBottom: 10 }}>
                              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem" }}>
                                <span>{t.topic} <span style={{ color: "var(--muted)" }}>(Unit {t.unit})</span></span>
                                <b>{t.count}x · {t.marks}m</b>
                              </div>
                              <div className="bar-track"><div className="bar-fill" style={{ width: `${(t.count / maxTopicCount) * 100}%` }} /></div>
                            </div>
                          ))}
                        </div>

                        <div className="card">
                          <h4 style={{ marginTop: 0 }}>Unit Breakdown & Coverage Gaps</h4>
                          {predOut.analysis.units.map((u, i) => (
                            <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", padding: "4px 0", borderBottom: "1px solid var(--border)" }}>
                              <span>Unit {u.unit} — {u.title}</span>
                              <span style={{ color: "var(--muted)" }}>{u.questions} Qs · {u.marks}m · {u.covered}/{u.total_topics} seen</span>
                            </div>
                          ))}
                          <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 12 }}>
                            {predOut.analysis.gaps.slice(0, 12).map((g, i) => (
                              <span key={i} className="pill" style={{ background: "rgba(245,158,11,0.12)", color: "#fcd34d" }}>
                                U{g.unit}: {g.topic}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>

                      {predOut.analysis.repeated?.length > 0 && (
                        <div className="card">
                          <h4 style={{ marginTop: 0 }}>Repeated Questions Across Papers</h4>
                          {predOut.analysis.repeated.map((r, i) => (
                            <div key={i} style={{ fontSize: "0.88rem", padding: "6px 0", borderBottom: "1px solid var(--border)" }}>
                              {r.text} <span className="pill">{r.years.join(", ")}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      <div className="card">
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                          <h4 style={{ margin: 0 }}>Predicted Practice Question Paper</h4>
                          <button className="btn btn-ghost" onClick={() => setShowAnswers(!showAnswers)}>
                            {showAnswers ? "Hide Model Answers" : "Show Model Answers"}
                          </button>
                        </div>
                        {predOut.paper.sections.map((sec, si) => (
                          <div key={si} style={{ marginBottom: 16 }}>
                            <h4 style={{ color: "#93c5fd", marginBottom: 4 }}>{sec.name}</h4>
                            {sec.instructions && <p style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: 0 }}>{sec.instructions}</p>}
                            {sec.questions.map((q, qi) => (
                              <div key={qi} style={{ padding: "8px 0", borderBottom: "1px solid var(--border)", fontSize: "0.9rem" }}>
                                <div><b>Q{q.no}.</b> {q.text} <span style={{ color: "var(--muted)" }}>[{q.marks} marks · Unit {q.unit}]</span></div>
                                {showAnswers && q.answer && (
                                  <div style={{ marginTop: 6, color: "#86efac", fontSize: "0.84rem" }}>Answer: {q.answer}</div>
                                )}
                              </div>
                            ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {page === "visual" && (
                <div className="card">
                  <h3 style={{ marginTop: 0 }}>Visual Learning Studio</h3>
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 16 }}>
                    <select value={infoCfg.theme} onChange={(e) => setInfoCfg({ ...infoCfg, theme: e.target.value })}>
                      {["Minimal Academic", "Modern Gradient", "Scientific Illustration", "Corporate Professional", "Colorful Educational"].map((t) => <option key={t}>{t}</option>)}
                    </select>
                    <select value={infoCfg.aspect} onChange={(e) => setInfoCfg({ ...infoCfg, aspect: e.target.value })}>
                      {["Portrait 9:16", "Square 1:1", "Landscape 16:9"].map((a) => <option key={a}>{a}</option>)}
                    </select>
                    <input
                      type="text"
                      placeholder="Optional focus topic..."
                      value={infoCfg.topic}
                      onChange={(e) => setInfoCfg({ ...infoCfg, topic: e.target.value })}
                    />
                    <button
                      className="btn"
                      disabled={busy || !selectedDoc}
                      onClick={() => runPost("/api/infographic", { doc_name: selectedDoc, ...infoCfg }, setInfoOut)}
                    >
                      {busy ? <Loader2 size={15} /> : <Sparkles size={15} />} Generate Infographic
                    </button>
                  </div>
                  {infoOut && (
                    <div>
                      {infoOut.note && <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: 10 }}>{infoOut.note}</div>}
                      <img src={`data:image/png;base64,${infoOut.image_b64}`} alt="Infographic" style={{ maxWidth: "100%", borderRadius: 10, border: "1px solid var(--border)" }} />
                      <div style={{ display: "flex", gap: 10, marginTop: 14 }}>
                        <a className="btn btn-ghost" href={`data:image/png;base64,${infoOut.image_b64}`} download="infographic.png" style={{ textDecoration: "none" }}>
                          <Download size={15} /> Download PNG
                        </a>
                        <a className="btn btn-ghost" href={`${API}/api/file?path=${encodeURIComponent(infoOut.pdf_path)}`} download="infographic.pdf" style={{ textDecoration: "none" }}>
                          <Download size={15} /> Download PDF
                        </a>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {page === "trailer" && (
                <div className="card">
                  <h3 style={{ marginTop: 0 }}>AI Learning Trailer Studio</h3>
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 16 }}>
                    <select value={vidCfg.style} onChange={(e) => setVidCfg({ ...vidCfg, style: e.target.value })}>
                      {["Cinematic Academic", "Futuristic Technology", "Minimal Educational", "Documentary Style"].map((s) => <option key={s}>{s}</option>)}
                    </select>
                    <select value={vidCfg.duration} onChange={(e) => setVidCfg({ ...vidCfg, duration: Number(e.target.value) })}>
                      {[15, 30, 45, 60].map((d) => <option key={d} value={d}>{d}s</option>)}
                    </select>
                    <input type="text" placeholder="Custom title (optional)" value={vidCfg.title} onChange={(e) => setVidCfg({ ...vidCfg, title: e.target.value })} />
                    <input type="text" placeholder="Custom subtitle (optional)" value={vidCfg.subtitle} onChange={(e) => setVidCfg({ ...vidCfg, subtitle: e.target.value })} />
                    <button
                      className="btn"
                      disabled={busy || !selectedDoc}
                      onClick={() => runPost("/api/video", { doc_name: selectedDoc, ...vidCfg }, setVidOut)}
                    >
                      {busy ? <Loader2 size={15} /> : <Sparkles size={15} />} Generate Trailer
                    </button>
                  </div>
                  {vidOut && (
                    <div>
                      {vidOut.note && <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: 10 }}>{vidOut.note}</div>}
                      <video controls src={`${API}/api/file?path=${encodeURIComponent(vidOut.video_path)}`} style={{ width: "100%", borderRadius: 10 }} />
                      <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
                        <a className="btn btn-ghost" href={`${API}/api/file?path=${encodeURIComponent(vidOut.video_path)}`} download="trailer.mp4" style={{ textDecoration: "none" }}>
                          <Download size={15} /> Download MP4
                        </a>
                        {vidOut.script && (
                          <button className="btn btn-ghost" onClick={() => downloadText(vidOut.script, "trailer_script.txt")}>
                            <Download size={15} /> Download Script (.txt)
                          </button>
                        )}
                      </div>
                      {vidOut.script && <div className="prose" style={{ marginTop: 14, padding: 14, background: "#0b0e14", borderRadius: 8 }}>{vidOut.script}</div>}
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
