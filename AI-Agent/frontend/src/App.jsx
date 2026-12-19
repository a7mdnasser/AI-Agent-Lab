import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import Sidebar from "./components/Sidebar";
import Chat from "./components/Chat";
import Documents from "./components/Documents";
import ProviderCards from "./components/ProviderCards";
import Reports from "./components/Reports";

const USER = "Student";
const SESSION = "session-" + Math.random().toString(36).slice(2, 8);

export default function App() {
  const [view, setView] = useState("dashboard");
  const provider = "ollama";
  const [health, setHealth] = useState(null);
  const [online, setOnline] = useState(true);
  const [docs, setDocs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [lastTrace, setLastTrace] = useState([]);
  const [temperature, setTemperature] = useState(0.2);
  const [stats, setStats] = useState({ total: 0, rag: 0, tools: 0, chat: 0, grounded: 0, latencies: [] });

  const refreshDocs = useCallback(() => api.documents().then((r) => setDocs(r.documents)).catch(() => {}), []);

  useEffect(() => {
    api
      .health()
      .then((h) => {
        setHealth(h);
        setOnline(true);
      })
      .catch(() => setOnline(false));
    refreshDocs();
  }, [refreshDocs]);

  const upload = async (file) => {
    setBusy(true);
    setNote("");
    try {
      const r = await api.upload(file);
      setNote(`Indexed ${r.name} (${r.chunks} chunks)`);
      await refreshDocs();
    } catch (e) {
      setNote("Error: " + e.message);
    } finally {
      setBusy(false);
    }
  };

  const ingest = async () => {
    setBusy(true);
    setNote("");
    try {
      const r = await api.ingestFolder();
      setNote(`Indexed ${Object.keys(r.ingested).length} file(s) from the local folder`);
      await refreshDocs();
    } catch (e) {
      setNote("Error: " + e.message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async (name) => {
    await api.deleteDoc(name);
    refreshDocs();
  };

  const send = async (text) => {
    setMessages((m) => [...m, { role: "user", text }]);
    setLoading(true);
    const t0 = performance.now();
    try {
      const r = await api.chat({ message: text, session_id: SESSION, provider, temperature });
      const ms = performance.now() - t0;
      setMessages((m) => [
        ...m,
        { role: "ai", text: r.answer, route: r.route, provider: r.provider, sources: r.sources, grounded: r.grounded, ms },
      ]);
      setLastTrace(r.trace);
      setStats((s) => ({
        total: s.total + 1,
        rag: s.rag + (r.route === "rag" ? 1 : 0),
        tools: s.tools + (r.route === "tools" ? 1 : 0),
        chat: s.chat + (r.route === "chat" ? 1 : 0),
        grounded: s.grounded + (r.route === "rag" && r.grounded ? 1 : 0),
        latencies: [...s.latencies, ms],
      }));
    } catch (e) {
      setMessages((m) => [...m, { role: "err", text: e.message }]);
    } finally {
      setLoading(false);
    }
  };

  const reset = async () => {
    await api.reset(SESSION).catch(() => {});
    setMessages([]);
    setLastTrace([]);
  };

  return (
    <>
      <div className="bg" />
      <div className="shell">
        <Sidebar view={view} setView={setView} />

        <main className="main">
          <header className="topbar">
            <div>
              <h1>Hello, {USER}</h1>
              <p>Welcome back! Your agent is ready.</p>
            </div>
            <div className="pill">
              <span className={`dot ${online ? "" : "off"}`} />
              {online ? `Backend online - ${provider}` : "Backend offline"}
            </div>
          </header>

          {view === "dashboard" && (
            <>
              <section className="banner glass">
                <div>
                  <h2>Ask your documents. The agent routes, retrieves and verifies.</h2>
                  <div className="actions">
                    <button className="btn" onClick={() => setView("documents")}>
                      Upload documents
                    </button>
                    <button className="btn ghost" onClick={() => setView("trace")}>
                      View agent trace
                    </button>
                  </div>
                </div>
                <div className="art">
                  <span className="c" />
                  <span className="a" />
                  <span className="b" />
                </div>
              </section>
              <div className="grid-2">
                <Chat messages={messages} loading={loading} onSend={send} onReset={reset} />
                <div className="stack">
                  <ProviderCards health={health} />
                  <Documents docs={docs} busy={busy} note={note} onUpload={upload} onIngest={ingest} onDelete={remove} compact />
                </div>
              </div>
            </>
          )}

          {view === "documents" && (
            <Documents docs={docs} busy={busy} note={note} onUpload={upload} onIngest={ingest} onDelete={remove} />
          )}

          {view === "trace" && (
            <section className="trace glass">
              <div className="card-title">
                Last agent run <small>{lastTrace.length} steps</small>
              </div>
              {lastTrace.length === 0 && <div className="empty" style={{ padding: 20 }}>Ask something to see the agent's steps.</div>}
              {lastTrace.map((t, i) => (
                <div className="step" key={i}>
                  <span className="n">{i + 1}</span>
                  <div>
                    <b>{t.step}</b>
                    <p>{t.detail}</p>
                  </div>
                </div>
              ))}
            </section>
          )}

          {view === "settings" && (
            <section className="panel glass">
              <div className="card-title">Settings</div>
              <div className="field">
                LLM provider
                <div className="select" aria-readonly="true">Ollama (local) - {health?.ollama_model || "qwen2.5:3b"}</div>
              </div>
              <div className="field">
                Temperature: {temperature.toFixed(2)}
                <input type="range" min="0" max="1" step="0.05" value={temperature} onChange={(e) => setTemperature(+e.target.value)} />
              </div>
              <div className="note">
                The local model, generation settings, and RAG options are configured in <code>backend/.env</code>.
              </div>
            </section>
          )}
        </main>

        <aside className="right">
          <Reports stats={stats} user={USER} />
        </aside>
      </div>
    </>
  );
}
