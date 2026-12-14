"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

async function api(url, { method = "GET", body } = {}) {
  const headers = { "X-CSRF-Token": $('meta[name="csrf-token"]').content };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the server. Is the Flask app running?");
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload?.ok) {
    throw new Error(payload?.error || "The request failed.");
  }
  return payload.data;
}

// textContent (never innerHTML) keeps user and AI text from becoming markup.
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "class") node.className = value;
    else node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}

function svg(tag, attributes = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) {
    node.setAttribute(name, value);
  }
  if (text !== undefined) node.textContent = text;
  return node;
}

function showError(element, message) {
  element.textContent = message || "";
  element.hidden = !message;
}

// Storage can be blocked by the browser, so both directions are guarded.
function saveRun(topic, run) {
  try {
    localStorage.setItem(`algomind:run:${topic}`, JSON.stringify(run));
  } catch { /* the tutor page will just have no run to show */ }
}

function loadRun(topic) {
  try {
    return JSON.parse(localStorage.getItem(`algomind:run:${topic}`));
  } catch {
    return null;
  }
}

// On phones the navigation scrolls sideways, so bring the current page into view.
$(".sidebar [aria-current]")?.scrollIntoView({ block: "nearest", inline: "center" });

for (const time of $$("time[datetime]")) {
  time.textContent = new Date(time.dateTime).toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  });
}
