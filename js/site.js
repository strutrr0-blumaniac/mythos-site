/* Mythos Learn: one small script. Every feature is guarded and the pages read without it. */
(function () {
  "use strict";
  var doc = document;
  function $(sel, root) { return (root || doc).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(sel)); }

  /* ---- mobile navigation: overlay with focus containment ---- */
  (function () {
    var toggle = $(".nav-toggle");
    var nav = $("#site-nav");
    if (!toggle || !nav) return;
    var label = $(".nav-toggle-text", toggle);
    var mq = window.matchMedia("(max-width: 47.99rem)");
    var outside = $all("main, .site-footer, .preview-flag, .skip-link");

    function setOpen(open, returnFocus) {
      nav.classList.toggle("is-open", open);
      doc.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (label) label.textContent = open ? "Close" : "Menu";
      outside.forEach(function (el) { if (open) el.setAttribute("inert", ""); else el.removeAttribute("inert"); });
      if (open) {
        var mast = $(".masthead");
        if (mast) nav.style.setProperty("--nav-top", Math.max(mast.getBoundingClientRect().bottom, 56) + "px");
        var first = $("a", nav);
        if (first) first.focus();
      } else if (returnFocus) {
        toggle.focus();
      }
    }
    function sync() {
      if (mq.matches) { if (!nav.classList.contains("is-open")) nav.setAttribute("inert", ""); }
      else { nav.removeAttribute("inert"); setOpen(false, false); }
    }
    toggle.addEventListener("click", function () {
      var open = !nav.classList.contains("is-open");
      if (open) nav.removeAttribute("inert");
      setOpen(open, true);
      if (!open && mq.matches) nav.setAttribute("inert", "");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a") && nav.classList.contains("is-open")) { setOpen(false, false); if (mq.matches) nav.setAttribute("inert", ""); }
    });
    doc.addEventListener("keydown", function (e) {
      if (!nav.classList.contains("is-open")) return;
      if (e.key === "Escape") { setOpen(false, true); nav.setAttribute("inert", ""); return; }
      if (e.key !== "Tab") return;
      var items = [$(".wordmark"), toggle].concat($all("a", nav)).filter(Boolean);
      var first = items[0], last = items[items.length - 1];
      if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    if (mq.addEventListener) mq.addEventListener("change", sync); else mq.addListener(sync);
    sync();
  })();

  /* ---- reading progress ---- */
  (function () {
    var bar = $(".progress");
    var prose = $(".prose");
    if (!bar || !prose) return;
    var fill = $("span", bar), ticking = false, last = -1;
    function update() {
      ticking = false;
      var rect = prose.getBoundingClientRect();
      var total = rect.height - window.innerHeight * 0.6;
      var done = Math.min(Math.max(-rect.top + window.innerHeight * 0.4, 0), Math.max(total, 1));
      var pct = total > 0 ? Math.round((done / total) * 100) : 100;
      if (pct === last) return;
      last = pct;
      fill.style.transform = "scaleX(" + pct / 100 + ")";
      bar.setAttribute("aria-valuenow", String(pct));
    }
    function request() { if (!ticking) { ticking = true; window.requestAnimationFrame(update); } }
    window.addEventListener("scroll", request, { passive: true });
    window.addEventListener("resize", request);
    update();
  })();

  /* ---- daily challenge ---- */
  (function () {
    var root = $(".challenge");
    var dataEl = $("#challenge-data");
    if (!root || !dataEl) return;
    var data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
    var status = $("#challenge-status"), reveal = $("#challenge-reveal");
    var buttons = $all(".challenge-choice", root), answered = false;
    buttons.forEach(function (btn) {
      btn.setAttribute("aria-pressed", "false");
      btn.addEventListener("click", function () {
        if (answered) return;
        answered = true;
        var correct = btn.getAttribute("data-choice") === data.answer;
        var rightText = "";
        buttons.forEach(function (b) {
          var isAnswer = b.getAttribute("data-choice") === data.answer;
          var flag = $(".choice-flag", b);
          b.disabled = true;
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
          if (isAnswer) {
            b.classList.add("is-correct");
            rightText = $(".choice-text", b).textContent;
            flag.textContent = b === btn ? "✓ Your answer, correct" : "✓ Correct answer";
          } else if (b === btn) {
            b.classList.add("is-wrong");
            flag.textContent = "✕ Your answer";
          }
        });
        status.textContent = correct ? "Correct." : "Not this time. The answer is: " + rightText + ".";
        $("#challenge-explanation").textContent = data.explanation;
        $("#challenge-source").textContent = "Source: " + data.source;
        reveal.hidden = false;
        reveal.focus({ preventScroll: true });
      });
    });
  })();

  /* ---- discover something ---- */
  (function () {
    var btn = $("#discover-btn"), out = $("#discover-result");
    if (!btn || !out) return;
    var targets = [];
    try { targets = JSON.parse(btn.getAttribute("data-targets") || "[]"); } catch (e) { targets = []; }
    var i = 0;
    btn.addEventListener("click", function () {
      out.textContent = "";
      if (!targets.length) { out.textContent = "Nothing to show yet."; return; }
      var t = targets[i % targets.length];
      i += 1;
      var a = doc.createElement("a");
      a.href = "articles/" + encodeURIComponent(t.essay_id) + ".html";
      a.textContent = t.teaser;
      out.appendChild(a);
      btn.firstChild.textContent = "Show me another ";
    });
  })();

  /* ---- search ---- */
  (function () {
    var input = $("#q"), status = $("#search-status"), results = $("#search-results");
    if (!input || !status || !results) return;
    var clear = $("#search-clear"), reset = $("#search-reset"), suggest = $("#search-suggest");
    var catalog = [], ready = false, failed = false;

    function norm(s) {
      return (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9\s-]/g, " ");
    }
    function checked(name) { var el = $('input[name="' + name + '"]:checked'); return el ? el.value : ""; }
    function score(item, tokens) {
      var title = norm(item.title), alias = norm((item.aliases || []).join(" "));
      var blob = norm([item.tradition, item.summary, (item.tags || []).join(" "), item.label].join(" "));
      var s = 0;
      for (var i = 0; i < tokens.length; i++) {
        var t = tokens[i];
        if (title.indexOf(t) !== -1) s += title.split(" ").indexOf(t) !== -1 ? 8 : 6;
        else if (alias.indexOf(t) !== -1) s += 4;
        else if (blob.indexOf(t) !== -1) s += 2;
        else return 0;
      }
      return s;
    }
    function highlight(el, text, tokens) {
      el.textContent = "";
      if (!tokens.length) { el.textContent = text; return; }
      var plain = norm(text), pos = 0, marks = [];
      tokens.forEach(function (t) {
        var from = 0, at;
        while ((at = plain.indexOf(t, from)) !== -1) { marks.push([at, at + t.length]); from = at + t.length; }
      });
      marks.sort(function (a, b) { return a[0] - b[0]; });
      if (plain.length !== text.length) { el.textContent = text; return; }
      marks.forEach(function (m) {
        if (m[0] < pos) return;
        el.appendChild(doc.createTextNode(text.slice(pos, m[0])));
        var mark = doc.createElement("mark");
        mark.textContent = text.slice(m[0], m[1]);
        el.appendChild(mark);
        pos = m[1];
      });
      el.appendChild(doc.createTextNode(text.slice(pos)));
    }
    function row(item, tokens) {
      var li = doc.createElement("li");
      li.className = item.thumb ? "entry entry--thumb" : "entry";
      var a = doc.createElement("a");
      a.href = item.url;
      if (item.thumb) {
        var frame = doc.createElement("span");
        frame.className = "entry-thumb";
        var img = doc.createElement("img");
        img.src = item.thumb; img.alt = ""; img.loading = "lazy"; img.width = 400; img.height = 400;
        frame.appendChild(img);
        a.appendChild(frame);
      }
      var label = doc.createElement("p");
      label.className = "label";
      label.textContent = item.label + " · " + item.tradition;
      var h = doc.createElement("h3");
      highlight(h, item.title, tokens);
      var p = doc.createElement("p");
      highlight(p, item.summary || "", tokens);
      a.appendChild(label); a.appendChild(h); a.appendChild(p);
      if (item.minutes) {
        var min = doc.createElement("span");
        min.className = "meta entry-min";
        min.textContent = item.minutes + " min";
        a.appendChild(min);
      }
      li.appendChild(a);
      return li;
    }
    function run() {
      var q = input.value.trim();
      var tokens = norm(q).split(/\s+/).filter(Boolean);
      var trad = checked("tradition"), kind = checked("kind");
      var filtered = !!(trad || kind);
      if (clear) clear.hidden = !q;
      if (reset) reset.hidden = !filtered;
      results.textContent = "";
      if (failed) { status.textContent = "The search index could not be loaded. Browse the essays or traditions instead."; return; }
      if (!ready) { status.textContent = "Loading the index…"; return; }
      var pool = catalog.filter(function (item) {
        return (!trad || item.tradition === trad) && (!kind || item.kind === kind);
      });
      var hits = pool;
      if (tokens.length) {
        hits = pool.map(function (item) { return { item: item, s: score(item, tokens) }; })
          .filter(function (r) { return r.s > 0; })
          .sort(function (a, b) { return b.s - a.s; })
          .map(function (r) { return r.item; });
      }
      var scope = (kind ? " in " + ($('input[name="kind"]:checked').parentNode.textContent.trim().toLowerCase()) : "") + (trad ? " · " + trad : "");
      if (!tokens.length && !filtered) {
        status.textContent = catalog.length + " entries in the archive. Type to search, or narrow by tradition and type.";
        if (suggest) suggest.hidden = false;
        return;
      }
      if (!hits.length) {
        status.textContent = tokens.length
          ? "Nothing matches “" + q + "”" + scope + ". Check the spelling, try a single word, or reset the filters."
          : "Nothing is filed under that combination yet.";
        if (suggest) suggest.hidden = false;
        return;
      }
      if (suggest) suggest.hidden = true;
      status.textContent = hits.length + (hits.length === 1 ? " result" : " results") + (tokens.length ? " for “" + q + "”" : "") + scope;
      hits.forEach(function (item) { results.appendChild(row(item, tokens)); });
    }
    function syncUrl() {
      if (!window.history || !history.replaceState) return;
      var q = input.value.trim();
      history.replaceState(null, "", q ? "?q=" + encodeURIComponent(q) : window.location.pathname);
    }
    var form = input.form;
    if (form) form.addEventListener("submit", function (e) { e.preventDefault(); run(); syncUrl(); });
    input.addEventListener("input", function () { run(); syncUrl(); });
    $all('.filters input').forEach(function (el) { el.addEventListener("change", run); });
    if (clear) clear.addEventListener("click", function () { input.value = ""; run(); syncUrl(); input.focus(); });
    if (reset) reset.addEventListener("click", function () {
      $all('.filters input[value=""]').forEach(function (el) { el.checked = true; });
      run();
      input.focus();
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && input.value) { input.value = ""; run(); syncUrl(); }
    });
    var params = new URLSearchParams(window.location.search);
    if (params.get("q")) input.value = params.get("q");
    run();
    fetch("content/catalog.json", { credentials: "same-origin" })
      .then(function (r) { if (!r.ok) throw new Error("catalog"); return r.json(); })
      .then(function (data) {
        catalog = (data.items || []).filter(function (i) { return i.status === "published"; });
        ready = true;
        run();
      })
      .catch(function () { failed = true; run(); });
  })();
})();
