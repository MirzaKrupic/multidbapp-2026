import { api, requireToken } from "./api.js";
import { empty, formatTime, initials, skeleton, toast } from "./ui.js";

export function renderFeedView(root, mode = "feed") {
  requireToken();
  root.className = "app-shell";
  root.innerHTML = `
    <section class="content-column">
      <div class="feed-tabs">
        <a class="tab ${mode === "feed" ? "active" : ""}" href="#feed">Home</a>
        <a class="tab ${mode === "recent" ? "active" : ""}" href="#recent">Recent</a>
        <a class="tab" href="#compose">Compose</a>
      </div>
      <section id="feed" class="feed" aria-live="polite"></section>
    </section>
    <aside class="sidebar">
      <section class="panel">
        <h2>Suggested Posts</h2>
        <div id="suggestedPosts" class="feed compact-feed"></div>
      </section>
    </aside>
  `;
  loadFeed(mode);
  loadSuggestedPosts();
}

export function renderComposeView(root) {
  requireToken();
  root.className = "narrow-shell";
  root.innerHTML = `
    <section class="compose-box">
      <div class="section-heading">
        <p class="eyebrow">MongoDB document write</p>
        <h1>Create post</h1>
      </div>
      <form id="composeForm" class="form-stack">
        <label for="postText">Post text</label>
        <textarea id="postText" name="text" maxlength="1000" placeholder="What are you learning today?" required></textarea>
        <label>Tags<input name="tags" placeholder="postgres, redis, neo4j" /></label>
        <button class="primary-button" type="submit">Post</button>
      </form>
    </section>
  `;

  root.querySelector("#composeForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.currentTarget.querySelector("button[type='submit']");
    button.disabled = true;
    const form = new FormData(event.currentTarget);
    const tags = String(form.get("tags") || "")
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean);
    try {
      await api("/posts", {
        method: "POST",
        body: JSON.stringify({ text: form.get("text"), tags }),
      });
      toast("Post created");
      location.hash = "#feed";
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false;
    }
  });
}

async function loadFeed(mode) {
  const feed = document.querySelector("#feed");
  skeleton(feed, 3);
  try {
    const posts = await api(mode === "recent" ? "/posts/recent" : "/posts/feed");
    renderPosts(feed, posts);
  } catch (error) {
    empty(feed, error.message);
  }
}

async function loadSuggestedPosts() {
  const target = document.querySelector("#suggestedPosts");
  skeleton(target, 1);
  try {
    const posts = await api("/suggestions/posts");
    renderPosts(target, posts.slice(0, 3), "No suggested posts yet.");
  } catch (error) {
    empty(target, error.message);
  }
}

export function renderPosts(target, posts, emptyMessage = "No posts yet. Follow classmates or create the first post.") {
  target.innerHTML = "";
  if (!posts.length) {
    empty(target, emptyMessage);
    return;
  }
  posts.forEach((post) => target.append(postCard(post)));
}

function postCard(post) {
  const article = document.createElement("article");
  article.className = "post-card";
  article.innerHTML = `
    <header class="post-meta">
      <span class="avatar">${initials(post.author.display_name)}</span>
      <div>
        <strong>${escapeHtml(post.author.display_name)}</strong>
        <span class="post-time">@${escapeHtml(post.author.username)} · ${formatTime(post.created_at)}</span>
      </div>
    </header>
    <p class="post-text">${escapeHtml(post.text)}</p>
    <div class="chips">${post.tags.map((tag) => `<span class="chip">#${escapeHtml(tag)}</span>`).join("")}</div>
    <footer class="post-actions">
      <button class="like-button ${post.liked_by_me ? "liked" : ""}" type="button">♥ <span>${post.like_count}</span></button>
    </footer>
  `;
  const button = article.querySelector(".like-button");
  button.addEventListener("click", async () => {
    try {
      const liked = button.classList.toggle("liked");
      button.classList.add("pop");
      const result = await api(`/posts/${post.id}/like`, { method: liked ? "POST" : "DELETE" });
      button.querySelector("span").textContent = result.like_count;
      setTimeout(() => button.classList.remove("pop"), 280);
    } catch (error) {
      toast(error.message);
    }
  });
  return article;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
