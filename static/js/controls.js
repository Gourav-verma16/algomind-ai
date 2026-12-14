"use strict";

// Replays the snapshots that the Python engine returned.
class Player {
  constructor({ topic, onRender, onClear }) {
    this.topic = topic;
    this.onRender = onRender;
    this.onClear = onClear;
    this.steps = [];
    this.index = 0;
    this.timer = null;
    this.input = null;

    $("#play").addEventListener("click", () => this.play());
    $("#pause").addEventListener("click", () => this.pause());
    $("#next").addEventListener("click", () => this.stepTo(this.index + 1));
    $("#prev").addEventListener("click", () => this.stepTo(this.index - 1));
    $("#reset").addEventListener("click", () => this.stepTo(0));
    $("#scrubber").addEventListener("input", (event) =>
      this.stepTo(Number(event.target.value)));
    $("#speed").addEventListener("change", () => {
      if (this.timer) this.play();
    });
    this.updateButtons();
  }

  load(input, run) {
    this.pause();
    this.input = input;
    this.steps = run.steps;
    this.completionSent = false;
    $("#code").replaceChildren(...run.code.map((line) => el("li", {}, line)));
    $("#scrubber").max = run.steps.length - 1;
    this.show(0);
  }

  clear(message) {
    this.pause();
    this.steps = [];
    this.index = 0;
    this.input = null;
    $("#code").replaceChildren();
    $("#scrubber").max = 0;
    $("#step-message").textContent = message;
    $("#step-count").textContent = "Step 0 of 0";
    this.updateButtons();
    saveRun(this.topic, null);
    this.onClear?.();
    document.dispatchEvent(new Event("run-changed"));
  }

  context() {
    return this.input ? { input: this.input, step: this.index } : null;
  }

  stepTo(index) {
    this.pause();
    this.show(index);
  }

  show(index) {
    if (!this.steps.length) return;
    this.index = Math.max(0, Math.min(index, this.steps.length - 1));
    const step = this.steps[this.index];
    $("#step-message").textContent = step.message;
    $("#step-count").textContent =
      `Step ${this.index + 1} of ${this.steps.length}`;
    $("#scrubber").value = this.index;
    $$("#code li").forEach((line, i) =>
      line.classList.toggle("active", i + 1 === step.line));
    this.onRender(step, this.index);
    this.updateButtons();
    saveRun(this.topic, {
      ...this.context(),
      total: this.steps.length,
    });
    document.dispatchEvent(new Event("run-changed"));
    if (this.index === this.steps.length - 1) this.recordCompletion();
  }

  play() {
    if (!this.steps.length) return;
    clearInterval(this.timer);
    if (this.index === this.steps.length - 1) this.show(0);
    this.timer = setInterval(() => {
      this.show(this.index + 1);
      if (this.index === this.steps.length - 1) this.pause();
    }, Number($("#speed").value));
    this.updateButtons();
  }

  pause() {
    clearInterval(this.timer);
    this.timer = null;
    this.updateButtons();
  }

  updateButtons() {
    const empty = !this.steps.length;
    const atEnd = this.index >= this.steps.length - 1;
    $("#play").disabled = empty || Boolean(this.timer);
    $("#pause").disabled = !this.timer;
    $("#prev").disabled = empty || this.index === 0;
    $("#reset").disabled = empty || this.index === 0;
    $("#next").disabled = empty || atEnd;
    $("#scrubber").disabled = empty;
  }

  async recordCompletion() {
    if (this.completionSent) return;
    this.completionSent = true;
    try {
      await api("/api/progress/complete", {
        method: "POST",
        body: { algorithm: this.topic, input: this.input },
      });
    } catch (error) {
      this.completionSent = false;
      console.warn("Progress was not saved:", error.message);
    }
  }
}
