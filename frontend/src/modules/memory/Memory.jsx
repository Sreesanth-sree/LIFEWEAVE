import { useEffect, useState } from "react";
import { api } from "../../services/api";

export default function Memory() {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const [text, setText] = useState("");
  const load = (query = q) => api.memories(query).then(setItems).catch(() => {});
  useEffect(() => { load(""); }, []);

  return (
    <section>
      <div className="card row">
        <input placeholder="Save a preference or routine" value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn" onClick={async () => { if (text.trim()) { await api.addMemory(text); setText(""); load(); } }}>Save</button>
      </div>
      <div className="row" style={{ marginBottom: 12 }}>
        <input placeholder="Search memory" value={q} onChange={(e) => { setQ(e.target.value); load(e.target.value); }} />
      </div>
      <div className="card">
        {items.length === 0 && <p className="muted">Nothing saved yet. Say “remember …” in the Assistant, then approve it here.</p>}
        {items.map((m) => (
          <div className="item" key={m.id}>
            <span>{m.content} {!m.approved && <span className="tag p3">Needs approval</span>}</span>
            <span>
              {!m.approved && <button className="btn" onClick={() => api.approveMemory(m.id).then(() => load())}>Approve</button>}{" "}
              <button className="btn ghost" onClick={() => api.deleteMemory(m.id).then(() => load())}>Forget</button>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
