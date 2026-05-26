import { api, clearToken, getToken } from "./api.js";
import { renderAuth } from "./auth.js";
import { renderComposeView, renderFeedView, renderPosts } from "./feed.js";
import { renderSuggestionsView } from "./sidebar.js";
import { initials, skeleton, toast } from "./ui.js";

const root = document.documentElement;
const appRoot = document.querySelector("#appRoot");
const logoutButton = document.querySelector("#logoutButton");
const authedLinks = document.querySelectorAll(".authed");
let currentUser = null;

const storedTheme = localStorage.getItem("polyglot_theme");
if (storedTheme) root.dataset.theme = storedTheme;

document.querySelector("#themeToggle").addEventListener("click", () => {
  const next = root.dataset.theme === "dark" ? "light" : "dark";
  root.dataset.theme = next;
  localStorage.setItem("polyglot_theme", next);
});

logoutButton.addEventListener("click", () => {
  clearToken();
  currentUser = null;
  location.hash = "#login";
  render();
});

window.addEventListener("hashchange", render);

render();

async function render() {
  const route = normalizedRoute();
  setNavState(Boolean(getToken()), route);

  if (!getToken() && !["login", "register"].includes(route)) {
    location.hash = "#login";
    return;
  }

  try {
    if (route === "register" || route === "login") {
      renderAuth(appRoot, route, async () => {
        await ensureCurrentUser();
        location.hash = "#feed";
        render();
      });
      return;
    }

    await ensureCurrentUser();
    setNavState(true, route);
    if (route === "compose") {
      renderComposeView(appRoot);
    } else if (route === "profile") {
      await renderProfileView();
    } else if (route === "suggestions") {
      renderSuggestionsView(appRoot);
    } else if (route === "recent") {
      renderFeedView(appRoot, "recent");
    } else {
      renderFeedView(appRoot, "feed");
    }
  } catch (error) {
    toast(error.message);
    clearToken();
    currentUser = null;
    location.hash = "#login";
  }
}

function normalizedRoute() {
  const route = location.hash.replace("#", "").trim();
  return route || (getToken() ? "feed" : "login");
}

async function ensureCurrentUser() {
  if (!currentUser) {
    currentUser = await api("/auth/me");
  }
  return currentUser;
}

function setNavState(isAuthed, route) {
  logoutButton.hidden = !isAuthed;
  authedLinks.forEach((link) => {
    link.hidden = !isAuthed;
    link.classList.toggle("active", link.getAttribute("href") === `#${route}`);
  });
}

async function renderProfileView() {
  appRoot.className = "app-shell";
  appRoot.innerHTML = `
    <section class="content-column">
      <section class="profile-header" id="profileHeader"></section>
      <section class="panel">
        <h2>Your posts</h2>
        <div id="profilePosts" class="feed"></div>
      </section>
    </section>
    <aside class="sidebar">
      <section class="panel">
        <h2>Account</h2>
        <p class="muted">Identity and follows are stored in PostgreSQL.</p>
      </section>
    </aside>
  `;
  document.querySelector("#profileHeader").innerHTML = `
    <span class="avatar">${initials(currentUser.display_name)}</span>
    <div class="profile-copy">
      <h1>${escapeHtml(currentUser.display_name)}</h1>
      <p class="muted">@${escapeHtml(currentUser.username)} · ${escapeHtml(currentUser.bio || "No bio yet.")}</p>
    </div>
  `;
  const postsTarget = document.querySelector("#profilePosts");
  skeleton(postsTarget, 2);
  try {
    const posts = await api(`/posts/user/${currentUser.id}`);
    renderPosts(postsTarget, posts, "You have not posted yet.");
  } catch (error) {
    postsTarget.innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`;
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
