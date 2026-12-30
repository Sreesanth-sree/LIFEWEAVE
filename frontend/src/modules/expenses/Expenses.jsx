import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../../services/api";

const EMPTY_FORM = { title: "", amount: "" };
const EMPTY_SUMMARY = { month: "", total: 0, by_category: [] };

function normalizeSummary(value) {
  if (!value || typeof value !== "object") return EMPTY_SUMMARY;

  return {
    month: typeof value.month === "string" ? value.month : "",
    total: Number.isFinite(Number(value.total)) ? Number(value.total) : 0,
    by_category: Array.isArray(value.by_category) ? value.by_category : [],
  };
}

export default function Expenses() {
  const [list, setList] = useState([]);
  const [sum, setSum] = useState(EMPTY_SUMMARY);
  const [f, setF] = useState(EMPTY_FORM);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);

    Promise.all([api.expenses(), api.summary()])
      .then(([listData, sumData]) => {
        if (!active) return;
        setList(Array.isArray(listData) ? listData : []);
        setSum(normalizeSummary(sumData));
        setError("");
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load expenses.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reloadKey]);

  async function refresh() {
    try {
      const [listData, sumData] = await Promise.all([
        api.expenses(),
        api.summary(),
      ]);
      setList(Array.isArray(listData) ? listData : []);
      setSum(normalizeSummary(sumData));
      setError("");
    } catch (err) {
      setError(err?.message || "Could not refresh expenses.");
    }
  }

  async function add() {
    if (busyAction) return;

    const title = f.title.trim();
    if (!title) {
      setError("Please enter what you spent on.");
      return;
    }

    const amount = Number(f.amount);
    if (!Number.isFinite(amount) || amount <= 0) {
      setError("Amount must be a number greater than 0.");
      return;
    }

    setBusyAction("add");
    setError("");

    try {
      await api.addExpense({ title, amount });
      setF(EMPTY_FORM);
      await refresh();
    } catch (err) {
      setError(err?.message || "Could not add the expense.");
    } finally {
      setBusyAction(null);
    }
  }

  async function remove(expense) {
    if (busyAction) return;

    setBusyAction(`delete-${expense.id}`);
    setError("");

    try {
      await api.deleteExpense(expense.id);
      await refresh();
    } catch (err) {
      setError(err?.message || "Could not delete the expense.");
    } finally {
      setBusyAction(null);
    }
  }

  const disabled = busyAction !== null;

  return (
    <section>
      <div className="card row">
        <input
          placeholder="What did you spend on?"
          value={f.title}
          maxLength={300}
          onChange={(e) => setF({ ...f, title: e.target.value })}
          disabled={disabled}
        />
        <input
          type="number"
          placeholder="₹ Amount"
          min="0.01"
          step="0.01"
          inputMode="decimal"
          style={{ maxWidth: 120 }}
          value={f.amount}
          onChange={(e) => setF({ ...f, amount: e.target.value })}
          disabled={disabled}
        />
        <button type="button" className="btn" onClick={add} disabled={disabled}>
          {busyAction === "add" ? "Adding…" : "Add expense"}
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
        <strong>
          {loading
            ? "Loading expenses…"
            : `${sum.month || "This month's"} total: ₹${sum.total}`}
        </strong>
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
        {!loading && !error && list.length === 0 && (
          <p className="muted">No expenses yet.</p>
        )}
        {list.map((e) => (
          <div className="item" key={e.id}>
            <span>
              {e.title} <span className="tag">{e.category}</span>{" "}
              <span className="muted">{e.spent_on}</span>
            </span>
            <span>
              ₹{e.amount}{" "}
              <button
                type="button"
                className="btn ghost"
                onClick={() => remove(e)}
                disabled={disabled}
              >
                {busyAction === `delete-${e.id}` ? "Deleting…" : "Delete"}
              </button>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
