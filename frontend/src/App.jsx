import { lazy, Suspense, useEffect, useState } from "react";
import { api, authStorage } from "./services/api.js";

import Dashboard from "./modules/dashboard/Dashboard.jsx";
import Assistant from "./modules/assistant/Assistant.jsx";
import Documents from "./modules/documents/Documents.jsx";
import Planner from "./modules/planner/Planner.jsx";
import Memory from "./modules/memory/Memory.jsx";

// Charts pull in a large dependency; load them only when the tab is opened.
const Expenses = lazy(() => import("./modules/expenses/Expenses.jsx"));

const TABS = [
  { id: "dashboard", label: "Dashboard", icon: "⌂", component: Dashboard },
  { id: "assistant", label: "AI Assistant", icon: "✦", component: Assistant },
  { id: "documents", label: "Documents", icon: "▤", component: Documents },
  { id: "planner", label: "Planner", icon: "▦", component: Planner },
  { id: "memory", label: "Memory", icon: "◈", component: Memory },
  { id: "expenses", label: "Expenses", icon: "₹", component: Expenses },
];

function AuthScreen({ onSuccess }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const data =
        mode === "login"
          ? await api.login({ email, password })
          : await api.register({ name, email, password });

      authStorage.save(data);
      onSuccess(data.user);
    } catch (err) {
      setError(
        typeof err === "string"
          ? err
          : err?.message || "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={styles.authPage}>
      <form style={styles.authCard} onSubmit={handleSubmit}>
        <div style={styles.logo}>LIFEWEAVE</div>
        <p style={styles.subtitle}>Your personal intelligence workspace.</p>

        <h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2>
        <p style={styles.muted}>
          {mode === "login"
            ? "Sign in to continue to your workspace."
            : "Start organizing your everyday life."}
        </p>

        {mode === "register" && (
          <input
            style={styles.input}
            type="text"
            placeholder="Full name"
            autoComplete="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            minLength={2}
            maxLength={100}
            required
          />
        )}

        <input
          style={styles.input}
          type="email"
          placeholder="Email address"
          autoComplete="email"
          autoCapitalize="none"
          spellCheck={false}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />

        <input
          style={styles.input}
          type="password"
          placeholder="Password"
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={mode === "register" ? 8 : undefined}
          maxLength={128}
          required
        />

        {error && (
          <div style={styles.error} role="alert">
            {error}
          </div>
        )}

        <button
          type="submit"
          style={styles.primaryButton}
          disabled={loading}
        >
          {loading
            ? "Please wait..."
            : mode === "login"
              ? "Sign In"
              : "Create Account"}
        </button>

        <p style={styles.switchText}>
          {mode === "login"
            ? "Don't have an account?"
            : "Already have an account?"}

          <button
            type="button"
            style={styles.linkButton}
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
            }}
          >
            {mode === "login" ? "Create account" : "Sign in"}
          </button>
        </p>

        <small style={styles.footer}>LIFEWEAVE v1.0</small>
      </form>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [sessionError, setSessionError] = useState("");
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    let active = true;

    async function verifySession() {
      const token = authStorage.getToken();

      if (!token) {
        if (active) {
          setSessionError("");
          setChecking(false);
        }
        return;
      }

      if (active) {
        setChecking(true);
        setSessionError("");
      }

      try {
        const currentUser = await api.me();

        if (active) setUser(currentUser);
      } catch (err) {
        if (err?.status === 401) {
          authStorage.clear();

          if (active) setUser(null);
        } else if (active) {
          // Transient network errors (e.g. cold start on Render) must not
          // destroy a valid session; show a retry screen instead.
          setSessionError(
            err?.message ||
              "Unable to reach the LIFEWEAVE server. Please try again."
          );
        }
      } finally {
        if (active) setChecking(false);
      }
    }

    verifySession();

    const handleUnauthorized = () => {
      authStorage.clear();
      setUser(null);
    };

    window.addEventListener("lifeweave:unauthorized", handleUnauthorized);

    return () => {
      active = false;
      window.removeEventListener(
        "lifeweave:unauthorized",
        handleUnauthorized
      );
    };
  }, [retryKey]);

  function handleLogout() {
    authStorage.clear();
    setUser(null);
    setTab("dashboard");
  }

  if (checking) {
    return (
      <div style={styles.loading}>
        <h2>LIFEWEAVE</h2>
        <p>Checking your session...</p>
      </div>
    );
  }

  if (!user && sessionError) {
    return (
      <div style={styles.loading}>
        <h2>LIFEWEAVE</h2>
        <p style={styles.sessionErrorText} role="alert">
          {sessionError}
        </p>
        <div style={styles.sessionErrorActions}>
          <button
            type="button"
            style={styles.retryButton}
            onClick={() => setRetryKey((key) => key + 1)}
          >
            Try again
          </button>
          <button
            type="button"
            style={styles.secondaryButton}
            onClick={() => {
              authStorage.clear();
              setSessionError("");
              setUser(null);
            }}
          >
            Sign in instead
          </button>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <AuthScreen
        onSuccess={(loggedInUser) => setUser(loggedInUser)}
      />
    );
  }

  const current = TABS.find((item) => item.id === tab) || TABS[0];
  const Active = current.component;

  return (
    <div className="shell">
      <header>
        <div>
          <h1>LIFEWEAVE</h1>
          <p>Your personal intelligence workspace.</p>
        </div>

        <div style={styles.headerRight}>
          <span className="tag">✦ Personal Workspace</span>
          <span style={styles.userName}>{user.name}</span>
          <button style={styles.logoutButton} onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <h3>WORKSPACE</h3>

          {TABS.map((item) => (
            <button
              key={item.id}
              className={tab === item.id ? "nav-active" : "nav-item"}
              onClick={() => setTab(item.id)}
            >
              <span>{item.icon}</span>
              {item.label}
            </button>
          ))}

          <div className="sidebar-bottom">
            <p>One place for your day.</p>
            <small>LIFEWEAVE v1.0</small>
          </div>
        </aside>

        <main className="content">
          <div className="page-heading">
            <div>
              <h2>{current.label}</h2>
              <p>Manage your everyday activities in one place.</p>
            </div>
          </div>

          <Suspense fallback={<p className="muted">Loading…</p>}>
            <Active onNavigate={setTab} />
          </Suspense>
        </main>
      </div>
    </div>
  );
}

const styles = {
  authPage: {
    minHeight: "100vh",
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    padding: "20px",
    background: "#f4f6fb",
    fontFamily: "Arial, sans-serif",
  },

  authCard: {
    width: "100%",
    maxWidth: "420px",
    padding: "38px",
    borderRadius: "18px",
    background: "#ffffff",
    boxShadow: "0 12px 45px rgba(0,0,0,0.08)",
    boxSizing: "border-box",
  },

  logo: {
    fontSize: "27px",
    fontWeight: "800",
    letterSpacing: "2px",
    color: "#5146d8",
  },

  subtitle: {
    color: "#777",
    fontSize: "13px",
    marginBottom: "30px",
  },

  muted: {
    color: "#777",
    fontSize: "14px",
    marginBottom: "25px",
  },

  input: {
    width: "100%",
    padding: "13px",
    marginBottom: "15px",
    border: "1px solid #ddd",
    borderRadius: "9px",
    fontSize: "14px",
    boxSizing: "border-box",
  },

  primaryButton: {
    width: "100%",
    padding: "14px",
    border: "none",
    borderRadius: "9px",
    background: "#5146d8",
    color: "white",
    fontSize: "15px",
    fontWeight: "bold",
    cursor: "pointer",
  },

  error: {
    color: "#c62828",
    background: "#ffebee",
    padding: "10px",
    borderRadius: "7px",
    marginBottom: "15px",
    fontSize: "13px",
  },

  switchText: {
    textAlign: "center",
    fontSize: "13px",
    color: "#666",
    marginTop: "24px",
  },

  linkButton: {
    border: "none",
    background: "none",
    color: "#5146d8",
    fontWeight: "bold",
    cursor: "pointer",
    marginLeft: "5px",
  },

  footer: {
    display: "block",
    textAlign: "center",
    color: "#999",
    marginTop: "25px",
  },

  loading: {
    minHeight: "100vh",
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
    alignItems: "center",
    fontFamily: "Arial, sans-serif",
  },

  headerRight: {
    display: "flex",
    alignItems: "center",
    gap: "15px",
    flexWrap: "wrap",
  },

  userName: {
    fontWeight: "600",
    fontSize: "14px",
  },

  logoutButton: {
    padding: "9px 15px",
    border: "none",
    borderRadius: "7px",
    background: "#5146d8",
    color: "white",
    cursor: "pointer",
  },

  sessionErrorText: {
    maxWidth: "420px",
    textAlign: "center",
    color: "#b3261e",
    margin: "10px 0 20px",
    padding: "0 20px",
  },

  sessionErrorActions: {
    display: "flex",
    gap: "10px",
    flexWrap: "wrap",
    justifyContent: "center",
  },

  retryButton: {
    padding: "10px 18px",
    border: "none",
    borderRadius: "7px",
    background: "#5146d8",
    color: "white",
    fontWeight: "bold",
    cursor: "pointer",
  },

  secondaryButton: {
    padding: "10px 18px",
    border: "1px solid #ddd",
    borderRadius: "7px",
    background: "white",
    color: "#444",
    cursor: "pointer",
  },
};