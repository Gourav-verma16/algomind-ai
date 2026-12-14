"use strict";

const table = $("#table");

const player = new Player({
  topic: "dp",
  onRender: (step) => {
    table.replaceChildren(...step.table.map((value, i) => {
      const classes = ["cell"];
      if (i === step.target) classes.push("target");
      else if (step.sources.includes(i)) classes.push("source");
      else if (value !== null) classes.push("filled");
      return el("li", { class: classes.join(" ") },
        el("span", {}, `F(${i})`), el("strong", {}, value ?? "·"));
    }));
    $(".cell.target")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  },
});
Tutor.getContext = () => player.context();

async function build() {
  const input = { n: $("#n").valueAsNumber };
  showError($("#error"), "");
  try {
    // An empty box becomes NaN, sent as null, which the server rejects.
    const run = await api("/api/dp/fibonacci", { method: "POST", body: input });
    player.load(input, run);
    $("#answer").textContent = `Final answer: F(${run.result.n}) = ${run.result.value}`;
    $("#compare-title").textContent = `Three ways to compute F(${run.result.n})`;
    $("#comparison").replaceChildren(...run.result.comparison.map((row) =>
      el("tr", {}, el("th", { scope: "row" }, row.name),
        ...[row.time, row.space, row.work, row.idea].map((v) => el("td", {}, v)))));
  } catch (error) {
    showError($("#error"), error.message);
  }
}

$("#dp-form").addEventListener("submit", (event) => {
  event.preventDefault();
  build();
});
build();
