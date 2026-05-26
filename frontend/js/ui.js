export function initials(name) {
  return name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

export function toast(message) {
  const region = document.querySelector("#toastRegion");
  const node = document.createElement("div");
  node.className = "toast";
  node.textContent = message;
  region.append(node);
  setTimeout(() => node.remove(), 3200);
}

export function skeleton(target, count = 2) {
  target.innerHTML = "";
  for (let index = 0; index < count; index += 1) {
    const node = document.createElement("div");
    node.className = "skeleton";
    target.append(node);
  }
}

export function empty(target, message) {
  target.innerHTML = `<div class="empty">${message}</div>`;
}

export function formatTime(value) {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}
