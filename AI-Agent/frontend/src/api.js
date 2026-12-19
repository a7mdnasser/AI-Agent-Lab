async function handle(res) {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail || detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => fetch("/api/health").then(handle),
  documents: () => fetch("/api/documents").then(handle),
  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return fetch("/api/documents/upload", { method: "POST", body: fd }).then(handle);
  },
  ingestFolder: () => fetch("/api/documents/ingest-folder", { method: "POST" }).then(handle),
  deleteDoc: (name) =>
    fetch(`/api/documents/${encodeURIComponent(name)}`, { method: "DELETE" }).then(handle),
  chat: (body) =>
    fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(handle),
  reset: (id) => fetch(`/api/chat/${id}`, { method: "DELETE" }).then(handle),
};
