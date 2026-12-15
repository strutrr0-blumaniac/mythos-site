(function () {
  var bar = document.querySelector(".reading-progress");
  if (!bar) return;
  var article = document.querySelector("article.prose");
  if (!article) return;
  function update() {
    var rect = article.getBoundingClientRect();
    var total = article.offsetHeight - window.innerHeight;
    var scrolled = Math.min(Math.max(-rect.top, 0), Math.max(total, 1));
    var pct = total > 0 ? Math.round((scrolled / total) * 100) : 0;
    bar.style.transform = "scaleX(" + pct / 100 + ")";
    bar.setAttribute("aria-valuenow", String(pct));
  }
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
})();
