import { useEffect, useState } from "react";
import { api } from "../../services/api";

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const load = () => api.docs().then(setDocs).catch(() => {});
  useEffect(() => { load(); }, []);

  async function upload(e) {
    const file = e.target.files[0];
    if (!file) return;
    setBusy(true); setError("");
    try { await api.uploadDoc(file); await load(); }
    catch (err) { setError(err.message); }
    setBusy(false); e.target.value = "";
  }

  return (
    <section>
      <div className="card">
        <label>Upload a PDF, image or text file<br />
          <input type="file" accept=".pdf,.png,.jpg,.jpeg,.txt" onChange={upload} />
        </label>
        {busy && <p className="muted">Reading document…</p>}
        {error && <p className="err">{error}</p>}
      </div>
      {docs.length === 0 && <p className="muted">No documents yet. Upload one to get a summary.</p>}
      {docs.map((d) => (
        <div className="card" key={d.id}>
          <div className="item"><strong>{d.filename}</strong>
            <button className="btn ghost" onClick={() => api.deleteDoc(d.id).then(load)}>Delete</button></div>
          <p>{d.summary}</p>
        </div>
      ))}
    </section>
  );
}
