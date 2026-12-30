import { useEffect, useState } from "react";
import { api } from "../../services/api";

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);

    api.docs()
      .then((data) => {
        if (!active) return;
        setDocs(Array.isArray(data) ? data : []);
        setError("");
      })
      .catch((err) => {
        if (active) {
          setError(err?.message || "Could not load documents.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  async function upload(e) {
    const input = e.target;
    const file = input.files?.[0];
    if (!file) return;

    setBusy(true);
    setError("");

    try {
      await api.uploadDoc(file);
      const data = await api.docs();
      setDocs(Array.isArray(data) ? data : []);
      setError("");
    } catch (err) {
      setError(err?.message || "Could not upload the document.");
    } finally {
      setBusy(false);
      input.value = "";
    }
  }

  async function remove(id) {
    if (deletingId !== null || busy) return;

    setDeletingId(id);
    setError("");

    try {
      await api.deleteDoc(id);
      setDocs((prev) => prev.filter((doc) => doc.id !== id));
    } catch (err) {
      setError(err?.message || "Could not delete the document.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <section>
      <div className="card">
        <label>Upload a PDF, image or text file<br />
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.txt,.md"
            onChange={upload}
            disabled={busy}
          />
        </label>
        {busy && <p className="muted">Reading document…</p>}
        {error && (
          <div role="alert">
            <p className="err">{error}</p>
            <button
              type="button"
              className="btn ghost"
              onClick={() => setReloadKey((key) => key + 1)}
              disabled={busy || loading}
            >
              Retry
            </button>
          </div>
        )}
      </div>

      {loading && <p className="muted">Loading documents…</p>}
      {!loading && docs.length === 0 && !error && (
        <p className="muted">No documents yet. Upload one to get a summary.</p>
      )}

      {docs.map((d) => (
        <div className="card" key={d.id}>
          <div className="item">
            <strong>{d.filename}</strong>
            <button
              type="button"
              className="btn ghost"
              onClick={() => remove(d.id)}
              disabled={busy || deletingId !== null}
            >
              {deletingId === d.id ? "Deleting…" : "Delete"}
            </button>
          </div>
          <p>{d.summary}</p>
        </div>
      ))}
    </section>
  );
}
