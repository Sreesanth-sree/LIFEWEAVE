import { useEffect, useState } from "react";
import { api } from "../../services/api";

export default function Planner() {
  const [tasks, setTasks] = useState([]);
  const [plan, setPlan] = useState(null);
  const [f, setF] = useState({ title: "", deadline: "", priority: 2, duration_min: 30 });
  const load = () => api.tasks().then(setTasks).catch(() => {});
  useEffect(() => { load(); }, []);

  async function add() {
    if (!f.title.trim()) return;
    await api.addTask({ ...f, priority: +f.priority, duration_min: +f.duration_min, deadline: f.deadline || null });
    setF({ title: "", deadline: "", priority: 2, duration_min: 30 });
    load();
  }

  return (
    <section>
      <div className="card row">
        <input placeholder="New task" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
        <input type="datetime-local" value={f.deadline} onChange={(e) => setF({ ...f, deadline: e.target.value })} aria-label="Deadline" />
        <select value={f.priority} onChange={(e) => setF({ ...f, priority: e.target.value })} aria-label="Priority">
          <option value={1}>Low</option><option value={2}>Medium</option><option value={3}>High</option>
        </select>
        <input type="number" min="5" step="5" style={{ width: 80 }} value={f.duration_min} onChange={(e) => setF({ ...f, duration_min: e.target.value })} aria-label="Minutes" />
        <button className="btn" onClick={add}>Add task</button>
      </div>

      <div className="card">
        {tasks.length === 0 && <p className="muted">No tasks yet. Add one above.</p>}
        {tasks.map((t) => (
          <div className="item" key={t.id}>
            <label className={t.done ? "done" : ""}>
              <input type="checkbox" checked={t.done} onChange={() => api.toggleTask(t.id).then(load)} /> {t.title}
              {t.deadline && <span className="muted"> · due {new Date(t.deadline).toLocaleString()}</span>}
            </label>
            <span>
              <span className={`tag ${t.priority === 3 ? "p3" : ""}`}>{["", "Low", "Medium", "High"][t.priority]}</span>{" "}
              <button className="btn ghost" onClick={() => api.deleteTask(t.id).then(load)}>Delete</button>
            </span>
          </div>
        ))}
      </div>

      <button className="btn alt" onClick={() => api.schedule().then(setPlan)}>Generate today’s schedule</button>
      {plan && (
        <div className="card" style={{ marginTop: 12 }}>
          {plan.schedule.length === 0 && <p className="muted">Nothing to schedule.</p>}
          {plan.schedule.map((s) => (
            <div className="item" key={s.id}><span><strong>{s.start}–{s.end}</strong> {s.title}</span></div>
          ))}
          {plan.unscheduled.length > 0 && <p className="muted">Not enough time today for: {plan.unscheduled.map((u) => u.title).join(", ")}</p>}
        </div>
      )}
    </section>
  );
}
