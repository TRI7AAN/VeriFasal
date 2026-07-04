// Simple wrapper around fetch to automatically attach the Auth token

const API_BASE = ""; // Relative paths — Vite proxy forwards to backend in dev

export async function apiClient(endpoint, { body, method, headers } = {}) {
  const token = localStorage.getItem("verifasal_token");

  const defaultHeaders = {};
  if (token) {
    defaultHeaders["Authorization"] = `Bearer ${token}`;
  }
  if (body && !(body instanceof FormData)) {
    defaultHeaders["Content-Type"] = "application/json";
  }

  const config = {
    method: method ? method : (body ? "POST" : "GET"),
    headers: {
      ...defaultHeaders,
      ...headers,
    },
  };

  if (body) {
    config.body = body instanceof FormData ? body : JSON.stringify(body);
  }

  let data;
  try {
    const response = await fetch(`${API_BASE}${endpoint}`, config);
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: response.statusText }));
      throw new Error(err.detail || `HTTP ${response.status}`);
    }
    data = await response.json();
    return { data, response };
  } catch (err) {
    return Promise.reject(err.message ? err.message : data);
  }
}
