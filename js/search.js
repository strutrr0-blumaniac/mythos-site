(function () {
  var input = document.getElementById("q");
  var status = document.getElementById("search-status");
  var results = document.getElementById("search-results");
  var trad = document.getElementById("filter-tradition");
  var kind = document.getElementById("filter-kind");
  if (!input || !status || !results) return;

  var catalog = [];
  var ready = false;

  function normalize(s) {
    return (s || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9\s-]/g, " ");
  }

  function score(item, tokens) {
    var blob = normalize(
      [
        item.title,
        item.tradition,
        item.summary,
        (item.tags || []).join(" "),
        (item.aliases || []).join(" "),
      ].join(" ")
    );
    var s = 0;
    for (var i = 0; i < tokens.length; i++) {
      var t = tokens[i];
      if (!t) continue;
      if (normalize(item.title).indexOf(t) !== -1) s += 6;
      else if (normalize((item.aliases || []).join(" ")).indexOf(t) !== -1) s += 4;
      else if (blob.indexOf(t) !== -1) s += 2;
      else return 0;
    }
    return s;
  }

  function filtered() {
    return catalog.filter(function (item) {
      if (item.status === "draft") return false;
      if (trad && trad.value && item.tradition !== trad.value) return false;
      if (kind && kind.value && item.kind !== kind.value) return false;
      return true;
    });
  }

  function append(item) {
    var li = document.createElement("li");
    var a = document.createElement("a");
    a.href = item.url;
    a.textContent = item.title;
    var meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = (item.kind || "essay") + " · " + (item.tradition || "archive");
    var p = document.createElement("p");
    p.textContent = item.summary || "";
    li.appendChild(a);
    li.appendChild(meta);
    li.appendChild(p);
    results.appendChild(li);
  }

  function render(items, query) {
    results.innerHTML = "";
    if (!ready) {
      status.textContent = "Loading index…";
      return;
    }
    if (!query) {
      status.textContent = "Browse " + items.length + " indexed entries, or type to filter.";
      items.slice(0, 12).forEach(append);
      return;
    }
    if (!items.length) {
      status.textContent =
        "No matches for “" + query + "”. Try another spelling, tradition filter, or clear filters.";
      return;
    }
    status.textContent =
      items.length + " match" + (items.length === 1 ? "" : "es") + " for “" + query + "”.";
    items.forEach(append);
  }

  function run() {
    var q = input.value.trim();
    var tokens = normalize(q).split(/\s+/).filter(Boolean);
    var pool = filtered();
    if (!tokens.length) {
      render(pool, "");
      return;
    }
    var ranked = pool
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
      catalog = (data.items || []).filter(function (i) {
        return i.status !== "draft";
      });
      ready = true;
      var params = new URLSearchParams(window.location.search);
      if (params.get("q")) input.value = params.get("q");
      run();
    })
    .catch(function () {
      status.textContent = "Search index could not be loaded.";
    });

  input.addEventListener("input", run);
  if (trad) trad.addEventListener("change", run);
  if (kind) kind.addEventListener("change", run);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      input.value = "";
      run();
    }
  });
})();
