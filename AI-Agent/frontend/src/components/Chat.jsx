import { useEffect, useRef, useState } from "react";

const SUGGESTIONS = [
  "Summarize my documents",
  "What is RAG?",
  "Calculate (125 * 4) / 5",
  "What time is it?",
];

export default function Chat({ messages, loading, onSend, onReset }) {
  const [text, setText] = useState("");
  const end = useRef(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const submit = (e) => {
    e?.preventDefault();
    const t = text.trim();
    if (!t || loading) return;
    setText("");
    onSend(t);
  };

  return (
    <section className="chat glass">
      <div className="card-title">
        Conversation
        <button className="btn ghost" style={{ padding: "6px 12px" }} onClick={onReset}>
          New chat
        </button>
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <div className="empty">
            Ask a question about your documents,
            <br />
            or try a tool like the calculator.
            <div className="suggest">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => onSend(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.text}
            {m.role === "ai" && (
              <>
                <div className="meta">
                  <span className="tag">route: {m.route}</span>
                  <span className="tag">{m.provider}</span>
                  {m.grounded === true && <span className="tag ok">grounded</span>}
                  {m.grounded === false && <span className="tag warn">low confidence</span>}
                  {m.ms != null && <span className="tag">{(m.ms / 1000).toFixed(1)}s</span>}
                </div>
                {m.sources?.length > 0 && (
                  <div className="sources">
                    {m.sources.map((s) => (
                      <div className="source" key={s.index}>
                        <b>
                          [{s.index}] {s.source}
                        </b>{" "}
                        - {s.snippet}...
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        ))}

        {loading && (
          <div className="msg ai typing">
            <span />
            <span />
            <span />
          </div>
        )}
        <div ref={end} />
      </div>

      <form className="composer" onSubmit={submit}>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask anything..."
          disabled={loading}
        />
        <button className="btn" disabled={loading || !text.trim()}>
          Send
        </button>
      </form>
    </section>
  );
}
