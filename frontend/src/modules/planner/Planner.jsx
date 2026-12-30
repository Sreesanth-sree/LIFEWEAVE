import { useEffect, useState } from "react";
import { api } from "../../services/api";

const EMPTY_FORM = { title: "", deadline: "", priority: 2, duration_min: 30 };

export default function Planner() {
  const [tasks, setTasks] = useState([]);
  const [plan, setPlan] = useState(null);
  const [f, setF] = useState(EMPTY_FORM);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);

    api.tasks()
      .then((data) => {
        if (!active) return;
        setTasks(Array.isArray(data) ? data : []);
        setError("");
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load tasks.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  async function refreshTasks() {
    try {
      const data = await api.tasks();
      setTasks(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err?.message || "Could not refresh tasks.");
    }
  }

  async function add() {
    if (busyAction) return;

    const title = f.title.trim();
    if (!title) {
      setError("Please enter a task title.");
      return;
    }

    const priority = Number(f.priority);
    const duration = Number(f.duration_min);
    if (![1, 2, 3].includes(priority)) {
      setError("Please choose a valid priority.");
      return;
    }
    if (!Number.isInteger(duration) || duration <= 0 || duration > 1440) {
      setError("Duration must be a whole number between 1 and 1440 minutes.");
      return;
    }

    let deadline = null;
    if (f.deadline) {
      const parsed = new Date(f.deadline);
      if (Number.isNaN(parsed.getTime())) {
        setError("Please enter a valid deadline.");
        return;
      }
      // Send UTC so the backend stores a consistent timestamp regardless of
      // the user's timezone.
      deadline = parsed.toISOString();
    }

    setBusyAction("add");
    setError("");

    try {
      await api.addTask({ title, deadline, priority, duration_min: duration });
      setF(EMPTY_FORM);
      await refreshTasks();
    } catch (err) {
      setError(err?.message || "Could not add the task.");
    } finally {
      setBusyAction(null);
    }
  }

  async function toggle(task) {
    if (busyAction) return;

    setBusyAction(`toggle-${task.id}`);
    setError("");

    try {
      await api.toggleTask(task.id);
      await refreshTasks();
    } catch (err) {
      setError(err?.message || "Could not update the task.");
    } finally {
      setBusyAction(null);
    }
  }

  async function remove(task) {
    if (busyAction) return;

    setBusyAction(`delete-${task.id}`);
    setError("");

    try {
      await api.deleteTask(task.id);
      await refreshTasks();
    } catch (err) {
      setError(err?.message || "Could not delete the task.");
    } finally {
      setBusyAction(null);
    }
  }

  async function generatePlan() {
    if (busyAction) return;

    setBusyAction("schedule");
    setError("");

    try {
      const data = await api.schedule();
      setPlan({
        schedule: Array.isArray(data?.schedule) ? data.schedule : [],
        unscheduled: Array.isArray(data?.unscheduled) ? data.unscheduled : [],
      });
    } catch (err) {
      setError(err?.message || "Could not generate the schedule.");
    } finally {
      setBusyAction(null);
    }
  }

  const disabled = busyAction !== null;

  return (
    <section>
      <div className="card row">
        <input
          placeholder="New task"
          value={f.title}
          maxLength={300}
          onChange={(e) => setF({ ...f, title: e.target.value })}
          disabled={disabled}
        />
        <input
          type="datetime-local"
          value={f.deadline}
          onChange={(e) => setF({ ...f, deadline: e.target.value })}
          aria-label="Deadline"
          disabled={disabled}
        />
        <select
          value={f.priority}
          onChange={(e) => setF({ ...f, priority: e.target.value })}
          aria-label="Priority"
          disabled={disabled}
        >
          <option value={1}>Low</option><option value={2}>Medium</option><option value={3}>High</option>
        </select>
        <input
          type="number"
          min="5"
          max="1440"
          step="5"
          style={{ width: 80 }}
          value={f.duration_min}
          onChange={(e) => setF({ ...f, duration_min: e.target.value })}
          aria-label="Minutes"
          disabled={disabled}
        />
        <button type="button" className="btn" onClick={add} disabled={disabled}>
          {busyAction === "add" ? "Adding…" : "Add task"}
        </button>
      </div>

      {error && (
        <div className="card" role="alert">
          <p className="err" style={{ marginTop: 0 }}>{error}</p>
          <button
            type="button"
            className="btn ghost"
            onClick={() => setReloadKey((key) => key + 1)}
            disabled={disabled || loading}
          >
            Retry
          </button>
        </div>
      )}

      <div className="card">
        {loading && <p className="muted">Loading tasks…</p>}
        {!loading && tasks.length === 0 && (
          <p className="muted">No tasks yet. Add one above.</p>
        )}
        {tasks.map((t) => (
          <div className="item" key={t.id}>
            <label className={t.done ? "done" : ""}>
              <input
                type="checkbox"
                checked={t.done}
                onChange={() => toggle(t)}
                disabled={disabled}
              /> {t.title}
              {t.deadline && (
                <span className="muted"> · due {new Date(t.deadline).toLocaleString()}</span>
              )}
            </label>
            <span>
              <span className={`tag ${t.priority === 3 ? "p3" : ""}`}>
                {["", "Low", "Medium", "High"][t.priority]}
              </span>{" "}
              <button
                type="button"
                className="btn ghost"
                onClick={() => remove(t)}
                disabled={disabled}
              >
                {busyAction === `delete-${t.id}` ? "Deleting…" : "Delete"}
              </button>
            </span>
          </div>
        ))}
      </div>

      <button
        type="button"
        className="btn alt"
        onClick={generatePlan}
        disabled={disabled}
      >
        {busyAction === "schedule" ? "Planning…" : "Generate today’s schedule"}
      </button>

      {plan && (
        <div className="card" style={{ marginTop: 12 }}>
          {plan.schedule.length === 0 && <p className="muted">Nothing to schedule.</p>}
          {plan.schedule.map((s) => (
            <div className="item" key={s.id}>
              <span><strong>{s.start}–{s.end}</strong> {s.title}</span>
            </div>
          ))}
          {plan.unscheduled.length > 0 && (
            <p className="muted">
              Not enough time today for: {plan.unscheduled.map((u) => u.title).join(", ")}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
