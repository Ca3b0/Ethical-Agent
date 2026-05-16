import { useState, useEffect, useCallback } from "react";

const API = "http://136.109.10.166:8000/api";

const fetchJSON = async (url, opts = {}) => {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
};

const ACTION_CONFIG = {
  show:      { label: "✅ Safe",      bg: "#E1F5EE", color: "#085041", border: "#9FE1CB" },
  warn:      { label: "⚠️ Caution",   bg: "#FAEEDA", color: "#854F0B", border: "#FAC775" },
  summarize: { label: "📋 Summary",   bg: "#EEF2FF", color: "#3730A3", border: "#C7D2FE" },
  rewrite:   { label: "✏️ Rewritten", bg: "#F0F4FF", color: "#1D4ED8", border: "#BFDBFE" },
  skip:      { label: "🚫 Hidden",    bg: "#FCEBEB", color: "#A32D2D", border: "#F09595" },
};

const RISK_COLOR = (score) => {
  if (score >= 0.65) return "#E24B4A";
  if (score >= 0.4)  return "#EF9F27";
  if (score >= 0.2)  return "#F0B429";
  return "#1D9E75";
};

const cleanText = (text) => {
  if (!text) return "";
  return text.replace(/<[^>]*>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").trim();
};

const ActionBadge = ({ action }) => {
  const c = ACTION_CONFIG[action] || ACTION_CONFIG.show;
  return (
    <span style={{
      background: c.bg, color: c.color, border: `1px solid ${c.border}`,
      borderRadius: 6, padding: "3px 10px", fontSize: 11, fontWeight: 700,
    }}>{c.label}</span>
  );
};

const Flag = ({ label }) => (
  <span style={{
    background: "#FAECE7", color: "#993C1D", borderRadius: 4,
    padding: "2px 8px", fontSize: 11, fontWeight: 600,
    marginRight: 4, marginBottom: 4, display: "inline-block",
  }}>{label.replace(/_/g, " ")}</span>
);

const RiskBar = ({ score }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 8, margin: "6px 0" }}>
    <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 5, overflow: "hidden" }}>
      <div style={{ width: `${score * 100}%`, height: "100%", background: RISK_COLOR(score), borderRadius: 4, transition: "width 0.8s" }} />
    </div>
    <span style={{ fontSize: 11, fontWeight: 700, color: RISK_COLOR(score), minWidth: 28 }}>
      {(score * 100).toFixed(0)}%
    </span>
  </div>
);

const CopyBtn = ({ text }) => {
  const [copied, setCopied] = useState(false);
  return (
    <button onClick={e => { e.stopPropagation(); navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); }} style={{
      background: copied ? "#E1F5EE" : "#f0f0f0", color: copied ? "#0F6E56" : "#666",
      border: "none", borderRadius: 6, padding: "3px 10px", fontSize: 11, fontWeight: 600, cursor: "pointer",
    }}>{copied ? "✓" : "Copy"}</button>
  );
};

const FeedbackBar = ({ trendId, flags, onFeedback }) => {
  const [sent, setSent] = useState(null);
  const submit = async (type) => {
    setSent(type);
    await fetchJSON(`${API}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ trend_id: trendId, feedback_type: type, flags }),
    });
    if (onFeedback) onFeedback(type);
  };
  if (sent) return <div style={{ fontSize: 11, color: "#1D9E75", marginTop: 8 }}>✓ Feedback saved to memory</div>;
  return (
    <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
      <span style={{ fontSize: 11, color: "#aaa", alignSelf: "center" }}>Was this helpful?</span>
      {[
        { type: "useful", label: "👍 Useful" },
        { type: "not_harmful", label: "✅ Not harmful" },
        { type: "dislike", label: "👎 Dislike" },
        { type: "skip", label: "🚫 Always skip" },
      ].map(f => (
        <button key={f.type} onClick={() => submit(f.type)} style={{
          background: "#f5f5f5", color: "#555", border: "1px solid #e0e0e0",
          borderRadius: 6, padding: "3px 10px", fontSize: 11, cursor: "pointer",
        }}>{f.label}</button>
      ))}
    </div>
  );
};

export default function App() {
  const [tab, setTab] = useState("feed");
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState([]);
  const [trendSummary, setTrendSummary] = useState(null);
  const [history, setHistory] = useState([]);
  const [report, setReport] = useState(null);
  const [maxItems, setMaxItems] = useState(10);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [filter, setFilter] = useState("all");
  const [manualContent, setManualContent] = useState("");
  const [manualChecking, setManualChecking] = useState(false);
  const [manualResult, setManualResult] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const loadHistory = useCallback(async () => {
    try { setHistory(await fetchJSON(`${API}/history?limit=30`)); } catch {}
  }, []);

  const loadReport = useCallback(async () => {
    try { setReport(await fetchJSON(`${API}/report`)); } catch {}
  }, []);

  const loadPreferences = useCallback(async () => {
    try { setPreferences(await fetchJSON(`${API}/preferences`)); } catch {}
  }, []);

  useEffect(() => { loadHistory(); loadReport(); loadPreferences(); }, []);

  const runPipeline = async () => {
    setRunning(true); setError(""); setResults([]); setSelected(null); setTrendSummary(null);
    try {
      const data = await fetchJSON(`${API}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sources: ["reddit"], max_items: maxItems }),
      });
      setResults(data.results || []);
      setTrendSummary(data.trend_summary);
      setReport(data.report);
      await loadHistory();
      await loadPreferences();
      setTab("feed");
    } catch (e) { setError(e.message); }
    finally { setRunning(false); }
  };

  const runManualCheck = async () => {
    if (!manualContent.trim()) return;
    setManualChecking(true); setManualResult(null);
    try {
      const data = await fetchJSON(`${API}/check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: manualContent, content_type: "post" }),
      });
      setManualResult(data);
    } catch (e) { setError(e.message); }
    finally { setManualChecking(false); }
  };

  const filteredResults = results.filter(r => {
    if (filter === "all") return true;
    if (filter === "toxic") return (r.ethics?.risk_score || 0) >= 0.4;
    if (filter === "rewritten") return r.action === "rewrite" || r.action === "summarize";
    if (filter === "safe") return r.action === "show";
    return true;
  });

  const TAB = (active) => ({
    padding: "8px 16px", border: "none",
    background: active ? "#fff" : "transparent",
    color: active ? "#111" : "#888",
    borderRadius: 8, cursor: "pointer",
    fontWeight: active ? 700 : 500, fontSize: 13,
    boxShadow: active ? "0 1px 4px rgba(0,0,0,0.1)" : "none",
  });

  const rewrittenCount = results.filter(r => r.action === "rewrite" || r.action === "summarize").length;
  const toxicCount = results.filter(r => (r.ethics?.risk_score || 0) >= 0.4).length;
  const skippedCount = results.filter(r => r.action === "skip").length;

  return (
    <div style={{ minHeight: "100vh", background: "#F4F5F7", fontFamily: "'Inter', sans-serif" }}>

      {/* Header */}
      <div style={{ background: "#0d1117", padding: "14px 32px", display: "flex", alignItems: "center", gap: 14 }}>
        <div style={{ width: 38, height: 38, borderRadius: 10, background: "linear-gradient(135deg, #1D9E75, #0F6E56)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 20 }}>⚖️</div>
        <div>
          <div style={{ color: "#fff", fontWeight: 800, fontSize: 18, letterSpacing: "-0.02em" }}>EquiFlow</div>
          <div style={{ color: "#5DCAA5", fontSize: 11, fontWeight: 500 }}>Autonomous Ethical Reddit Trend Agent · Read the internet without the hate</div>
        </div>
        <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
          <span style={{ background: "#1D9E7522", color: "#5DCAA5", border: "1px solid #1D9E7544", borderRadius: 6, padding: "4px 12px", fontSize: 11, fontWeight: 600 }}>🛡 NemoClaw Active</span>
          <span style={{ background: "#534AB722", color: "#AFA9EC", border: "1px solid #534AB744", borderRadius: 6, padding: "4px 12px", fontSize: 11, fontWeight: 600 }}>⚡ Nemotron</span>
        </div>
      </div>

      {/* Hero */}
      <div style={{ background: "linear-gradient(135deg, #0F6E56, #085041)", padding: "18px 32px" }}>
        <div style={{ fontSize: 20, fontWeight: 800, color: "#fff", marginBottom: 4 }}>
          Understand what's trending. Without the hate.
        </div>
        <div style={{ fontSize: 13, color: "#9FE1CB", lineHeight: 1.6, maxWidth: 650 }}>
          EquiFlow monitors Reddit trends in real time, detects toxic and biased posts,
          and automatically rewrites harmful content into neutral, factual summaries —
          so you stay informed without being exposed to hate speech and ragebait.
        </div>
      </div>

      {/* Tabs */}
      <div style={{ background: "#EEECEA", borderBottom: "1px solid #e0ddd8", padding: "8px 32px", display: "flex", gap: 4 }}>
        {[
          { key: "feed", label: `📰 Trend Feed${results.length ? ` (${results.length})` : ""}` },
          { key: "insights", label: "📊 Insights" },
          { key: "check", label: "✏️ Check Content" },
          { key: "memory", label: "🧠 Memory" },
        ].map(t => (
          <button key={t.key} style={TAB(tab === t.key)} onClick={() => setTab(t.key)}>{t.label}</button>
        ))}
      </div>

      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "28px 24px" }}>

        {/* FEED TAB */}
        {tab === "feed" && (
          <div>
            {/* Controls */}
            <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 24, flexWrap: "wrap" }}>
              <div>
                <h2 style={{ fontWeight: 800, color: "#111", marginBottom: 2 }}>Reddit Trend Feed</h2>
                <p style={{ color: "#666", fontSize: 13 }}>Live trends analyzed for toxicity — harmful posts rewritten neutrally</p>
              </div>
              <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{ fontSize: 13, color: "#666" }}>
                  Posts: <strong>{maxItems}</strong>
                  <input type="range" min={5} max={20} value={maxItems} onChange={e => setMaxItems(+e.target.value)} style={{ marginLeft: 8, width: 80 }} />
                </div>
                <button onClick={runPipeline} disabled={running} style={{
                  background: running ? "#ccc" : "linear-gradient(135deg, #1D9E75, #0F6E56)",
                  color: "#fff", border: "none", borderRadius: 10,
                  padding: "10px 24px", fontSize: 14, fontWeight: 700,
                  cursor: running ? "not-allowed" : "pointer",
                  boxShadow: running ? "none" : "0 4px 14px rgba(29,158,117,0.35)",
                }}>
                  {running ? "⏳ Scanning..." : "⚡ Scan Reddit"}
                </button>
              </div>
            </div>

            {error && <div style={{ background: "#FCEBEB", border: "1px solid #F09595", borderRadius: 10, padding: 14, color: "#A32D2D", fontSize: 13, marginBottom: 16 }}>⚠️ {error}</div>}

            {running && (
              <div style={{ background: "#fff", borderRadius: 12, padding: 20, border: "1px solid #e5e7eb", marginBottom: 20 }}>
                {[
                  { icon: "📡", text: "Fetching live Reddit trends..." },
                  { icon: "🔍", text: "Scoring each post for toxicity and bias..." },
                  { icon: "🤖", text: "Deciding actions: show, warn, rewrite, or skip..." },
                  { icon: "✏️", text: "Rewriting harmful posts into neutral summaries..." },
                  { icon: "🧠", text: "Updating preference memory..." },
                ].map((s, i) => (
                  <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 10, fontSize: 13, color: "#444" }}>
                    <span>{s.icon}</span><span>{s.text}</span>
                    <div style={{ marginLeft: "auto", width: 7, height: 7, borderRadius: "50%", background: "#1D9E75", animation: `pulse 1s ${i*0.2}s infinite` }} />
                  </div>
                ))}
                <style>{`@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.2}}`}</style>
              </div>
            )}

            {/* Trend summary banner */}
            {trendSummary?.summary && (
              <div style={{ background: "#0d1117", borderRadius: 12, padding: 16, marginBottom: 20, border: "1px solid #222" }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "#5DCAA5", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  🔍 What's trending in harmful content right now
                </div>
                <div style={{ fontSize: 14, color: "#ccc", lineHeight: 1.6 }}>{trendSummary.summary}</div>
                {trendSummary.patterns?.length > 0 && (
                  <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
                    {trendSummary.patterns.map(p => (
                      <span key={p.flag} style={{ background: "#FAECE733", color: "#F0997B", border: "1px solid #F0997B44", borderRadius: 6, padding: "2px 10px", fontSize: 11, fontWeight: 600 }}>
                        {p.flag.replace(/_/g, " ")} ×{p.count}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Stats bar */}
            {results.length > 0 && (
              <div style={{ display: "flex", gap: 10, marginBottom: 16, flexWrap: "wrap" }}>
                {[
                  { key: "all", label: `All (${results.length})`, color: "#534AB7" },
                  { key: "toxic", label: `🔥 Toxic (${toxicCount})`, color: "#E24B4A" },
                  { key: "rewritten", label: `✏️ Rewritten (${rewrittenCount})`, color: "#1D4ED8" },
                  { key: "safe", label: `✅ Safe (${results.length - toxicCount - skippedCount})`, color: "#1D9E75" },
                ].map(f => (
                  <button key={f.key} onClick={() => setFilter(f.key)} style={{
                    background: filter === f.key ? f.color + "22" : "#f5f5f5",
                    color: filter === f.key ? f.color : "#666",
                    border: `1px solid ${filter === f.key ? f.color + "55" : "#e0e0e0"}`,
                    borderRadius: 8, padding: "6px 14px", fontSize: 12, fontWeight: 700, cursor: "pointer",
                  }}>{f.label}</button>
                ))}
              </div>
            )}

            {results.length === 0 && !running && (
              <div style={{ textAlign: "center", padding: 80, color: "#aaa", background: "#fff", borderRadius: 14, border: "1px solid #e5e7eb" }}>
                <div style={{ fontSize: 48, marginBottom: 12 }}>📡</div>
                <div style={{ fontWeight: 600, marginBottom: 6 }}>No trends loaded yet</div>
                <div style={{ fontSize: 13 }}>Hit "Scan Reddit" to pull live trends</div>
              </div>
            )}

            {/* Feed cards */}
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {filteredResults.map((r, i) => {
                const isSelected = selected === i;
                const score = r.ethics?.risk_score || 0;
                const action = r.action || "show";
                const ac = ACTION_CONFIG[action] || ACTION_CONFIG.show;

                return (
                  <div key={i} style={{
                    background: "#fff", borderRadius: 12,
                    border: isSelected ? `2px solid #1D9E75` : "1px solid #e5e7eb",
                    overflow: "hidden", transition: "all 0.2s",
                    boxShadow: isSelected ? "0 4px 16px rgba(29,158,117,0.1)" : "0 1px 3px rgba(0,0,0,0.04)",
                  }}>
                    {/* Card header — always visible */}
                    <div onClick={() => setSelected(isSelected ? null : i)} style={{ padding: "16px 20px", cursor: "pointer" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
                        <span style={{ background: "#FF450022", color: "#FF4500", border: "1px solid #FF450044", borderRadius: 4, padding: "2px 8px", fontSize: 11, fontWeight: 700 }}>Reddit</span>
                        <ActionBadge action={action} />
                        {score > 0 && <span style={{ fontSize: 11, color: RISK_COLOR(score), fontWeight: 700 }}>Risk: {(score*100).toFixed(0)}%</span>}
                        <span style={{ marginLeft: "auto", fontSize: 11, color: "#ccc" }}>{isSelected ? "▲" : "▼"}</span>
                      </div>

                      <div style={{ fontWeight: 700, fontSize: 14, color: "#111", lineHeight: 1.5, marginBottom: 6 }}>
                        {r.trend?.title}
                      </div>

                      {score > 0 && <RiskBar score={score} />}

                      {r.ethics?.flags?.length > 0 && (
                        <div style={{ marginTop: 4 }}>
                          {r.ethics.flags.slice(0, 5).map(f => <Flag key={f} label={f} />)}
                        </div>
                      )}

                      {r.action_reason && (
                        <div style={{ fontSize: 12, color: "#666", marginTop: 6, fontStyle: "italic" }}>
                          {r.action_reason}
                        </div>
                      )}
                    </div>

                    {/* Expanded content */}
                    {isSelected && (
                      <div style={{ borderTop: "1px solid #f5f5f5", padding: "16px 20px", background: "#fafafa" }}>

                        {/* Ethics explanation */}
                        {r.ethics?.explanation && (
                          <div style={{ marginBottom: 14 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>🔍 Analysis</div>
                            <div style={{ fontSize: 13, color: "#444", lineHeight: 1.6, background: "#fff", borderRadius: 8, padding: 12, border: "1px solid #e5e7eb", borderLeft: `3px solid ${RISK_COLOR(score)}` }}>
                              {r.ethics.explanation}
                            </div>
                          </div>
                        )}

                        {/* Neutral rewrite */}
                        {r.rewrite && (
                          <div style={{ marginBottom: 14 }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                              <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em" }}>✏️ Neutral Rewrite</div>
                              <CopyBtn text={r.rewrite.rewrite} />
                            </div>
                            <div style={{ background: "#E1F5EE", borderRadius: 8, padding: 14, fontSize: 13, color: "#085041", lineHeight: 1.7, border: "1px solid #9FE1CB" }}>
                              {r.rewrite.rewrite}
                            </div>
                            {r.rewrite.note && (
                              <div style={{ fontSize: 12, color: "#854F0B", marginTop: 6, background: "#FAEEDA", borderRadius: 6, padding: "6px 10px" }}>
                                📝 {r.rewrite.note}
                              </div>
                            )}
                            {r.rewrite.core_topic && (
                              <div style={{ fontSize: 12, color: "#666", marginTop: 4 }}>
                                Core topic: <strong>{r.rewrite.core_topic}</strong>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Original (collapsed warning) */}
                        {(action === "warn" || action === "show") && r.trend?.summary && (
                          <div style={{ marginBottom: 14 }}>
                            <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>📄 Original Summary</div>
                            <div style={{ fontSize: 13, color: "#555", lineHeight: 1.6, background: "#fff", borderRadius: 8, padding: 12, border: "1px solid #e5e7eb" }}>
                              {cleanText(r.trend?.summary || "").slice(0, 300)}...
                            </div>
                          </div>
                        )}

                        {/* Source link */}
                        <a href={r.trend?.url} target="_blank" rel="noreferrer" onClick={e => e.stopPropagation()} style={{ fontSize: 12, color: "#888", display: "inline-block", marginBottom: 10 }}>
                          🔗 View on Reddit ↗
                        </a>

                        {/* Feedback */}
                        <FeedbackBar
                          trendId={r.trend?.id}
                          flags={r.ethics?.flags || []}
                          onFeedback={loadPreferences}
                        />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* INSIGHTS TAB */}
        {tab === "insights" && (
          <div>
            <h2 style={{ fontWeight: 800, color: "#111", marginBottom: 4 }}>Trend Insights</h2>
            <p style={{ color: "#666", fontSize: 14, marginBottom: 24 }}>What harmful narratives are spreading on Reddit right now</p>

            {/* Stats */}
            {results.length > 0 && (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
                {[
                  { label: "Posts Scanned", value: results.length, color: "#534AB7", icon: "📡" },
                  { label: "Toxic Posts", value: toxicCount, color: "#E24B4A", icon: "🔥" },
                  { label: "Rewritten", value: rewrittenCount, color: "#1D4ED8", icon: "✏️" },
                  { label: "Hidden", value: skippedCount, color: "#888", icon: "🚫" },
                ].map(s => (
                  <div key={s.label} style={{ background: "#fff", borderRadius: 14, padding: 20, border: "1px solid #e5e7eb", textAlign: "center" }}>
                    <div style={{ fontSize: 24, marginBottom: 4 }}>{s.icon}</div>
                    <div style={{ fontSize: 32, fontWeight: 800, color: s.color }}>{s.value}</div>
                    <div style={{ fontSize: 12, color: "#888", marginTop: 2 }}>{s.label}</div>
                  </div>
                ))}
              </div>
            )}

            {/* Pattern breakdown */}
            {trendSummary?.patterns?.length > 0 && (
              <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb", marginBottom: 20 }}>
                <div style={{ fontWeight: 700, marginBottom: 16, color: "#111" }}>🔥 Most Common Harmful Patterns</div>
                {trendSummary.patterns.map(p => (
                  <div key={p.flag} style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                    <span style={{ width: 130, fontSize: 13, fontWeight: 600, color: "#444" }}>{p.flag.replace(/_/g, " ")}</span>
                    <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 4, height: 8, overflow: "hidden" }}>
                      <div style={{
                        width: `${(p.count / (trendSummary.patterns[0]?.count || 1)) * 100}%`,
                        height: "100%", background: "#E24B4A", borderRadius: 4,
                      }} />
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 700, color: "#E24B4A", minWidth: 20 }}>{p.count}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Narrative summary */}
            {trendSummary?.summary && (
              <div style={{ background: "#0d1117", borderRadius: 14, padding: 24, border: "1px solid #222", marginBottom: 20 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: "#5DCAA5", marginBottom: 10, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  🤖 AI Narrative Analysis — Powered by Nemotron
                </div>
                <div style={{ fontSize: 14, color: "#ccc", lineHeight: 1.7 }}>{trendSummary.summary}</div>
              </div>
            )}

            {/* Action breakdown */}
            {trendSummary?.action_breakdown && (
              <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb" }}>
                <div style={{ fontWeight: 700, marginBottom: 16, color: "#111" }}>Agent Action Breakdown</div>
                <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                  {Object.entries(trendSummary.action_breakdown).map(([action, count]) => {
                    const ac = ACTION_CONFIG[action] || ACTION_CONFIG.show;
                    return (
                      <div key={action} style={{ background: ac.bg, border: `1px solid ${ac.border}`, borderRadius: 10, padding: "12px 20px", textAlign: "center", minWidth: 100 }}>
                        <div style={{ fontSize: 24, fontWeight: 800, color: ac.color }}>{count}</div>
                        <div style={{ fontSize: 12, color: ac.color, marginTop: 2 }}>{ac.label}</div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {results.length === 0 && (
              <div style={{ textAlign: "center", padding: 60, color: "#aaa", background: "#fff", borderRadius: 14, border: "1px solid #e5e7eb" }}>
                <div style={{ fontSize: 48, marginBottom: 12 }}>📊</div>
                <div style={{ fontWeight: 600 }}>No data yet — scan Reddit first</div>
              </div>
            )}
          </div>
        )}

        {/* CHECK CONTENT TAB */}
        {tab === "check" && (
          <div style={{ maxWidth: 780 }}>
            <h2 style={{ fontWeight: 800, color: "#111", marginBottom: 6 }}>Check Your Content</h2>
            <p style={{ color: "#666", fontSize: 14, marginBottom: 24, lineHeight: 1.6 }}>
              Paste any post, caption, essay, or comment. EquiFlow will scan it for bias and hate language,
              flag misinformation, and give you a clean neutral rewrite.
            </p>

            <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb", marginBottom: 16 }}>
              <textarea
                value={manualContent}
                onChange={e => setManualContent(e.target.value)}
                placeholder={`Paste your content here...\n\nExample:\n"Women are ruining modern workplaces because they can't handle pressure..."`}
                style={{
                  width: "100%", minHeight: 200, padding: 14, fontSize: 14,
                  lineHeight: 1.6, color: "#333", border: "1px solid #e0e0e0",
                  borderRadius: 10, resize: "vertical", fontFamily: "inherit",
                  outline: "none", boxSizing: "border-box",
                }}
              />
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 12 }}>
                <span style={{ fontSize: 12, color: "#aaa" }}>{manualContent.length} characters</span>
                <button onClick={runManualCheck} disabled={manualChecking || !manualContent.trim()} style={{
                  background: manualChecking || !manualContent.trim() ? "#ccc" : "linear-gradient(135deg, #534AB7, #3C3489)",
                  color: "#fff", border: "none", borderRadius: 10,
                  padding: "12px 32px", fontSize: 14, fontWeight: 700,
                  cursor: manualChecking || !manualContent.trim() ? "not-allowed" : "pointer",
                  boxShadow: manualChecking || !manualContent.trim() ? "none" : "0 4px 14px rgba(83,74,183,0.35)",
                }}>
                  {manualChecking ? "⏳ Analyzing..." : "🔍 Analyze & Rewrite"}
                </button>
              </div>
            </div>

            {manualResult && (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {/* Verdict */}
                <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb" }}>
                  <div style={{ display: "flex", gap: 20, alignItems: "center", marginBottom: 12 }}>
                    <div>
                      <div style={{ fontSize: 12, color: "#888", marginBottom: 4 }}>Verdict</div>
                      <div style={{ fontSize: 18, fontWeight: 800, color: RISK_COLOR(manualResult.risk_score) }}>
                        {manualResult.verdict}
                      </div>
                    </div>
                    <div style={{ marginLeft: "auto", textAlign: "right" }}>
                      <div style={{ fontSize: 12, color: "#888", marginBottom: 4 }}>Risk Score</div>
                      <div style={{ fontSize: 32, fontWeight: 800, color: RISK_COLOR(manualResult.risk_score) }}>
                        {(manualResult.risk_score * 100).toFixed(0)}%
                      </div>
                    </div>
                  </div>
                  <RiskBar score={manualResult.risk_score} />
                  <div style={{ fontSize: 13, color: "#444", lineHeight: 1.6, marginTop: 10 }}>{manualResult.explanation}</div>
                </div>

                {/* Flags + issues */}
                {manualResult.flags?.length > 0 && (
                  <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb" }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 10 }}>⚠️ Issues Detected</div>
                    <div style={{ marginBottom: 12 }}>{manualResult.flags.map(f => <Flag key={f} label={f} />)}</div>
                    {manualResult.specific_issues?.map((issue, i) => (
                      <div key={i} style={{ background: "#FAECE7", borderRadius: 8, padding: "10px 14px", fontSize: 13, color: "#7B341E", lineHeight: 1.5, borderLeft: "3px solid #E24B4A", marginBottom: 8 }}>
                        "{issue}"
                      </div>
                    ))}
                  </div>
                )}

                {/* Misinformation */}
                {manualResult.misinformation_flags?.length > 0 && (
                  <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #FAC775" }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 10 }}>🚨 Potential Misinformation</div>
                    {manualResult.misinformation_flags.map((f, i) => (
                      <div key={i} style={{ background: "#FAEEDA", borderRadius: 8, padding: "10px 14px", fontSize: 13, color: "#854F0B", lineHeight: 1.5, borderLeft: "3px solid #EF9F27", marginBottom: 8 }}>
                        ⚠️ {f}
                      </div>
                    ))}
                  </div>
                )}

                {/* Neutral rewrite */}
                {manualResult.rewritten && (
                  <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #9FE1CB" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                      <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: "0.05em" }}>✅ Neutral Rewrite</div>
                      <CopyBtn text={manualResult.rewritten} />
                    </div>
                    <div style={{ background: "#E1F5EE", borderRadius: 10, padding: 16, fontSize: 14, color: "#085041", lineHeight: 1.7, border: "1px solid #9FE1CB", whiteSpace: "pre-wrap" }}>
                      {manualResult.rewritten}
                    </div>
                    <div style={{ fontSize: 12, color: "#888", marginTop: 8 }}>
                      Voice and intent preserved — hate speech, bias, and harmful generalizations removed.
                    </div>
                  </div>
                )}

                {manualResult.risk_score === 0 && (
                  <div style={{ background: "#E1F5EE", borderRadius: 14, padding: 24, border: "1px solid #9FE1CB", textAlign: "center" }}>
                    <div style={{ fontSize: 40, marginBottom: 8 }}>🎉</div>
                    <div style={{ fontWeight: 800, fontSize: 18, color: "#085041" }}>Looks clean!</div>
                    <div style={{ fontSize: 14, color: "#1D9E75", marginTop: 4 }}>No harmful content detected.</div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* MEMORY TAB */}
        {tab === "memory" && (
          <div>
            <h2 style={{ fontWeight: 800, color: "#111", marginBottom: 4 }}>Memory & Preferences</h2>
            <p style={{ color: "#666", fontSize: 14, marginBottom: 24 }}>What EquiFlow has learned from your feedback</p>

            {preferences && (
              <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb", marginBottom: 20 }}>
                <div style={{ fontWeight: 700, marginBottom: 16, color: "#111" }}>Your Preferences</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                  <div>
                    <div style={{ fontSize: 12, color: "#888", marginBottom: 6 }}>Always skip these flags</div>
                    {preferences.always_skip_flags?.length > 0
                      ? preferences.always_skip_flags.map(f => <Flag key={f} label={f} />)
                      : <span style={{ fontSize: 13, color: "#aaa" }}>None set</span>}
                  </div>
                  <div style={{ display: "flex", gap: 16 }}>
                    <div style={{ textAlign: "center" }}>
                      <div style={{ fontSize: 28, fontWeight: 800, color: "#1D9E75" }}>{preferences.rewrite_count || 0}</div>
                      <div style={{ fontSize: 12, color: "#888" }}>Rewrites found useful</div>
                    </div>
                    <div style={{ textAlign: "center" }}>
                      <div style={{ fontSize: 28, fontWeight: 800, color: "#E24B4A" }}>{preferences.dislike_count || 0}</div>
                      <div style={{ fontSize: 12, color: "#888" }}>Posts disliked</div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div style={{ background: "#fff", borderRadius: 14, padding: 24, border: "1px solid #e5e7eb" }}>
              <div style={{ fontWeight: 700, marginBottom: 16, color: "#111" }}>Analysis History</div>
              {history.length === 0 ? (
                <div style={{ textAlign: "center", padding: 40, color: "#aaa" }}>No history yet</div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {history.map(h => (
                    <div key={h.id} style={{ display: "flex", alignItems: "center", gap: 14, padding: "10px 0", borderBottom: "1px solid #f5f5f5" }}>
                      <span style={{ fontSize: 12, fontWeight: 700, color: RISK_COLOR(h.risk_score), minWidth: 36 }}>{(h.risk_score * 100).toFixed(0)}%</span>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ fontWeight: 600, fontSize: 13, color: "#111", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{h.title}</div>
                        <div style={{ fontSize: 11, color: "#aaa" }}>{new Date(h.created_at).toLocaleString()}</div>
                      </div>
                      <div>{h.flags?.slice(0, 2).map(f => <Flag key={f} label={f} />)}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
