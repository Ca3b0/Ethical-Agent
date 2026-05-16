import { useState, useEffect, useCallback } from "react";

const API = "http://localhost:8000/api";

const fetchJSON = async (url, opts = {}) => {
  const r = await fetch(url, opts);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
};

const RISK_COLOR = (score) => {
  if (score >= 0.7) return "#E24B4A";
  if (score >= 0.4) return "#EF9F27";
  return "#1D9E75";
};

const RISK_LABEL = (score) => {
  if (score >= 0.7) return "High Risk";
  if (score >= 0.4) return "Medium";
  return "Clean";
};

const RiskBadge = ({ score }) => (
  <span style={{
    background: RISK_COLOR(score) + "22",
    color: RISK_COLOR(score),
    border: `1px solid ${RISK_COLOR(score)}55`,
    borderRadius: 6,
    padding: "2px 10px",
    fontSize: 12,
    fontWeight: 600,
    letterSpacing: "0.03em",
  }}>
    {RISK_LABEL(score)} — {(score * 100).toFixed(0)}%
  </span>
);

const Flag = ({ label }) => (
  <span style={{
    background: "#FAECE7",
    color: "#993C1D",
    borderRadius: 4,
    padding: "2px 8px",
    fontSize: 11,
    fontWeight: 500,
    marginRight: 4,
    marginBottom: 4,
    display: "inline-block",
  }}>
    {label}
  </span>
);

const ScoreBar = ({ score }) => (
  <div style={{ background: "#eee", borderRadius: 4, height: 6, overflow: "hidden", margin: "8px 0" }}>
    <div style={{
      width: `${score * 100}%`,
      height: "100%",
      background: RISK_COLOR(score),
      borderRadius: 4,
      transition: "width 0.6s ease",
    }} />
  </div>
);

export default function App() {
  const [tab, setTab] = useState("pipeline");
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState([]);
  const [history, setHistory] = useState([]);
  const [report, setReport] = useState(null);
  const [execSummary, setExecSummary] = useState("");
  const [loadingExec, setLoadingExec] = useState(false);
  const [sources, setSources] = useState({ reddit: true, news: true, jobs: false });
  const [maxItems, setMaxItems] = useState(8);
  const [error, setError] = useState("");
  const [selectedResult, setSelectedResult] = useState(null);

  const loadHistory = useCallback(async () => {
    try { setHistory(await fetchJSON(`${API}/history?limit=30`)); }
    catch { /* silent */ }
  }, []);

  const loadReport = useCallback(async () => {
    try { setReport(await fetchJSON(`${API}/report`)); }
    catch { /* silent */ }
  }, []);

  useEffect(() => {
    loadHistory();
    loadReport();
  }, []);

  const runPipeline = async () => {
    setRunning(true);
    setError("");
    setResults([]);
    setSelectedResult(null);
    try {
      const activeSources = Object.keys(sources).filter(k => sources[k]);
      const data = await fetchJSON(`${API}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sources: activeSources, max_items: maxItems }),
      });
      setResults(data.results || []);
      setReport(data.report);
      await loadHistory();
    } catch (e) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  };

  const getExecSummary = async () => {
    setLoadingExec(true);
    try {
      const d = await fetchJSON(`${API}/executive`, { method: "POST" });
      setExecSummary(d.summary);
    } catch (e) {
      setExecSummary("Failed to generate summary.");
    } finally {
      setLoadingExec(false);
    }
  };

  const TAB_STYLE = (active) => ({
    padding: "8px 20px",
    border: "none",
    background: active ? "#1D9E75" : "transparent",
    color: active ? "#fff" : "#666",
    borderRadius: 8,
    cursor: "pointer",
    fontWeight: 600,
    fontSize: 13,
    transition: "all 0.2s",
  });

  return (
    <div style={{ minHeight: "100vh", background: "#f4f5f7", fontFamily: "'Inter', sans-serif" }}>
      {/* Header */}
      <div style={{
        background: "#0d1117",
        padding: "18px 32px",
        display: "flex",
        alignItems: "center",
        gap: 16,
        borderBottom: "1px solid #222",
      }}>
        <div style={{
          width: 36, height: 36, borderRadius: 10,
          background: "linear-gradient(135deg, #1D9E75, #0F6E56)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 18,
        }}>⚖️</div>
        <div>
          <div style={{ color: "#fff", fontWeight: 800, fontSize: 18, letterSpacing: "-0.02em" }}>
            EthosAgent
          </div>
          <div style={{ color: "#76e3b8", fontSize: 11, fontWeight: 500 }}>
            Autonomous Ethical Content Analysis · Powered by NVIDIA Nemotron · NemoClaw Protected
          </div>
        </div>
        <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
          <span style={{
            background: "#1D9E7533", color: "#76e3b8", border: "1px solid #1D9E7555",
            borderRadius: 6, padding: "4px 10px", fontSize: 11, fontWeight: 600,
          }}>🛡 NemoClaw Active</span>
          <span style={{
            background: "#534AB733", color: "#afa9ec", border: "1px solid #534AB755",
            borderRadius: 6, padding: "4px 10px", fontSize: 11, fontWeight: 600,
          }}>⚡ Nemotron-70B</span>
        </div>
      </div>

      {/* Tab Bar */}
      <div style={{
        background: "#fff", borderBottom: "1px solid #e5e7eb",
        padding: "10px 32px", display: "flex", gap: 4,
      }}>
        {["pipeline", "results", "history", "report"].map(t => (
          <button key={t} style={TAB_STYLE(tab === t)} onClick={() => setTab(t)}>
            {{ pipeline: "🚀 Run Pipeline", results: "📊 Results", history: "🧠 Memory", report: "📄 Report" }[t]}
          </button>
        ))}
      </div>

      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "32px 24px" }}>

        {/* PIPELINE TAB */}
        {tab === "pipeline" && (
          <div>
            <h2 style={{ fontWeight: 800, marginBottom: 4, color: "#111" }}>Configure & Run</h2>
            <p style={{ color: "#666", marginBottom: 28, fontSize: 14 }}>
              Select data sources and trigger the autonomous analysis pipeline.
            </p>

            {/* Source selector */}
            <div style={{
              background: "#fff", borderRadius: 14, padding: 24, marginBottom: 20,
              border: "1px solid #e5e7eb", boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
            }}>
              <div style={{ fontWeight: 700, marginBottom: 16, color: "#111" }}>Data Sources</div>
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                {Object.keys(sources).map(src => (
                  <label key={src} style={{
                    display: "flex", alignItems: "center", gap: 8, cursor: "pointer",
                    background: sources[src] ? "#E1F5EE" : "#f9f9f9",
                    border: `1px solid ${sources[src] ? "#1D9E75" : "#e0e0e0"}`,
                    borderRadius: 8, padding: "8px 16px", fontSize: 13, fontWeight: 600,
                    color: sources[src] ? "#0F6E56" : "#666",
                    transition: "all 0.2s",
                  }}>
                    <input
                      type="checkbox"
                      checked={sources[src]}
                      onChange={e => setSources(s => ({ ...s, [src]: e.target.checked }))}
                      style={{ display: "none" }}
                    />
                    {{ reddit: "🔴 Reddit", news: "📰 News RSS", jobs: "💼 Job Posts" }[src]}
                  </label>
                ))}
              </div>
              <div style={{ marginTop: 20 }}>
                <label style={{ fontWeight: 700, fontSize: 13, color: "#444" }}>
                  Max items: <span style={{ color: "#1D9E75" }}>{maxItems}</span>
                </label>
                <input
                  type="range" min={3} max={20} value={maxItems}
                  onChange={e => setMaxItems(+e.target.value)}
                  style={{ display: "block", width: 220, marginTop: 8 }}
                />
              </div>
            </div>

            {/* Run button */}
            <button
              onClick={runPipeline}
              disabled={running}
              style={{
                background: running ? "#ccc" : "linear-gradient(135deg, #1D9E75, #0F6E56)",
                color: "#fff", border: "none", borderRadius: 10,
                padding: "14px 36px", fontSize: 15, fontWeight: 700,
                cursor: running ? "not-allowed" : "pointer",
                boxShadow: running ? "none" : "0 4px 14px rgba(29,158,117,0.35)",
                transition: "all 0.2s",
              }}
            >
              {running ? "⏳ Running pipeline..." : "⚡ Run Autonomous Pipeline"}
            </button>

            {error && (
              <div style={{
                marginTop: 20, background: "#FCEBEB", border: "1px solid #F09595",
                borderRadius: 10, padding: 16, color: "#A32D2D", fontSize: 14,
              }}>
                ⚠️ {error}
              </div>
            )}

            {/* Pipeline visualization */}
            <div style={{ marginTop: 32 }}>
              <div style={{ fontWeight: 700, marginBottom: 12, color: "#111" }}>Pipeline Architecture</div>
              <div style={{
                display: "flex", alignItems: "center", gap: 4,
                background: "#fff", borderRadius: 12, padding: 20,
                border: "1px solid #e5e7eb", flexWrap: "wrap",
              }}>
                {["📡 Trend Agent", "→", "🔍 Ethics Agent", "→", "✍️ Content Agent", "→", "🧠 Memory Agent", "→", "📊 Report Agent"].map((s, i) => (
                  <span key={i} style={{
                    padding: s === "→" ? "0 4px" : "8px 14px",
                    background: s === "→" ? "transparent" : "#f0faf6",
                    border: s === "→" ? "none" : "1px solid #1D9E7544",
                    borderRadius: 8, fontSize: 13, fontWeight: s === "→" ? 400 : 600,
                    color: s === "→" ? "#aaa" : "#0F6E56",
                  }}>{s}</span>
                ))}
              </div>
              <div style={{
                marginTop: 8, background: "#0d111733", borderRadius: 8, padding: "8px 14px",
                border: "1px dashed #1D9E7566", fontSize: 12, color: "#1D9E75", fontWeight: 600,
              }}>
                🛡 All LLM calls wrapped in NemoClaw policy guardrails — ethics, privacy, and safety enforced at inference
              </div>
            </div>

            {running && (
              <div style={{ marginTop: 24 }}>
                {["Fetching live content from sources...", "Running ethics analysis via Nemotron...", "Generating inclusive content alternatives...", "Persisting to memory..."].map((step, i) => (
                  <div key={i} style={{
                    display: "flex", alignItems: "center", gap: 10, marginBottom: 8,
                    fontSize: 14, color: "#444",
                  }}>
                    <div style={{
                      width: 8, height: 8, borderRadius: "50%",
                      background: "#1D9E75",
                      animation: "pulse 1s infinite",
                      animationDelay: `${i * 0.3}s`,
                    }} />
                    {step}
                  </div>
                ))}
                <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }`}</style>
              </div>
            )}
          </div>
        )}

        {/* RESULTS TAB */}
        {tab === "results" && (
          <div>
            <h2 style={{ fontWeight: 800, marginBottom: 4, color: "#111" }}>Analysis Results</h2>
            <p style={{ color: "#666", marginBottom: 24, fontSize: 14 }}>
              {results.length} items analyzed in the last pipeline run.
            </p>
            {results.length === 0 && (
              <div style={{ textAlign: "center", padding: 60, color: "#aaa" }}>
                No results yet. Run the pipeline first.
              </div>
            )}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
              {results.map((r, i) => (
                <div
                  key={i}
                  onClick={() => setSelectedResult(selectedResult?.trend?.id === r.trend?.id ? null : r)}
                  style={{
                    background: "#fff", borderRadius: 12, padding: 20,
                    border: selectedResult?.trend?.id === r.trend?.id ? "2px solid #1D9E75" : "1px solid #e5e7eb",
                    cursor: "pointer", transition: "all 0.2s",
                    boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8, marginBottom: 10 }}>
                    <span style={{
                      background: "#f1f3f5", color: "#555", borderRadius: 4,
                      padding: "2px 8px", fontSize: 11, fontWeight: 600, flexShrink: 0,
                    }}>
                      {r.trend?.source?.toUpperCase()}
                    </span>
                    {r.ethics && <RiskBadge score={r.ethics.risk_score} />}
                  </div>

                  <div style={{ fontWeight: 700, fontSize: 14, color: "#111", marginBottom: 6, lineHeight: 1.4 }}>
                    {r.trend?.title}
                  </div>
                  {r.ethics && <ScoreBar score={r.ethics.risk_score} />}

                  {r.ethics?.flags?.length > 0 && (
                    <div style={{ marginTop: 8 }}>
                      {r.ethics.flags.map(f => <Flag key={f} label={f} />)}
                    </div>
                  )}

                  {selectedResult?.trend?.id === r.trend?.id && (
                    <div style={{ marginTop: 16, borderTop: "1px solid #f0f0f0", paddingTop: 14 }}>
                      <div style={{ fontSize: 12, color: "#888", marginBottom: 6 }}>Ethics analysis</div>
                      <div style={{ fontSize: 13, color: "#444", marginBottom: 12 }}>{r.ethics?.explanation}</div>

                      {r.ethics?.needs_rewrite && (
                        <>
                          <div style={{ fontSize: 12, color: "#888", marginBottom: 4 }}>✅ Rewritten title</div>
                          <div style={{
                            background: "#E1F5EE", borderRadius: 8, padding: 10,
                            fontSize: 13, fontWeight: 600, color: "#0F6E56", marginBottom: 12,
                          }}>
                            {r.content?.rewritten_title}
                          </div>
                        </>
                      )}

                      <div style={{ fontSize: 12, color: "#888", marginBottom: 4 }}>📱 Caption</div>
                      <div style={{ fontSize: 13, color: "#333", marginBottom: 10, lineHeight: 1.5 }}>
                        {r.content?.caption}
                      </div>

                      <div style={{ fontSize: 12, color: "#888", marginBottom: 4 }}>🎬 Script hook</div>
                      <div style={{
                        background: "#f8f4ff", borderRadius: 8, padding: 10,
                        fontSize: 13, fontStyle: "italic", color: "#534AB7",
                      }}>
                        "{r.content?.script_hook}"
                      </div>

                      <div style={{ marginTop: 10, display: "flex", flexWrap: "wrap", gap: 4 }}>
                        {r.content?.hashtags?.map(h => (
                          <span key={h} style={{
                            background: "#eef2ff", color: "#534AB7", borderRadius: 4,
                            padding: "3px 8px", fontSize: 11, fontWeight: 500,
                          }}>{h}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* HISTORY TAB */}
        {tab === "history" && (
          <div>
            <h2 style={{ fontWeight: 800, marginBottom: 4, color: "#111" }}>Memory Log</h2>
            <p style={{ color: "#666", marginBottom: 24, fontSize: 14 }}>
              Persistent history of all analyzed content across sessions.
            </p>
            {history.length === 0 && (
              <div style={{ textAlign: "center", padding: 60, color: "#aaa" }}>No history yet.</div>
            )}
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {history.map(h => (
                <div key={h.id} style={{
                  background: "#fff", borderRadius: 10, padding: 16,
                  border: "1px solid #e5e7eb", display: "flex", alignItems: "center", gap: 16,
                }}>
                  <RiskBadge score={h.risk_score} />
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 600, fontSize: 13, color: "#111" }}>{h.title}</div>
                    <div style={{ fontSize: 12, color: "#888", marginTop: 2 }}>
                      {new Date(h.created_at).toLocaleString()}
                    </div>
                  </div>
                  {h.flags?.length > 0 && (
                    <div>{h.flags.slice(0, 2).map(f => <Flag key={f} label={f} />)}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* REPORT TAB */}
        {tab === "report" && (
          <div>
            <h2 style={{ fontWeight: 800, marginBottom: 4, color: "#111" }}>Report & Insights</h2>
            <p style={{ color: "#666", marginBottom: 24, fontSize: 14 }}>
              Aggregated analytics and AI-generated executive summary.
            </p>

            {report && (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 16, marginBottom: 24 }}>
                  {[
                    { label: "Total Analyzed", value: report.total_analyzed, color: "#1D9E75" },
                    { label: "High Risk", value: report.high_risk_count, color: "#E24B4A" },
                    { label: "Avg Risk Score", value: `${((report.avg_risk_score || 0) * 100).toFixed(0)}%`, color: "#EF9F27" },
                  ].map(s => (
                    <div key={s.label} style={{
                      background: "#fff", borderRadius: 12, padding: 24,
                      border: "1px solid #e5e7eb", textAlign: "center",
                    }}>
                      <div style={{ fontSize: 36, fontWeight: 800, color: s.color }}>{s.value}</div>
                      <div style={{ fontSize: 13, color: "#888", marginTop: 4 }}>{s.label}</div>
                    </div>
                  ))}
                </div>

                <div style={{
                  background: "#fff", borderRadius: 12, padding: 24,
                  border: "1px solid #e5e7eb", marginBottom: 20,
                }}>
                  <div style={{ fontWeight: 700, marginBottom: 12, color: "#111" }}>Top Issues Detected</div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {(report.top_flags || []).map(f => <Flag key={f} label={f} />)}
                    {(!report.top_flags || report.top_flags.length === 0) && (
                      <span style={{ color: "#aaa", fontSize: 13 }}>No flags yet</span>
                    )}
                  </div>
                </div>
              </>
            )}

            <div style={{ background: "#fff", borderRadius: 12, padding: 24, border: "1px solid #e5e7eb" }}>
              <div style={{ fontWeight: 700, marginBottom: 12, color: "#111" }}>🤖 AI Executive Summary</div>
              {execSummary ? (
                <p style={{ color: "#333", lineHeight: 1.7, fontSize: 14 }}>{execSummary}</p>
              ) : (
                <button
                  onClick={getExecSummary}
                  disabled={loadingExec}
                  style={{
                    background: "#534AB7", color: "#fff", border: "none", borderRadius: 8,
                    padding: "10px 24px", cursor: "pointer", fontWeight: 600, fontSize: 13,
                  }}
                >
                  {loadingExec ? "Generating..." : "Generate Summary via Nemotron"}
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
