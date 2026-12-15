(function () {
  var root = document.querySelector(".challenge");
  if (!root) return;
  var dataEl = document.getElementById("challenge-data");
  if (!dataEl) return;
  var data = JSON.parse(dataEl.textContent);
  var status = document.getElementById("challenge-status");
  var reveal = document.getElementById("challenge-reveal");
  var explanation = document.getElementById("challenge-explanation");
  var source = document.getElementById("challenge-source");
  var buttons = root.querySelectorAll(".challenge-choice");
  var answered = false;

  buttons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (answered) return;
      answered = true;
      var choice = btn.getAttribute("data-choice");
      var correct = choice === data.answer;
      buttons.forEach(function (b) {
        b.disabled = true;
        b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        if (b.getAttribute("data-choice") === data.answer) {
          b.classList.add("is-correct");
        }
      });
      if (!correct) btn.classList.add("is-wrong");
      status.textContent = correct
        ? "Correct. Explanation follows."
        : "Not quite. The correct answer is highlighted.";
      explanation.textContent = data.explanation;
      source.textContent = "Source: " + data.source;
      reveal.hidden = false;
      reveal.focus && reveal.setAttribute("tabindex", "-1");
      reveal.focus();
    });
  });
})();
