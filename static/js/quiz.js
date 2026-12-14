"use strict";

const form = $("#quiz-form");
const answersForm = $("#answers");
const list = $("#questions");
let quiz = null;

const wanted = new URLSearchParams(location.search).get("topic");
if (["graph", "dp", "tree"].includes(wanted)) form.elements.topic.value = wanted;

function renderQuestion(question, index) {
  const options = question.options.map((text, i) =>
    el("label", { class: "option" },
      el("input", { type: "radio", name: `q${index}`, value: i }),
      el("span", {}, text)));
  return el("li", {}, el("fieldset", {},
    el("legend", {}, question.title),
    el("p", {}, question.statement),
    ...options,
    el("details", {}, el("summary", {}, "Show hint"), question.hint),
    el("div", { "data-feedback": "" })));
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("button", form);
  const data = new FormData(form);
  button.disabled = true;
  $("#loading").hidden = false;
  showError($("#error"), "");
  try {
    const response = await api("/api/quiz/generate", {
      method: "POST",
      body: {
        topic: data.get("topic"),
        difficulty: data.get("difficulty"),
        count: Number(data.get("count")),
      },
    });
    quiz = response.quiz;
    $("#source").textContent = quiz.source === "ai"
      ? "These questions were written by AI. Their format is checked, but an answer can still be wrong, so read the explanations critically."
      : `Built-in questions, not AI generated. ${response.notice ?? ""}`;
    $("#source").hidden = false;
    $("#result").hidden = true;
    list.replaceChildren(...quiz.questions.map(renderQuestion));
    answersForm.hidden = false;
    $("#submit").hidden = false;
  } catch (error) {
    showError($("#error"), error.message);
  } finally {
    button.disabled = false;
    $("#loading").hidden = true;
  }
});

answersForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(answersForm);
  const answers = quiz.questions.map((_, i) =>
    data.has(`q${i}`) ? Number(data.get(`q${i}`)) : null);
  const blank = answers.filter((a) => a === null).length;
  if (blank && !confirm(`${blank} question(s) are unanswered. Submit anyway?`)) return;

  $("#submit").disabled = true;
  showError($("#error"), "");
  try {
    const result = await api("/api/quiz/submit", {
      method: "POST",
      body: { quiz_id: quiz.id, answers },
    });
    showResults(result);
  } catch (error) {
    showError($("#error"), error.message);
  } finally {
    $("#submit").disabled = false;
  }
});

function showResults(result) {
  $$("fieldset", list).forEach((fieldset, i) => {
    const outcome = result.results[i];
    const options = $$(".option", fieldset);
    options[outcome.correct_index].classList.add("right");
    if (!outcome.correct && outcome.selected !== null) {
      options[outcome.selected].classList.add("wrong");
    }
    $$("input", fieldset).forEach((input) => { input.disabled = true; });
    let verdict = outcome.correct ? "Correct." : "Incorrect.";
    if (outcome.selected === null) verdict = "Not answered.";
    $("[data-feedback]", fieldset).replaceChildren(
      el("p", { class: "verdict" }, verdict),
      el("p", {}, outcome.explanation));
  });
  $("#submit").hidden = true;
  const panel = $("#result");
  panel.replaceChildren(
    el("h2", {}, `Score: ${result.score} of ${result.total}`),
    el("p", {}, result.suggestion),
    el("p", {}, el("a", { href: "/progress" }, "See your progress")));
  panel.hidden = false;
  panel.scrollIntoView();
  panel.focus();
}
