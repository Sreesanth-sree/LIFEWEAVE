import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../../services/api";

export default function Expenses() {
  const [list, setList] = useState([]);
  const [sum, setSum] = useState({ total: 0, by_category: [] });
  const [f, setF] = useState({ title: "", amount: "" });
  const load = () => {
    api.expenses().then(setList).catch(() => {});
    api.summary().then(setSum).catch(() => {});
  };
  useEffect(load, []);

  async function add() {
    if (!f.title.trim() || !f.amount) return;
    await api.addExpense({ title: f.title, amount: +f.amount });
    setF({ title: "", amount: "" });
    load();
  }

  return (
    <section>
      <div className="card row">
        <input placeholder="What did you spend on?" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
        <input type="number" placeholder="₹ Amount" style={{ maxWidth: 120 }} value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value })} />
        <button className="btn" onClick={add}>Add expense</button>
      </div>

      <div className="card">
        <strong>{sum.month} total: ₹{sum.total}</strong>
        {sum.by_category.length > 0 && (
          <div style={{ height: 220, marginTop: 10 }}>
            <ResponsiveContainer>
              <BarChart data={sum.by_category}>
                <XAxis dataKey="category" /><YAxis /><Tooltip />
                <Bar dataKey="amount" fill="#0e7c86" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="card">
        {list.length === 0 && <p className="muted">No expenses yet.</p>}
        {list.map((e) => (
          <div className="item" key={e.id}>
            <span>{e.title} <span className="tag">{e.category}</span> <span className="muted">{e.spent_on}</span></span>
            <span>₹{e.amount} <button className="btn ghost" onClick={() => api.deleteExpense(e.id).then(load)}>Delete</button></span>
          </div>
        ))}
      </div>
    </section>
  );
}
