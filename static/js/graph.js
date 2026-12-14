"use strict";

const RADIUS = 22;
// A narrower drawing area on phones keeps nodes large enough to tap.
const WIDTH = matchMedia("(max-width: 760px)").matches ? 440 : 700;
const HELP = {
  move: "Drag nodes to rearrange them.",
  node: "Click an empty spot to add a node.",
  edge: "Click two nodes to connect them.",
  start: "Click a node to make it the start.",
  end: "Click a node to make it the destination.",
  delete: "Click a node or an edge to remove it.",
};
const SAMPLES = {
  connected: "A-B, A-C, B-D, C-D, C-E, D-F, E-F, F-G",
  split: "A-B, B-C, A-C, D-E, F",
};

const canvas = $("#graph-svg");
const startSelect = $("#start");
const endSelect = $("#end");
let nodes = new Map(); // name -> {x, y}
let edges = [];        // [name, name]
let mode = "move";
let picked = null;
let dragging = null;
let snapshot = null;
let requestId = 0;

const player = new Player({
  topic: "graph",
  onRender: (step) => { snapshot = step; draw(); showState(); },
  onClear: () => { snapshot = null; draw(); showState(); },
});
Tutor.getContext = () => player.context();
Tutor.showContext();

function chips(container, items, className = "") {
  container.replaceChildren(...(items.length
    ? items.map((item) => el("span", { class: `chip ${className}` }, item))
    : [el("span", { class: "empty" }, "Empty")]));
}

function showState() {
  chips($("#queue"), snapshot?.queue ?? [], "queue");
  chips($("#order"), snapshot?.order ?? []);
  chips($("#visited"), snapshot?.visited ?? []);
  const path = snapshot?.path ?? [];
  $("#path").textContent = path.length
    ? `${path.join(" → ")} (${path.length - 1} edges)`
    : "Shown on the last step when a destination is reachable.";
}

function nodeClass(name) {
  const classes = ["node"];
  if (snapshot) {
    if (snapshot.current === name) classes.push("current");
    else if (snapshot.order.includes(name)) classes.push("done");
    else if (snapshot.queue.includes(name)) classes.push("queued");
    if (snapshot.path.includes(name)) classes.push("on-path");
  }
  if (picked === name) classes.push("picked");
  return classes.join(" ");
}

function edgeClass([a, b]) {
  if (!snapshot) return "edge";
  const { current, neighbor, path } = snapshot;
  if (path.some((n, i) => (n === a && path[i + 1] === b) ||
      (n === b && path[i + 1] === a))) return "edge path";
  if ((current === a && neighbor === b) || (current === b && neighbor === a)) {
    return "edge active";
  }
  return "edge";
}

function draw() {
  canvas.replaceChildren();
  canvas.setAttribute("class", `stage mode-${mode}`);
  edges.forEach((edge, index) => {
    const [p, q] = edge.map((name) => nodes.get(name));
    const line = { x1: p.x, y1: p.y, x2: q.x, y2: q.y };
    canvas.append(svg("line", { ...line, class: edgeClass(edge) }));
    if (mode === "delete") {
      canvas.append(svg("line", { ...line, class: "edge-hit", "data-edge": index }));
    }
  });
  for (const [name, { x, y }] of nodes) {
    const group = svg("g", { class: nodeClass(name), "data-node": name });
    group.append(svg("circle", { cx: x, cy: y, r: RADIUS }),
      svg("text", { x, y }, name));
    const tags = [];
    if (startSelect.value === name) tags.push("start");
    if (endSelect.value === name) tags.push("goal");
    if (snapshot?.distance[name] !== undefined) {
      tags.push(`d=${snapshot.distance[name]}`);
    }
    if (tags.length) {
      group.append(svg("text", { x, y: y + RADIUS + 12, class: "badge" },
        tags.join(" ")));
    }
    canvas.append(group);
  }
}

function graphAsText() {
  const linked = new Set(edges.flat());
  return [
    ...edges.map((edge) => edge.join("-")),
    ...[...nodes.keys()].filter((name) => !linked.has(name)),
  ].join(", ");
}

function fillSelects(start = startSelect.value, end = endSelect.value) {
  const names = [...nodes.keys()];
  startSelect.replaceChildren(...names.map((n) => el("option", {}, n)));
  endSelect.replaceChildren(el("option", { value: "" }, "None"),
    ...names.map((n) => el("option", {}, n)));
  startSelect.value = nodes.has(start) ? start : names[0] ?? "";
  endSelect.value = nodes.has(end) ? end : "";
}

// Any edit makes the previous run stale.
function changed() {
  requestId += 1;
  fillSelects();
  $("#graph-text").value = graphAsText();
  showError($("#error"), "");
  player.clear("Press Run BFS to search this graph.");
}

function parseGraph(text) {
  const names = [];
  const pairs = [];
  const addName = (name) => {
    if (!/^[A-Za-z0-9]{1,4}$/.test(name)) {
      throw new Error(`"${name}" is not a valid node name (1-4 letters or digits).`);
    }
    if (!names.includes(name)) names.push(name);
  };
  for (const item of text.split(/[,\n;]+/).map((s) => s.trim()).filter(Boolean)) {
    const ends = item.split("-").map((s) => s.trim());
    if (ends.length > 2) throw new Error(`"${item}" should look like A-B.`);
    ends.forEach(addName);
    if (ends.length === 2) {
      if (ends[0] === ends[1]) throw new Error("Self-loops are not supported.");
      const exists = pairs.some((p) => p.includes(ends[0]) && p.includes(ends[1]));
      if (!exists) pairs.push(ends);
    }
  }
  if (names.length > 20) throw new Error("Use at most 20 nodes.");
  if (pairs.length > 60) throw new Error("Use at most 60 edges.");
  return { names, pairs };
}

function loadGraph(text) {
  let parsed;
  try {
    parsed = parseGraph(text);
  } catch (error) {
    showError($("#error"), error.message);
    return false;
  }
  const { names, pairs } = parsed;
  nodes = new Map(names.map((name, i) => {
    const angle = Math.PI + (2 * Math.PI * i) / names.length;
    return [name, names.length === 1 ? { x: WIDTH / 2, y: 210 }
      : { x: WIDTH / 2 + (WIDTH / 2 - 70) * Math.cos(angle),
          y: 205 + 155 * Math.sin(angle) }];
  }));
  edges = pairs;
  picked = null;
  changed();
  return true;
}

async function runBfs() {
  const input = {
    nodes: [...nodes.keys()],
    edges,
    start: startSelect.value,
    destination: endSelect.value || null,
  };
  const id = ++requestId;
  showError($("#error"), "");
  try {
    const run = await api("/api/graph/bfs", { method: "POST", body: input });
    // Ignore the reply if the graph was edited while we waited.
    if (id === requestId) player.load(structuredClone(input), run);
  } catch (error) {
    showError($("#error"), error.message);
  }
}

function pointer(event) {
  const point = new DOMPoint(event.clientX, event.clientY)
    .matrixTransform(canvas.getScreenCTM().inverse());
  return {
    x: Math.round(Math.max(RADIUS, Math.min(WIDTH - RADIUS, point.x))),
    y: Math.round(Math.max(RADIUS, Math.min(420 - RADIUS - 14, point.y))),
  };
}

function nextName() {
  const letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  return [...letters].find((letter) => !nodes.has(letter));
}

canvas.addEventListener("pointerdown", (event) => {
  const name = event.target.closest("[data-node]")?.dataset.node;
  const edge = event.target.dataset.edge;
  if (mode === "move" && name) {
    dragging = name;
    canvas.setPointerCapture(event.pointerId);
  } else if (mode === "node" && !name) {
    if (nodes.size >= 20) return showError($("#error"), "Use at most 20 nodes.");
    nodes.set(nextName(), pointer(event));
    changed();
  } else if (mode === "edge" && name) {
    if (!picked || picked === name) {
      picked = picked ? null : name;
      return draw();
    }
    const exists = edges.some((e) => e.includes(picked) && e.includes(name));
    if (!exists && edges.length >= 60) {
      return showError($("#error"), "Use at most 60 edges.");
    }
    if (!exists) edges.push([picked, name]);
    picked = null;
    changed();
  } else if ((mode === "start" || mode === "end") && name) {
    (mode === "start" ? startSelect : endSelect).value = name;
    changed();
  } else if (mode === "delete" && name) {
    nodes.delete(name);
    edges = edges.filter((e) => !e.includes(name));
    changed();
  } else if (mode === "delete" && edge !== undefined) {
    edges.splice(Number(edge), 1);
    changed();
  }
});

canvas.addEventListener("pointermove", (event) => {
  if (!dragging) return;
  nodes.set(dragging, pointer(event));
  draw();
});
for (const type of ["pointerup", "pointercancel"]) {
  canvas.addEventListener(type, () => { dragging = null; });
}

function setMode(next) {
  mode = next;
  picked = null;
  $$("[data-mode]").forEach((button) =>
    button.setAttribute("aria-pressed", button.dataset.mode === mode));
  $("#mode-help").textContent = HELP[mode];
  draw();
}

$$("[data-mode]").forEach((button) =>
  button.addEventListener("click", () => setMode(button.dataset.mode)));
startSelect.addEventListener("change", changed);
endSelect.addEventListener("change", changed);
$("#run").addEventListener("click", runBfs);
$("#load").addEventListener("click", () => loadGraph($("#graph-text").value));
$("#clear-graph").addEventListener("click", () => loadGraph(""));
$$("[data-sample]").forEach((button) => button.addEventListener("click", () => {
  if (loadGraph(SAMPLES[button.dataset.sample])) runBfs();
}));

canvas.setAttribute("viewBox", `0 0 ${WIDTH} 420`);
setMode("move");
loadGraph(SAMPLES.connected);
fillSelects("A", "G");
draw();
runBfs();
