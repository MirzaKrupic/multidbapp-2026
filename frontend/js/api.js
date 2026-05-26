const TOKEN_KEY = "polyglot_social_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function requireToken() {
  const token = getToken();
  if (!token) {
    throw new Error("Please log in before continuing.");
  }
  return token;
}

export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`/api${path}`, { ...options, headers });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      clearToken();
      throw new Error(data.detail || "Please log in before continuing.");
    }
    throw new Error(data.detail || "Request failed");
  }
  return data;
}
