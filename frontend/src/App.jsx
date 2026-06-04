import { useState, useRef, useEffect } from "react";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

const EXAMPLES = [
  "Customers with transactions 10 times or more of their monthly income in the last month",
  "Customers with a number of transactions in a month 10 times their average number of transactions",
  "Accounts dormant for 6 months that suddenly have high activity",
];

function Spinner() {
  return (
    <span style={{ display: "inline-block", width: 15, height: 15, border: "2px solid #ffffff33", borderTopColor: "#fff", borderRadius: "50%", animation: "spin 0.7s linear infinite", verticalAlign: "middle" }} />
  );
}

function UserBubble({ text }) {
  return (
    <div style={{ border: "1.5px solid #4ade80", borderRadius: 8, padding: "16px 20px", color: "#ffffff", fontFamily: "'DM Mono', monospace", fontSize: 15, lineHeight: 1.7, background: "#0d1f14" }}>
      {text}
    </div>
  );
}

function AgentBubble({ text, sql, loading, onApprove, onReject, approved, rejected }) {
  const [edited, setEdited] = useState(sql || "");
  useEffect(() => { setEdited(sql || ""); }, [sql]);

  return (
    <div style={{ border: "1.5px solid #2a3142", borderRadius: 8, padding: "18px 20px", color: "#ffffff", fontFamily: "'DM Mono', monospace", fontSize: 14, lineHeight: 1.8, background: "#131720", display: "flex", flexDirection: "column", gap: 16 }}>
      {loading && !text ? (
        <span style={{ color: "#aab0c0", fontSize: 14 }}><Spinner /> &nbsp;thinking...</span>
      ) : (
        <>
          {text && (
            <p style={{ margin: 0, color: "#d8dde8", fontSize: 15, lineHeight: 1.8, whiteSpace: "pre-wrap" }}>{text}</p>
          )}

          {sql && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <span style={{ fontSize: 11, color: "#6b7280", letterSpacing: "0.12em" }}>GENERATED SQL — edit before approving if needed</span>
              <textarea
                value={edited}
                onChange={(e) => setEdited(e.target.value)}
                disabled={approved || rejected}
                rows={Math.min(16, edited.split("\n").length + 2)}
                style={{
                  background: "#0a0d12",
                  border: "1.5px solid #2a3142",
                  borderRadius: 6,
                  color: "#4ade80",
                  fontFamily: "'DM Mono', monospace",
                  fontSize: 13,
                  lineHeight: 1.8,
                  padding: "12px 14px",
                  resize: "vertical",
                  outline: "none",
                  width: "100%",
                  boxSizing: "border-box",
                }}
                onFocus={(e) => (e.target.style.borderColor = "#4ade80")}
                onBlur={(e) => (e.target.style.borderColor = "#2a3142")}
              />
            </div>
          )}

          {sql && !approved && !rejected && (
            <div style={{ display: "flex", gap: 10 }}>
              <button
                onClick={() => onApprove(edited)}
                style={{ background: "#4ade80", border: "none", borderRadius: 6, color: "#021a0a", fontFamily: "'DM Mono', monospace", fontSize: 13, fontWeight: 700, letterSpacing: "0.08em", padding: "9px 22px", cursor: "pointer", textTransform: "uppercase" }}
              >
                Approve & Run
              </button>
              <button
                onClick={onReject}
                style={{ background: "transparent", border: "1.5px solid #374151", borderRadius: 6, color: "#9ca3af", fontFamily: "'DM Mono', monospace", fontSize: 13, letterSpacing: "0.08em", padding: "9px 22px", cursor: "pointer", textTransform: "uppercase", transition: "all 0.15s" }}
                onMouseEnter={(e) => { e.currentTarget.style.borderColor = "#f87171"; e.currentTarget.style.color = "#f87171"; }}
                onMouseLeave={(e) => { e.currentTarget.style.borderColor = "#374151"; e.currentTarget.style.color = "#9ca3af"; }}
              >
                Reject
              </button>
            </div>
          )}

          {approved && (
            <span style={{ fontSize: 13, color: "#4ade80", letterSpacing: "0.06em" }}>✓ Approved — running query...</span>
          )}
          {rejected && (
            <span style={{ fontSize: 13, color: "#f87171", letterSpacing: "0.06em" }}>✗ Rejected</span>
          )}
        </>
      )}
    </div>
  );
}

function ResultsBubble({ summary, excel }) {
  const downloadExcel = () => {
    if (!excel?.base64) return;
    const bytes = atob(excel.base64);
    const arr = new Uint8Array(bytes.length);
    for (let i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
    const blob = new Blob([arr], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = excel.filename || "report.xlsx";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ border: "1.5px solid #2a3142", borderRadius: 8, padding: "18px 20px", background: "#131720", fontFamily: "'DM Mono', monospace", fontSize: 14, display: "flex", flexDirection: "column", gap: 16 }}>
      {summary && (
        <p style={{ margin: 0, color: "#d8dde8", lineHeight: 1.8, fontSize: 15, whiteSpace: "pre-wrap" }}>{summary}</p>
      )}
      {excel && (
        <div style={{ display: "flex", alignItems: "center", gap: 14, borderTop: "1px solid #1e2535", paddingTop: 14 }}>
          <span style={{ fontSize: 13, color: "#6b7280" }}>{excel.count} records found</span>
          <button
            onClick={downloadExcel}
            style={{ background: "#4ade80", border: "none", borderRadius: 6, color: "#021a0a", fontFamily: "'DM Mono', monospace", fontSize: 13, fontWeight: 700, letterSpacing: "0.08em", padding: "9px 22px", cursor: "pointer", textTransform: "uppercase" }}
          >
            Download Excel
          </button>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [agentMessages, setAgentMessages] = useState(null);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const addMsg = (msg) => setMessages((p) => [...p, msg]);
  const updateLast = (patch) => setMessages((p) => { const c = [...p]; c[c.length - 1] = { ...c[c.length - 1], ...patch }; return c; });

  const handleAgentResponse = (body) => {
    console.log("AGENT RESPONSE:", body);
    if (body.type === "needs_approval") {
      updateLast({ loading: false, text: body.explanation || "Here is the query I generated:", sql: body.sql, approved: false, rejected: false });
      setAgentMessages(body.messages);
    } else if (body.type === "done") {
      updateLast({ loading: false, type: "result", summary: body.summary, excel: body.excel });
      setAgentMessages(null);
    } else {
      updateLast({ loading: false, text: `Error: ${body.message || "Unknown error"}` });
      setAgentMessages(null);
    }
  };

  const handleSubmit = async () => {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setLoading(true);
    addMsg({ type: "user", text });
    addMsg({ type: "agent", text: "", loading: true });
    try {
      const res = await fetch(`${API_BASE}/api/agent/start`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scenario: text }) });
      const body = await res.json();
      if (!res.ok) throw new Error(body.error || "Request failed");
      handleAgentResponse(body);
    } catch (e) {
      updateLast({ loading: false, text: `Error: ${e.message}` });
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleApprove = async (msgIndex, sql) => {
    setMessages((p) => { const c = [...p]; c[msgIndex] = { ...c[msgIndex], approved: true }; return c; });
    setLoading(true);
    addMsg({ type: "agent", text: "", loading: true });
    try {
      const res = await fetch(`${API_BASE}/api/agent/approve`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: agentMessages, sql }) });
      const body = await res.json();
      if (!res.ok) throw new Error(body.error || "Request failed");
      handleAgentResponse(body);
    } catch (e) {
      updateLast({ loading: false, text: `Error: ${e.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleReject = (msgIndex) => {
    setMessages((p) => { const c = [...p]; c[msgIndex] = { ...c[msgIndex], rejected: true }; return c; });
    setAgentMessages(null);
  };

  const handleKeyDown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSubmit(); } };
  const empty = messages.length === 0;

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&display=swap');
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes fadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        html, body, #root { height: 100%; }
        body { background: #0c0f14; }
        ::-webkit-scrollbar { width: 5px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #2a3142; border-radius: 3px; }
        .msg-enter { animation: fadeUp 0.2s ease forwards; }
      `}</style>

      <div style={{ height: "100vh", display: "flex", flexDirection: "column", background: "#0c0f14" }}>

        {/* Header */}
        <header style={{ padding: "24px 0 18px", textAlign: "center", flexShrink: 0, borderBottom: "1px solid #1e2535" }}>
          <h1 style={{ fontFamily: "'DM Mono', monospace", fontSize: "clamp(14px, 2vw, 20px)", fontWeight: 500, letterSpacing: "0.2em", color: "#ffffff", textTransform: "uppercase" }}>
            Suspicious Transaction Report Generator
          </h1>
        </header>

        {/* Messages */}
        <div style={{ flex: 1, overflowY: "auto", padding: "28px 0" }}>
          <div style={{ maxWidth: 780, margin: "0 auto", padding: "0 24px" }}>
            {empty ? (
              <div style={{ border: "1.5px solid #4ade8044", borderRadius: 8, padding: "28px 24px", background: "#0d1f14" }} className="msg-enter">
                <p style={{ fontFamily: "'DM Mono', monospace", fontSize: 15, color: "#ffffff", marginBottom: 20 }}>
                  What report are you looking for?
                </p>
                <p style={{ fontFamily: "'DM Mono', monospace", fontSize: 12, color: "#4b5563", marginBottom: 12, letterSpacing: "0.08em" }}>eg:</p>
                <ul style={{ listStyle: "none", display: "flex", flexDirection: "column", gap: 10 }}>
                  {EXAMPLES.map((ex) => (
                    <li key={ex}>
                      <button
                        onClick={() => { setInput(ex); inputRef.current?.focus(); }}
                        style={{ background: "transparent", border: "none", color: "#6b7280", fontFamily: "'DM Mono', monospace", fontSize: 13, lineHeight: 1.7, cursor: "pointer", textAlign: "left", padding: 0, transition: "color 0.15s" }}
                        onMouseEnter={(e) => (e.currentTarget.style.color = "#d8dde8")}
                        onMouseLeave={(e) => (e.currentTarget.style.color = "#6b7280")}
                      >
                        {ex}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {messages.map((msg, i) => (
                  <div key={i} className="msg-enter">
                    {msg.type === "user" && <UserBubble text={msg.text} />}
                    {msg.type === "agent" && (
                      <AgentBubble
                        text={msg.text}
                        sql={msg.sql}
                        loading={msg.loading}
                        approved={msg.approved}
                        rejected={msg.rejected}
                        onApprove={(sql) => handleApprove(i, sql)}
                        onReject={() => handleReject(i)}
                      />
                    )}
                    {msg.type === "result" && <ResultsBubble summary={msg.summary} excel={msg.excel} />}
                  </div>
                ))}
                <div ref={bottomRef} />
              </div>
            )}
          </div>
        </div>

        {/* Input bar */}
        <div style={{ flexShrink: 0, borderTop: "1px solid #1e2535", padding: "16px 24px 20px", background: "#0c0f14" }}>
          <div
            style={{ maxWidth: 780, margin: "0 auto", display: "flex", gap: 10, alignItems: "center", border: "1.5px solid #4ade8055", borderRadius: 8, padding: "4px 4px 4px 18px", background: "#131720", transition: "border-color 0.2s" }}
            onFocusCapture={(e) => (e.currentTarget.style.borderColor = "#4ade80")}
            onBlurCapture={(e) => (e.currentTarget.style.borderColor = "#4ade8055")}
          >
            <input
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={loading}
              placeholder="Describe the suspicious pattern..."
              style={{ flex: 1, background: "transparent", border: "none", outline: "none", color: "#ffffff", fontFamily: "'DM Mono', monospace", fontSize: 14, lineHeight: 1.5, padding: "10px 0" }}
            />
            <button
              onClick={handleSubmit}
              disabled={loading || !input.trim()}
              style={{
                background: loading || !input.trim() ? "#1a2030" : "#4ade80",
                border: "none",
                borderRadius: 6,
                color: loading || !input.trim() ? "#4b5563" : "#021a0a",
                fontFamily: "'DM Mono', monospace",
                fontSize: 13,
                fontWeight: 700,
                letterSpacing: "0.1em",
                padding: "10px 24px",
                cursor: loading || !input.trim() ? "not-allowed" : "pointer",
                transition: "background 0.15s",
                textTransform: "uppercase",
                flexShrink: 0,
              }}
            >
              {loading ? <Spinner /> : "Enter"}
            </button>
          </div>
          <p style={{ textAlign: "center", fontFamily: "'DM Mono', monospace", fontSize: 11, color: "#2a3142", marginTop: 8, letterSpacing: "0.05em" }}>
            Press Enter to submit
          </p>
        </div>
      </div>
    </>
  );
}
