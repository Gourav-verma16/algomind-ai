"use strict";

const SUGGESTIONS = {
  graph: ["Explain this algorithm", "Why is this node being visited?",
    "Explain the current step", "What is the time complexity?",
    "What happens if I change the start node?"],
  dp: ["Explain this algorithm", "Why is this DP value calculated?",
    "Explain it like I am a beginner", "What is the time complexity?",
    "What happens if I change n?"],
  tree: ["Explain this algorithm", "Explain this tree insertion",
    "Give me a hint", "What is the time complexity?",
    "Explain it like I am a beginner"],
};

const Tutor = {
  root: $("#tutor"),
  getContext: null,
  busy: false,

  init() {
    this.topic = this.root.dataset.topic;
    this.log = $("[data-log]", this.root);
    this.input = $("#question");
    $("[data-form]", this.root).addEventListener("submit", (event) => {
      event.preventDefault();
      this.ask(this.input.value);
    });
    $("[data-clear]", this.root).addEventListener("click", () => this.clear());
    document.addEventListener("run-changed", () => this.showContext());
    this.setTopic(this.topic);
  },

  async setTopic(topic) {
    this.topic = topic;
    $("[data-suggestions]", this.root).replaceChildren(
      ...SUGGESTIONS[topic].map((text) => {
        const button = el("button", { type: "button" }, text);
        button.addEventListener("click", () => this.ask(text));
        return button;
      }));
    this.showContext();
    this.error("");
    this.log.replaceChildren();
    try {
      const history = await api(`/api/ai/history?algorithm=${topic}`);
      if (topic !== this.topic) return;
      history.forEach((m) => this.add(m.role, m.content));
    } catch (error) {
      this.error(error.message);
    }
  },

  // Visualizer pages supply the live run; the tutor page uses the saved one.
  context() {
    return this.getContext ? this.getContext() : loadRun(this.topic);
  },

  showContext() {
    const context = this.context();
    $("[data-context]", this.root).textContent = context
      ? `The tutor can see your run, currently at step ${context.step + 1}.`
      : "No run is loaded, so answers will be general.";
  },

  add(role, text) {
    this.log.append(el("div", { class: `message ${role}` }, text));
    this.log.scrollTop = this.log.scrollHeight;
  },

  error(message) {
    showError($("[data-error]", this.root), message);
  },

  setBusy(busy) {
    this.busy = busy;
    $("[data-loading]", this.root).hidden = !busy;
    $$("button", this.root).forEach((button) => { button.disabled = busy; });
  },

  async ask(question) {
    if (this.busy || !question.trim()) return;
    const context = this.context();
    const topic = this.topic;
    this.error("");
    this.add("user", question.trim());
    this.input.value = "";
    this.setBusy(true);
    try {
      const data = await api("/api/ai/explain", {
        method: "POST",
        body: {
          algorithm: topic,
          question,
          input: context?.input,
          step: context?.step,
        },
      });
      if (topic === this.topic) this.add("assistant", data.answer);
    } catch (error) {
      this.log.lastElementChild?.remove();
      this.input.value = question;
      this.error(error.message);
    } finally {
      this.setBusy(false);
    }
  },

  async clear() {
    try {
      await api(`/api/ai/history?algorithm=${this.topic}`, { method: "DELETE" });
      this.log.replaceChildren();
      this.error("");
    } catch (error) {
      this.error(error.message);
    }
  },
};

const topicSelect = $("#tutor-topic");
if (topicSelect) {
  const pages = { graph: "/graph", dp: "/dp", tree: "/tree" };
  const choose = () => {
    $("#open-visualizer").href = pages[topicSelect.value];
    Tutor.root.dataset.topic = topicSelect.value;
  };
  topicSelect.addEventListener("change", () => {
    choose();
    Tutor.setTopic(topicSelect.value);
  });
  choose();
}
Tutor.init();
