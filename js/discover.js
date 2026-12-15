(function () {
  var btn = document.getElementById("discover-btn");
  var out = document.getElementById("discover-result");
  if (!btn || !out) return;
  var targets = [];
  try {
    targets = JSON.parse(btn.getAttribute("data-targets") || "[]");
  } catch (e) {
    targets = [];
  }
  var i = 0;
  btn.addEventListener("click", function () {
    if (!targets.length) {
      out.textContent = "No discoveries available.";
      return;
    }
    var t = targets[i % targets.length];
    i += 1;
    out.innerHTML =
      "<a href=\"articles/" +
      t.essay_id +
      ".html\">" +
      t.teaser +
      "</a>";
  });
})();
