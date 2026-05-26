import { api, setToken } from "./api.js";
import { toast } from "./ui.js";

export function renderAuth(root, mode, onLogin) {
  const isRegister = mode === "register";
  root.className = "auth-shell";
  root.innerHTML = `
    <section class="auth-panel" aria-labelledby="authTitle">
      <div>
        <p class="eyebrow">Database Systems demo</p>
        <h1 id="authTitle">A social app powered by four databases.</h1>
        <p class="muted">
          PostgreSQL owns identities and follows, MongoDB stores posts, Redis handles fast state,
          and Neo4j mirrors the graph for recommendations.
        </p>
      </div>
      <div class="auth-card">
        <div class="segmented" role="tablist">
          <a class="segment ${isRegister ? "" : "active"}" href="#login">Login</a>
          <a class="segment ${isRegister ? "active" : ""}" href="#register">Register</a>
        </div>
        ${isRegister ? registerForm() : loginForm()}
      </div>
    </section>
  `;

  root.querySelector("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.currentTarget.querySelector("button[type='submit']");
    button.disabled = true;
    const payload = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const result = await api(isRegister ? "/auth/register" : "/auth/login", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setToken(result.access_token);
      toast("Signed in");
      await onLogin();
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false;
    }
  });
}

function loginForm() {
  return `
    <form class="form-stack">
      <label>Username<input name="username" autocomplete="username" required /></label>
      <label>Password<input name="password" type="password" autocomplete="current-password" required /></label>
      <button class="primary-button" type="submit">Login</button>
      <p class="hint">Seed accounts use password <strong>password123</strong>.</p>
    </form>
  `;
}

function registerForm() {
  return `
    <form class="form-stack">
      <label>Display name<input name="display_name" autocomplete="name" required /></label>
      <label>Username<input name="username" autocomplete="username" required /></label>
      <label>Email<input name="email" type="email" autocomplete="email" required /></label>
      <label>Password<input name="password" type="password" minlength="8" autocomplete="new-password" required /></label>
      <button class="primary-button" type="submit">Create account</button>
    </form>
  `;
}
