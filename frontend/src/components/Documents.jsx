import { useRef, useState } from "react";

export default function Documents({ docs, busy, note, onUpload, onIngest, onDelete, compact }) {
  const input = useRef(null);
  const [over, setOver] = useState(false);

  const pick = (files) => files && [...files].forEach(onUpload);

  return (
    <section className="docs glass">
      <div className="card-title">
        Knowledge base <small>{docs.length} files</small>
      </div>

      {!compact && (
        <div
          className={`drop ${over ? "over" : ""}`}
          onClick={() => input.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            pick(e.dataTransfer.files);
          }}
        >
          {busy ? "Indexing..." : "Drop PDF / TXT / MD here or click to upload"}
        </div>
      )}
      <input
        ref={input}
        type="file"
        accept=".pdf,.txt,.md"
        multiple
        hidden
        onChange={(e) => {
          pick(e.target.files);
          e.target.value = "";
        }}
      />
      {note && <div className="note">{note}</div>}

      {docs.length === 0 && <div className="empty" style={{ padding: 16 }}>No documents indexed yet.</div>}
      {docs.map((d) => (
        <div className="doc-item" key={d.name}>
          <div>
            <b>{d.name}</b>
            <small>{d.chunks} chunks</small>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span className="ring">{d.chunks}</span>
            {!compact && (
              <button className="x" title="Remove" onClick={() => onDelete(d.name)}>
                x
              </button>
            )}
          </div>
        </div>
      ))}

      <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
        <button className="btn" onClick={() => input.current?.click()} disabled={busy}>
          Upload file
        </button>
        <button className="btn ghost" onClick={onIngest} disabled={busy}>
          Index local folder
        </button>
      </div>
    </section>
  );
}
