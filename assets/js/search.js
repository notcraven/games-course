/* Course search: loads assets/js/search-index.json (built by tools/search_index.py) and
   matches every word of the query, ignoring case, accents, and curly quotes. */
(function () {
  "use strict";
  const page = document.querySelector("[data-search]");
  if (!page) return;
  const form = page.querySelector("[data-search-form]");
  const input = page.querySelector("#sq");
  const status = page.querySelector("[data-search-status]");
  const list = page.querySelector("[data-search-results]");
  const MAX = 40;
  const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "")
    .replace(/[‘’]/g, "'").replace(/[“”]/g, '"');
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let index = null;

  // Highlight every query word in s (s is plain text; the result is safe HTML).
  function mark(s, words) {
    const n = norm(s);
    const hits = [];
    words.forEach((w) => { let i = n.indexOf(w); while (i !== -1) { hits.push([i, i + w.length]); i = n.indexOf(w, i + w.length); } });
    hits.sort((a, b) => a[0] - b[0]);
    let out = "", at = 0;
    hits.forEach(([a, b]) => { if (a < at) return; out += esc(s.slice(at, a)) + "<mark>" + esc(s.slice(a, b)) + "</mark>"; at = b; });
    return out + esc(s.slice(at));
  }

  function snippet(x, words) {
    const n = norm(x);
    let pos = Math.min(...words.map((w) => { const i = n.indexOf(w); return i === -1 ? Infinity : i; }));
    if (!isFinite(pos)) pos = 0;
    let start = Math.max(0, pos - 90);
    if (start > 0) { const sp = x.indexOf(" ", start); start = sp === -1 ? start : sp + 1; }
    let end = Math.min(x.length, start + 260);
    if (end < x.length) { const sp = x.lastIndexOf(" ", end); end = sp > start ? sp : end; }
    return (start > 0 ? "… " : "") + mark(x.slice(start, end), words) + (end < x.length ? " …" : "");
  }

  function run(q) {
    const words = [...new Set(norm(q).split(/[^a-z0-9'-]+/).filter((w) => w.length > 1 || /\d/.test(w)))];
    list.innerHTML = "";
    if (!words.length) { status.textContent = q.trim() ? "Type at least two letters." : ""; return; }
    const phrase = norm(q.trim());
    const results = [];
    index.forEach((e) => {
      const t = norm(e.t), x = norm(e.x);
      if (!words.every((w) => t.includes(w) || x.includes(w))) return;
      let score = 0;
      words.forEach((w) => {
        if (t.includes(w)) score += 12;
        let i = x.indexOf(w), c = 0;
        while (i !== -1 && c < 20) { c++; i = x.indexOf(w, i + w.length); }
        score += c;
      });
      if (words.length > 1 && (t + " " + x).includes(phrase)) score += 15;
      if (e.u.startsWith("glossary")) score += 3;
      results.push([score, e]);
    });
    results.sort((a, b) => b[0] - a[0]);
    const shown = results.slice(0, MAX);
    status.textContent = results.length
      ? `${results.length} result${results.length === 1 ? "" : "s"} for “${q.trim()}”${results.length > MAX ? `. Showing the top ${MAX}.` : "."}`
      : `No results for “${q.trim()}”. Try fewer or different words.`;
    list.innerHTML = shown.map(([, e]) =>
      `<li class="search-hit"><a href="${esc(e.u)}">${mark(e.t, words)}</a>` +
      `<p class="search-where">${esc(e.w)}</p><p class="search-snip">${snippet(e.x, words)}</p></li>`).join("");
  }

  function go(q, push) {
    if (push) { try { history.replaceState(null, "", "?q=" + encodeURIComponent(q)); } catch (e) { /* ignore */ } }
    if (index) { run(q); return; }
    status.textContent = "Loading the search index…";
    fetch("assets/js/search-index.json").then((r) => r.json()).then((data) => { index = data; run(input.value); })
      .catch(() => { status.textContent = "Search couldn’t load. Check your connection and try again."; });
  }

  form.addEventListener("submit", (ev) => { ev.preventDefault(); go(input.value, true); });
  let t;
  input.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => go(input.value, true), 250); });
  const q = new URLSearchParams(location.search).get("q");
  if (q) { input.value = q; go(q, false); }
})();
