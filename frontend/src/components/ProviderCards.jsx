export default function ProviderCards({ health }) {
  const ollama = health?.ollama_model || "qwen2.5:3b";
  return (
    <div className="stack">
      <div className="pcard selected">
        <small>Local LLM - Ollama</small>
        <div className="big">{ollama}</div>
        <div className="row">
          <span>embeddings: {health?.embedding_model || "nomic-embed-text"}</span>
          <span className="badge">ACTIVE</span>
        </div>
      </div>
    </div>
  );
}
