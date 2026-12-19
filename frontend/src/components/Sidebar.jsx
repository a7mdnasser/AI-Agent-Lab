const icons = {
  dashboard: <path d="M3 3h7v7H3zM14 3h7v4h-7zM14 10h7v11h-7zM3 13h7v8H3z" fill="currentColor" />,
  documents: <path d="M6 2h9l5 5v15H6zM14 2v6h6" fill="none" stroke="currentColor" strokeWidth="2" />,
  trace: <path d="M4 6h4M4 12h8M4 18h12M18 4l3 2-3 2" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />,
  settings: <path d="M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />,
};

const ITEMS = [
  ["dashboard", "Dashboard"],
  ["documents", "Documents"],
  ["trace", "Agent Trace"],
  ["settings", "Settings"],
];

export default function Sidebar({ view, setView }) {
  return (
    <aside className="sidebar glass">
      <div className="logo">
        <i className="sq" />
        <i className="ci" />
        <i className="tr" />
      </div>
      <nav className="nav">
        {ITEMS.map(([id, label]) => (
          <button key={id} className={view === id ? "active" : ""} onClick={() => setView(id)}>
            <svg viewBox="0 0 24 24">{icons[id]}</svg>
            {label}
          </button>
        ))}
      </nav>
      <div className="promo">
        <span className="blob b2" />
        <span className="blob" />
        Running locally with Ollama. Your prompts stay on your machine.
      </div>
    </aside>
  );
}
