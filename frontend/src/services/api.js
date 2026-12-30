/**
 * API origin configuration (see frontend/.env.example):
 * - `VITE_API_URL` set            -> use that backend origin
 * - `VITE_API_URL=""`             -> same origin (Vite dev proxy / nginx proxy)
 * - `VITE_API_URL` not set at all -> Vite dev uses the proxy; production
 *                                    builds fall back to the Render backend.
 */
const ENV_API_URL = import.meta.env.VITE_API_URL;

const API_ORIGIN = (
  ENV_API_URL !== undefined
    ? ENV_API_URL
    : import.meta.env.DEV
      ? ""
      : "https://lifeweave.onrender.com"
)
  .trim()
  .replace(/\/+$/, "");

const BASE = `${API_ORIGIN}/api`;

const TOKEN_KEY = "lifeweave_token";
const USER_KEY = "lifeweave_user";

export const authStorage = {
  getToken: () => localStorage.getItem(TOKEN_KEY),

  getUser: () => {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY));
    } catch {
      return null;
    }
  },

  save: (data) => {
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
  },

  clear: () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
};

async function req(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = authStorage.getToken();

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let res;

  try {
    res = await fetch(BASE + path, { ...options, headers });
  } catch {
    const error = new Error(
      "Cannot reach the LIFEWEAVE server. Check your connection or try again in a moment."
    );
    error.status = 0;
    throw error;
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));

    if (res.status === 401 && token && !path.startsWith("/auth/")) {
      authStorage.clear();
      window.dispatchEvent(new Event("lifeweave:unauthorized"));
    }

    const message = Array.isArray(err.detail)
      ? err.detail.map((item) => item.msg).join(", ")
      : typeof err.detail === "string"
        ? err.detail
        : `Request failed (${res.status})`;

    const error = new Error(message);
    error.status = res.status;
    throw error;
  }

  if (res.status === 204) return null;

  return res.json();
}

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  // Authentication
  register: (data) => req("/auth/register", json("POST", data)),
  login: (data) => req("/auth/login", json("POST", data)),
  me: () => req("/auth/me"),

  // Assistant
  chat: (message, language) =>
    req("/assistant/chat", json("POST", { message, language })),

  // Documents
  uploadDoc: (file) => {
    const form = new FormData();
    form.append("file", file);
    return req("/documents/upload", { method: "POST", body: form });
  },
  docs: () => req("/documents"),
  deleteDoc: (id) => req(`/documents/${id}`, { method: "DELETE" }),

  // Planner
  tasks: () => req("/planner/tasks"),
  addTask: (task) => req("/planner/tasks", json("POST", task)),
  toggleTask: (id) => req(`/planner/tasks/${id}/toggle`, { method: "PATCH" }),
  deleteTask: (id) => req(`/planner/tasks/${id}`, { method: "DELETE" }),
  schedule: () => req("/planner/schedule"),

  // Memory
  memories: (q = "") => req(`/memory?q=${encodeURIComponent(q)}`),
  addMemory: (content) => req("/memory", json("POST", { content })),
  approveMemory: (id) => req(`/memory/${id}/approve`, { method: "PATCH" }),
  deleteMemory: (id) => req(`/memory/${id}`, { method: "DELETE" }),

  // Expenses
  expenses: () => req("/expenses"),
  addExpense: (expense) => req("/expenses", json("POST", expense)),
  deleteExpense: (id) => req(`/expenses/${id}`, { method: "DELETE" }),
  summary: () => req("/expenses/summary"),
};
