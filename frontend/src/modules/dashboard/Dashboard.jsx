import { useEffect, useState } from "react";
import { api } from "../../services/api";

export default function Dashboard({ onNavigate }) {
  const [data, setData] = useState({
    tasks: [],
    documents: [],
    memories: [],
    expenses: [],
    schedule: [],
  });

  const [expenseSummary, setExpenseSummary] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retryKey, setRetryKey] = useState(0);

  const getList = (result) => {
    if (Array.isArray(result)) return result;
    if (Array.isArray(result?.items)) return result.items;
    if (Array.isArray(result?.tasks)) return result.tasks;
    if (Array.isArray(result?.documents)) return result.documents;
    if (Array.isArray(result?.memories)) return result.memories;
    if (Array.isArray(result?.expenses)) return result.expenses;
    return [];
  };

  useEffect(() => {
    let active = true;
    let initialLoad = true;

    async function loadDashboard() {
      try {
        const [tasks, documents, memories, expenses, schedule, summary] =
          await Promise.all([
            api.tasks(),
            api.docs(),
            api.memories(),
            api.expenses(),
            api.schedule(),
            api.summary(),
          ]);

        if (!active) return;

        setData({
          tasks: getList(tasks),
          documents: getList(documents),
          memories: getList(memories),
          expenses: getList(expenses),
          schedule: getList(schedule?.schedule),
        });

        setExpenseSummary(summary?.by_category || []);
        setError("");
      } catch (err) {
        if (active) {
          setError(
            err?.message || "Could not load dashboard data. Please try again."
          );
        }
      } finally {
        if (active && initialLoad) {
          initialLoad = false;
          setLoading(false);
        }
      }
    }

    setLoading(true);
    loadDashboard();

    const interval = setInterval(loadDashboard, 10000);

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [retryKey]);

  // Use the browser's local calendar date for day comparisons. Task deadlines
  // are returned as UTC ISO timestamps, so compare them in local time instead
  // of matching the UTC string prefix.
  const localDateKey = (value) => {
    if (!value) return "";

    if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return value;
    }

    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return "";

    const month = String(parsed.getMonth() + 1).padStart(2, "0");
    const day = String(parsed.getDate()).padStart(2, "0");
    return `${parsed.getFullYear()}-${month}-${day}`;
  };

  const formatActivityDate = (value) => {
    if (!value) return "Date unavailable";

    const parsed =
      typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)
        ? new Date(
            Number(value.slice(0, 4)),
            Number(value.slice(5, 7)) - 1,
            Number(value.slice(8, 10))
          )
        : new Date(value);

    return Number.isNaN(parsed.getTime())
      ? "Date unavailable"
      : parsed.toLocaleDateString();
  };

  const today = localDateKey(new Date());

  const todayTasks = data.tasks.filter(
    (task) =>
      localDateKey(task.deadline || task.due_date || task.date) === today
  );

  const monthlyExpenses = data.expenses
    .filter((expense) =>
      String(expense.spent_on || "").startsWith(today.slice(0, 7))
    )
    .reduce((total, expense) => total + Number(expense.amount || 0), 0);

  const completedTasks = data.tasks.filter(
    (task) => task.done === true
  ).length;

  const pendingTasks = data.tasks.length - completedTasks;

  const completionPercentage =
    data.tasks.length > 0
      ? Math.round((completedTasks / data.tasks.length) * 100)
      : 0;

  const cards = [
    { title: "Total Tasks", value: data.tasks.length, icon: "▦" },
    { title: "Documents", value: data.documents.length, icon: "▤" },
    { title: "Saved Memories", value: data.memories.length, icon: "◈" },
    { title: "Monthly Expenses", value: `₹${monthlyExpenses}`, icon: "₹" },
  ];

  const activities = [
    ...data.tasks.map((item) => ({
      type: "Task",
      title: item.title || "Task added",
      date: item.created_at || item.deadline,
      icon: "▦",
    })),

    ...data.documents.map((item) => ({
      type: "Document",
      title: item.filename || "Document uploaded",
      date: item.created_at || item.uploaded_at,
      icon: "▤",
    })),

    ...data.memories.map((item) => ({
      type: "Memory",
      title: item.content || "Memory saved",
      date: item.created_at,
      icon: "◈",
    })),

    ...data.expenses.map((item) => ({
      type: "Expense",
      title: `${item.title || "Expense"} — ₹${item.amount}`,
      date: item.spent_on || item.created_at,
      icon: "₹",
    })),
  ];

  const recentActivities = activities
    .sort((a, b) => new Date(b.date || 0) - new Date(a.date || 0))
    .slice(0, 8);

  if (loading) return <p>Loading dashboard...</p>;

  return (
    <div className="dashboard">
      {error && (
        <div className="card" role="alert">
          <p className="err" style={{ marginTop: 0 }}>{error}</p>
          <button
            type="button"
            className="btn"
            onClick={() => setRetryKey((key) => key + 1)}
          >
            Retry
          </button>
        </div>
      )}

      {/* QUICK ACTIONS */}
      <section className="dashboard-section">
        <h3>Quick Actions</h3>

        <div className="quick-actions">
          <button onClick={() => onNavigate("planner")}>
            + Add Task
          </button>

          <button onClick={() => onNavigate("documents")}>
            + Upload Document
          </button>

          <button onClick={() => onNavigate("memory")}>
            + Save Memory
          </button>

          <button onClick={() => onNavigate("expenses")}>
            + Add Expense
          </button>
        </div>
      </section>

      {/* SUMMARY CARDS */}
      <div className="dashboard-grid">
        {cards.map((card) => (
          <div className="dashboard-card" key={card.title}>
            <span>{card.icon}</span>
            <p>{card.title}</p>
            <h2>{card.value}</h2>
          </div>
        ))}
      </div>

      {/* TODAY'S OVERVIEW */}
      <section className="dashboard-section">
        <h3>Today's Overview</h3>
        <p>Tasks scheduled today: {todayTasks.length}</p>
        <p>Schedule entries: {data.schedule.length}</p>
      </section>

      {/* TASK COMPLETION */}
      <section className="dashboard-section">
        <h3>Task Completion Summary</h3>

        <div className="task-summary">
          <div>
            <h2>{completedTasks}</h2>
            <p>Completed</p>
          </div>

          <div>
            <h2>{pendingTasks}</h2>
            <p>Pending</p>
          </div>

          <div>
            <h2>{completionPercentage}%</h2>
            <p>Completion</p>
          </div>
        </div>
      </section>

      {/* EXPENSE INSIGHTS */}
      <section className="dashboard-section">
        <h3>Expense Insights</h3>

        {expenseSummary.length === 0 ? (
          <p>No expenses recorded this month.</p>
        ) : (
          expenseSummary.map((item) => (
            <div className="expense-item" key={item.category}>
              <span>{item.category}</span>
              <strong>₹{item.amount}</strong>
            </div>
          ))
        )}
      </section>

      {/* RECENT ACTIVITIES */}
      <section className="dashboard-section">
        <h3>Recent Activities</h3>

        {recentActivities.length === 0 ? (
          <p>No recent activities yet.</p>
        ) : (
          recentActivities.map((activity, index) => (
            <div className="activity-item" key={`${activity.type}-${index}`}>
              <span>{activity.icon}</span>

              <div>
                <strong>{activity.title}</strong>
                <p>{activity.type}</p>
              </div>

              <small>{formatActivityDate(activity.date)}</small>
            </div>
          ))
        )}
      </section>

      {/* WELCOME */}
      <section className="dashboard-section">
        <h3>Welcome to LIFEWEAVE</h3>
        <p>Your personal intelligence workspace is ready.</p>
        <p>
          Manage your tasks, documents, memories and expenses in one place.
        </p>
      </section>

    </div>
  );
}