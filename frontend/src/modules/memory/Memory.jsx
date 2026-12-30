import { useEffect, useRef, useState } from "react";
import { api } from "../../services/api";

export default function Memory() {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState(null);
  const requestSeq = useRef(0);

  async function load(query = q, showLoading = false) {
    const requestId = ++requestSeq.current;

    if (showLoading) setLoading(true);

    try {
      const data = await api.memories(query);
      if (requestId !== requestSeq.current) return;

      setItems(Array.isArray(data) ? data : []);
      setError("");
    } catch (err) {
      if (requestId === requestSeq.current) {
        setError(err?.message || "Could not load memories.");
      }
    } finally {
      if (requestId === requestSeq.current) setLoading(false);
    }
  }

  useEffect(() => {
    load("", true);

    return () => {
      // Ignore any in-flight response after unmount.
      requestSeq.current += 1;
    };
  }, []);

  async function save() {
    if (busyAction) return;

    const content = text.trim();
    if (!content) {
      setError("Please enter something to remember.");
      return;
    }

    setBusyAction("save");
    setError("");

    try {
      await api.addMemory(content);
      setText("");
      await load(q);
    } catch (err) {
      setError(err?.message || "Could not save the memory.");
    } finally {
      setBusyAction(null);
    }
  }

  async function approve(memory) {
    if (busyAction) return;

    setBusyAction(`approve-${memory.id}`);
    setError("");

    try {
      await api.approveMemory(memory.id);
      await load(q);
    } catch (err) {
      setError(err?.message || "Could not approve the memory.");
    } finally {
      setBusyAction(null);
    }
  }

  async function remove(memory) {
    if (busyAction) return;

    setBusyAction(`delete-${memory.id}`);
    setError("");

    try {
      await api.deleteMemory(memory.id);
      await load(q);
    } catch (err) {
      setError(err?.message || "Could not delete the memory.");
    } finally {
      setBusyAction(null);
    }
  }

  const disabled = busyAction !== null;

  return (
    <section>
      <div className="card row">
        <input
          placeholder="Save a preference or routine"
          value={text}
          maxLength={5000}
          onChange={(e) => setText(e.target.value)}
          aria-label="Memory content"
          disabled={disabled}
        />
        <button type="button" className="btn" onClick={save} disabled={disabled}>
          {busyAction === "save" ? "Saving…" : "Save"}
        </button>
      </div>

      <div className="row" style={{ marginBottom: 12 }}>
        <input
          placeholder="Search memory"
          value={q}
          maxLength={200}
          onChange={(e) => {
            const value = e.target.value;
            setQ(value);
            load(value);
          }}
          aria-label="Search memory"
          disabled={disabled}
        />
      </div>

      {error && (
        <div className="card" role="alert">
          <p className="err" style={{ marginTop: 0 }}>{error}</p>
          <button
            type="button"
            className="btn ghost"
            onClick={() => load(q)}
            disabled={disabled || loading}
          >
            Retry
          </button>
        </div>
      )}

      <div className="card">
        {loading && <p className="muted">Loading memories…</p>}
        {!loading && !error && items.length === 0 && (
          <p className="muted">
            {q.trim()
              ? "No memories match your search."
              : "Nothing saved yet. Say “remember …” in the Assistant, then approve it here."}
          </p>
        )}
        {items.map((m) => (
          <div className="item" key={m.id}>
            <span>
              {m.content}{" "}
              {!m.approved && <span className="tag p3">Needs approval</span>}
            </span>
            <span>
              {!m.approved && (
                <button
                  type="button"
                  className="btn"
                  onClick={() => approve(m)}
                  disabled={disabled}
                >
                  {busyAction === `approve-${m.id}` ? "Approving…" : "Approve"}
                </button>
              )}{" "}
              <button
                type="button"
                className="btn ghost"
                onClick={() => remove(m)}
                disabled={disabled}
              >
                {busyAction === `delete-${m.id}` ? "Forgetting…" : "Forget"}
              </button>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
