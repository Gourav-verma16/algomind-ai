"use strict";

const treeSvg = $("#tree-svg");
let values = []; // insertion order fully describes the tree
let busy = false;

const player = new Player({
  topic: "tree",
  onRender: (step) => {
    drawTree(step);
    $("#order").replaceChildren(...(step.order.length
      ? step.order.map((v) => el("span", { class: "chip" }, String(v)))
      : [el("span", { class: "empty" }, "Run a traversal to fill this.")]));
  },
  onClear: () => {
    drawTree({ nodes: [], path: [], order: [] });
    $("#order").replaceChildren();
  },
});
Tutor.getContext = () => player.context();

// x comes from the inorder position and y from the depth, so nodes never overlap.
function layout(nodes) {
  const byValue = new Map(nodes.map((n) => [n.value, { ...n, children: {} }]));
  let root = null;
  for (const node of byValue.values()) {
    if (node.parent === null) root = node;
    else byValue.get(node.parent).children[node.side] = node;
  }
  let column = 0;
  let height = 0;
  (function place(node, depth) {
    if (!node) return;
    place(node.children.left, depth + 1);
    node.x = 30 + column++ * 46;
    node.y = 34 + depth * 66;
    height = Math.max(height, depth);
    place(node.children.right, depth + 1);
  })(root, 0);
  return { byValue, root, width: 14 + column * 46, height: 70 + height * 66 };
}

function structureText(node, prefix = "", label = "") {
  if (!node) return "";
  const indent = label ? `${prefix}  ` : prefix;
  return `${prefix}${label}${node.value}\n` +
    structureText(node.children.left, indent, "L: ") +
    structureText(node.children.right, indent, "R: ");
}

function drawTree(step) {
  const { byValue, root, width, height } = layout(step.nodes);
  treeSvg.replaceChildren();
  $("#structure").textContent = structureText(root) || "The tree is empty.";
  if (!root) {
    treeSvg.setAttribute("width", 280);
    treeSvg.setAttribute("height", 90);
    treeSvg.append(svg("text", { x: 140, y: 50, fill: "#9ea9bd",
      "text-anchor": "middle" }, "The tree is empty."));
    return;
  }
  treeSvg.setAttribute("width", width);
  treeSvg.setAttribute("height", height);
  const onPath = new Set(step.path);

  for (const node of byValue.values()) {
    if (node.parent === null) continue;
    const parent = byValue.get(node.parent);
    const active = onPath.has(node.value) && onPath.has(parent.value);
    treeSvg.append(svg("line", { x1: parent.x, y1: parent.y, x2: node.x,
      y2: node.y, class: active ? "edge path" : "edge" }));
  }
  for (const node of byValue.values()) {
    const classes = ["node"];
    if (node.value === step.current) classes.push("selected");
    else if (step.order.includes(node.value)) classes.push("done");
    if (onPath.has(node.value)) classes.push("on-path");
    const group = svg("g", { class: classes.join(" ") });
    group.append(svg("circle", { cx: node.x, cy: node.y, r: 20 }),
      svg("text", { x: node.x, y: node.y }, node.value));
    treeSvg.append(group);
    if (node.value === step.current) {
      group.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  }
}

function parseNumbers(text) {
  return text.split(/[,\s]+/).filter(Boolean).map((part) => {
    if (!/^-?\d+$/.test(part)) throw new Error(`"${part}" is not a whole number.`);
    return Number(part);
  });
}

async function run(input, autoplay = true) {
  if (busy) return;
  busy = true;
  showError($("#error"), "");
  try {
    const result = await api("/api/tree/operations", { method: "POST", body: input });
    values = result.result.values;
    player.load(input, result);
    if (autoplay) player.play();
  } catch (error) {
    showError($("#error"), error.message);
  } finally {
    busy = false;
  }
}

function insert(autoplay) {
  try {
    const newValues = parseNumbers($("#insert-values").value);
    run({ values, operation: "insert", new_values: newValues }, autoplay);
  } catch (error) {
    showError($("#error"), error.message);
  }
}

$("#insert-form").addEventListener("submit", (event) => {
  event.preventDefault();
  insert(true);
});
$("#search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const target = $("#target").valueAsNumber;
  if (Number.isNaN(target)) return showError($("#error"), "Enter a number to find.");
  run({ values, operation: "search", target });
});
$$("[data-traverse]").forEach((button) => button.addEventListener("click", () =>
  run({ values, operation: button.dataset.traverse })));
$("#clear-tree").addEventListener("click", () => {
  values = [];
  showError($("#error"), "");
  player.clear("The tree is empty. Insert some numbers.");
});

insert(false);
