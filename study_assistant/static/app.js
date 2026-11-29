// AI Study Assistant — front-end behaviour (no frameworks).
(function () {
  "use strict";

  /** Live character counter for the notes textarea. */
  function setupCharCounter() {
    const textarea = document.getElementById("text");
    const counter = document.getElementById("char-count");
    if (!textarea || !counter) return;
    const max = Number(textarea.getAttribute("maxlength"));
    const update = () => {
      const length = textarea.value.length;
      counter.textContent = length.toLocaleString();
      counter.parentElement.classList.toggle("over", length > max);
    };
    textarea.addEventListener("input", update);
    update();
  }

  /** Disable the submit button while generating so users can't double-submit. */
  function setupGenerateForm() {
    const form = document.getElementById("generate-form");
    const button = document.getElementById("generate-button");
    if (!form || !button) return;
    form.addEventListener("submit", () => {
      button.disabled = true;
      button.textContent = "Generating…";
    });
    // Re-enable if the user comes back with the browser's Back button.
    window.addEventListener("pageshow", () => {
      button.disabled = false;
      button.textContent = "Generate study set";
    });
  }

  /** Tabs on the study set page. */
  function setupTabs() {
    const tabs = document.querySelectorAll(".tab");
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        tabs.forEach((t) => t.classList.toggle("active", t === tab));
        document.querySelectorAll(".panel").forEach((panel) => {
          panel.classList.toggle("active", panel.id === "panel-" + tab.dataset.tab);
        });
      });
    });
  }

  /** Flip flashcards on click. */
  function setupFlashcards() {
    document.querySelectorAll(".flashcard").forEach((card) => {
      card.addEventListener("click", () => card.classList.toggle("flipped"));
    });
  }

  /** Grade the quiz in the browser and show the score. */
  function setupQuiz() {
    const form = document.getElementById("quiz-form");
    if (!form) return;
    const scoreEl = document.getElementById("quiz-score");

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const questions = form.querySelectorAll(".question");
      let correct = 0;
      let answered = 0;

      questions.forEach((fieldset) => {
        const answer = Number(fieldset.dataset.answer);
        const chosen = fieldset.querySelector("input:checked");
        fieldset.querySelectorAll(".option").forEach((label) => label.classList.remove("correct", "incorrect"));

        const options = fieldset.querySelectorAll("input");
        options[answer].closest(".option").classList.add("correct");
        if (chosen) {
          answered += 1;
          if (Number(chosen.value) === answer) {
            correct += 1;
          } else {
            chosen.closest(".option").classList.add("incorrect");
          }
        }
        const explanation = fieldset.querySelector(".explanation");
        if (explanation) explanation.hidden = false;
      });

      const percent = Math.round((correct / questions.length) * 100);
      let message = `Score: ${correct} / ${questions.length} (${percent}%)`;
      if (answered < questions.length) {
        message += ` — ${questions.length - answered} unanswered`;
      }
      scoreEl.textContent = message;
    });

    form.addEventListener("reset", () => {
      form.querySelectorAll(".option").forEach((label) => label.classList.remove("correct", "incorrect"));
      form.querySelectorAll(".explanation").forEach((el) => (el.hidden = true));
      scoreEl.textContent = "";
    });
  }

  /** Ask before deleting. */
  function setupConfirmations() {
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    setupCharCounter();
    setupGenerateForm();
    setupTabs();
    setupFlashcards();
    setupQuiz();
    setupConfirmations();
  });
})();
