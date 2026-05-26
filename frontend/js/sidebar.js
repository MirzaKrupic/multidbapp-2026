import { api, requireToken } from "./api.js";
import { empty, initials, skeleton, toast } from "./ui.js";

export function renderSuggestionsView(root) {
  requireToken();
  root.className = "app-shell";
  root.innerHTML = `
    <section class="content-column">
      <section class="panel">
        <div class="panel-title">
          <div>
            <p class="eyebrow">Neo4j graph mirror</p>
            <h1>Suggestions</h1>
          </div>
          <button class="ghost-button" id="refreshSuggestions" type="button">Refresh</button>
        </div>
        <div id="suggestionsList" class="suggestions"></div>
      </section>
    </section>
    <aside class="sidebar">
      <section class="panel">
        <h2>Trending Tags</h2>
        <div id="tagList" class="tag-list"></div>
      </section>
    </aside>
  `;
  root.querySelector("#refreshSuggestions").addEventListener("click", loadSuggestions);
  loadSuggestions();
  loadTags();
}

async function loadSuggestions() {
  const target = document.querySelector("#suggestionsList");
  skeleton(target, 2);
  try {
    let people = await api("/suggestions/people");
    if (!people.length) {
      people = await api("/users");
    }
    target.innerHTML = "";
    if (!people.length) {
      empty(target, "No suggestions yet.");
      return;
    }
    people.slice(0, 8).forEach((person) => target.append(suggestionRow(person)));
  } catch (error) {
    empty(target, error.message);
  }
}

async function loadTags() {
  const target = document.querySelector("#tagList");
  try {
    const tags = await api("/posts/trending-tags");
    target.innerHTML = tags.length
      ? tags.map((item) => `<span class="chip">#${item.tag} ${item.score}</span>`).join("")
      : `<span class="muted">Trending tags are a student TODO.</span>`;
  } catch (error) {
    target.innerHTML = `<span class="muted">${error.message}</span>`;
  }
}

function suggestionRow(person) {
  const row = document.createElement("div");
  row.className = "suggestion";
  row.innerHTML = `
    <div class="suggestion-user">
      <span class="avatar">${initials(person.display_name)}</span>
      <div>
        <strong>${person.display_name}</strong>
        <span class="muted">@${person.username}</span>
      </div>
    </div>
    <button class="follow-button" type="button">${person.is_following ? "Following" : "Follow"}</button>
  `;
  row.querySelector("button").addEventListener("click", async (event) => {
    try {
      await api(`/users/${person.id}/follow`, { method: person.is_following ? "DELETE" : "POST" });
      person.is_following = !person.is_following;
      event.currentTarget.textContent = person.is_following ? "Following" : "Follow";
      toast(person.is_following ? "Followed" : "Unfollowed");
    } catch (error) {
      toast(error.message);
    }
  });
  return row;
}
