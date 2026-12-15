(function () {
  var input = document.getElementById("q");
  var status = document.getElementById("search-status");
  var results = document.getElementById("search-results");
  if (!input || !status || !results) return;

  var catalog = [];
  var ready = false;

  function normalize(s) {
    return (s || "").toLowerCase().replace(/[^a-z0-9\s-]/g, " ");
  }

  function score(item, tokens) {
    var hay = normalize(
      [item.title, item.tradition, item.summary, (item.tags || []).join(" ")].join(" ")
    );
    var s = 0;
    for (var i = 0; i < tokens.length; i++) {
      var t = tokens[i];
      if (!t) continue;
      if (normalize(item.title).indexOf(t) !== -1) s += 5;
      if (hay.indexOf(t) !== -1) s += 2;
      else return 0;
    }
    return s;
  }

  function render(items, query) {
    results.innerHTML = "";
    if (!query) {
      status.textContent = ready
        ? "Browse " + catalog.length + " indexed entries, or type to filter."
        : "Loading index…";
      items.slice(0, 12).forEach(append);
      return;
    }
    status.textContent =
      items.length === 0
        ? 'No matches for “' + query + '”.'
        : items.length + " match" + (items.length === 1 ? "" : "es") + " for “" + query + '”.';
    items.forEach(append);
  }

  function append(item) {
    var li = document.createElement("li");
    var a = document.createElement("a");
    a.href = item.url;
    a.textContent = item.title;
    var meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent =
      (item.kind || "essay") +
      " · " +
      (item.tradition || "archive") +
      (item.status === "draft" ? " · draft" : "");
    var p = document.createElement("p");
    p.textContent = item.summary || "";
    li.appendChild(a);
    li.appendChild(meta);
    li.appendChild(p);
    results.appendChild(li);
  }

  function run() {
    var q = input.value.trim();
    var tokens = normalize(q).split(/\s+/).filter(Boolean);
    if (!tokens.length) {
      render(catalog.filter(function (i) { return i.status !== "draft"; }), "");
      return;
    }
    var ranked = catalog
      .map(function (item) {
        return { item: item, s: score(item, tokens) };
      })
      .filter(function (r) {
        return r.s > 0;
      })
      .sort(function (a, b) {
        return b.s - a.s;
      })
      .map(function (r) {
        return r.item;
      });
    render(ranked, q);
  }

  fetch("content/catalog.json", { credentials: "same-origin" })
    .then(function (r) {
      if (!r.ok) throw new Error("catalog missing");
      return r.json();
    })
    .then(function (data) {
      catalog = data.items || [];
      ready = true;
      var params = new URLSearchParams(window.location.search);
      if (params.get("q")) input.value = params.get("q");
      run();
    })
    .catch(function () {
      status.textContent = "Search index could not be loaded.";
    });

  input.addEventListener("input", run);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      input.value = "";
      run();
    }
  });
})();
