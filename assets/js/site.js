/* Co-op Mode: progress, checks, practice, quiz, notes, glossary search.
   Everything is stored in this browser only. */
{
  const STEPS = window.BA_STEPS || {};
  const PKEY = "gwt-progress-v1";

  const store = {
    get(k, fallback) {
      try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : fallback; }
      catch (e) { return fallback; }
    },
    set(k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); return true; }
      catch (e) { return false; }
    }
  };
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

  /* ---------- progress ---------- */
  let progress = store.get(PKEY, {});
  const isDone = (k) => !!progress[k];
  const setDone = (k, v) => { if (v) progress[k] = true; else delete progress[k]; store.set(PKEY, progress); paint(); };
  /* Partial progress: steps the learner has opened, and the exact place they were last. */
  const started = store.get("gwt-started-v1", {});
  const isStarted = (k) => !!started[k] && !isDone(k);
  const markStarted = (k) => { if (!started[k]) { started[k] = true; store.set("gwt-started-v1", started); } };
  const setLast = (step, screen, total) => store.set("gwt-last", { step, screen: screen || null, total: total || null });
  const lastPlace = () => { const l = store.get("gwt-last", null); return l && l.step && !isDone(l.step) ? l : null; };
  const placeHref = (l) => l.step.split("/")[1] + ".html" + (l.screen ? "#s" + l.screen : "");
  const placeText = (l) => ((window.BA_TITLES || {})[l.step] || "your last step")
    + (l.screen && l.total > 1 ? `, section ${l.screen} of ${l.total}` : "");
  const canStore = (() => { try { localStorage.setItem("gwt-test", "1"); localStorage.removeItem("gwt-test"); return true; } catch (e) { return false; } })();

  function paint() {
    $$("[data-step]").forEach((el) => {
      el.classList.toggle("is-done", isDone(el.dataset.step));
      el.classList.toggle("is-started", isStarted(el.dataset.step));
    });
    $$("[data-progress]").forEach((el) => {
      const steps = STEPS[el.dataset.progress] || [];
      const n = steps.filter(isDone).length;
      const bar = el.firstElementChild;
      if (bar) bar.style.width = steps.length ? (100 * n / steps.length) + "%" : "0";
    });
    $$("[data-progress-text]").forEach((el) => {
      const steps = STEPS[el.dataset.progressText] || [];
      el.textContent = steps.filter(isDone).length + " of " + steps.length;
    });
    $$("[data-complete]").forEach((b) => {
      const done = isDone(b.dataset.complete);
      b.textContent = done ? "Completed ✓" : b.dataset.label;
      const undo = b.nextElementSibling;
      if (undo && undo.matches("[data-undo-complete]")) undo.hidden = !done;
    });
    $$("[data-resume-module]").forEach((a) => {
      const steps = STEPS[a.dataset.resumeModule] || [];
      const next = steps.find((k) => !isDone(k));
      const here = lastPlace();
      if (here && here.step.startsWith(a.dataset.resumeModule + "/")) {
        a.href = placeHref(here);
        a.textContent = "Continue: " + placeText(here);
        return;
      }
      if (!steps.some((k) => isDone(k) || started[k])) return;
      if (next) {
        const slug = next.split("/")[1];
        a.href = slug + ".html";
        const step = $(`.steps [data-step="${next}"] .step-t`);
        a.textContent = "Continue: " + (step ? step.textContent.trim() : "next step");
      } else {
        a.href = "index.html";
        a.textContent = "Module complete. Review anytime";
      }
    });
    /* Home page button: new learners start Module 1; returning learners pick up where they are. */
    $$("[data-resume]").forEach((a) => {
      const note = $("[data-resume-note]");
      const titles = window.BA_TITLES || {}, mods = window.BA_MODS || {};
      const order = Object.keys(STEPS).sort();
      const num = (slug) => String(+slug);
      const used = (k) => isDone(k) || !!started[k];
      const touched = order.filter((m) => STEPS[m].some(used));
      if (!touched.length) return;
      const current = order.find((m) => STEPS[m].some(used) && !STEPS[m].every(isDone));
      const fresh = order.find((m) => !STEPS[m].some(used));
      const here = lastPlace();
      let text, href, msg;
      if (here) {
        text = "Continue Module " + num(here.step.split("/")[0]);
        href = "modules/" + here.step.split("/")[0] + "/" + placeHref(here);
        msg = "Pick up at " + placeText(here) + ".";
      } else if (current) {
        const next = STEPS[current].find((k) => !isDone(k));
        text = "Continue Module " + num(current);
        href = "modules/" + next + ".html";
        msg = "Pick up at " + (titles[next] || "your next step") + ".";
      } else if (fresh) {
        text = "Start Module " + num(fresh);
        href = "modules/" + fresh + "/index.html";
        msg = "Next up: " + (mods[fresh] || "Module " + num(fresh)) + ".";
      } else {
        text = "See your progress";
        href = "progress.html";
        msg = "You’ve completed every module available so far. New modules are added as they’re built.";
      }
      a.textContent = text;
      a.href = href;
      if (note) { note.textContent = msg; note.hidden = false; }
    });
  }

  /* The main button only ever marks complete, so clicking it after the lesson completed itself can't undo it.
     Undoing is a separate, smaller button that appears once something is complete. */
  $$("[data-complete]").forEach((b) => {
    b.dataset.label = b.textContent;
    b.removeAttribute("aria-pressed");
    const k = b.dataset.complete;
    const msg = () => b.parentElement.querySelector(".complete-msg");
    const undo = document.createElement("button");
    undo.type = "button";
    undo.className = "linkish undo-complete";
    undo.dataset.undoComplete = k;
    undo.textContent = "Mark as not complete";
    undo.hidden = true;
    b.after(undo);
    b.addEventListener("click", () => {
      const was = isDone(k);
      setDone(k, true);
      const m = msg();
      if (m) m.textContent = was ? "Already marked complete. Use Next below to keep going." : "Saved. Use Next below to keep going.";
    });
    undo.addEventListener("click", () => {
      setDone(k, false);
      const m = msg();
      if (m) m.textContent = "Marked as not complete.";
      b.focus();
    });
  });

  /* ---------- single questions and practice scenarios ---------- */
  $$("[data-question]").forEach((form) => {
    const showAll = $("[data-show-all]", form);
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const picked = $("input:checked", form);
      const fbs = $$("[data-fb]", form);
      $$(".opt", form).forEach((o) => o.classList.remove("is-right", "is-wrong"));
      fbs.forEach((f) => (f.hidden = true));
      let hint = $(".fb-hint", form);
      if (!picked) {
        if (!hint) { hint = document.createElement("p"); hint.className = "fb fb-hint"; $(".fb-wrap", form).append(hint); }
        hint.hidden = false; hint.textContent = "Choose an option first.";
        return;
      }
      if (hint) hint.hidden = true;
      const right = $("input[data-correct]", form);
      right.closest(".opt").classList.add("is-right");
      if (picked !== right) picked.closest(".opt").classList.add("is-wrong");
      fbs.forEach((f) => (f.style.order = ""));
      fbs[+picked.value].style.order = "-1";
      fbs[+picked.value].hidden = false;
      if (picked !== right) fbs[+right.value].hidden = false;
      if (showAll) showAll.hidden = false;
    });
    if (showAll) showAll.addEventListener("click", () => {
      $$("[data-fb]", form).forEach((f) => (f.hidden = false));
      showAll.hidden = true;
    });
  });

  /* feedback link: report the exact address, including the lesson section (#sN) */
  $$("a[data-feedback]").forEach((a) => {
    const built = a.dataset.feedback;
    a.addEventListener("click", () => {
      a.href = a.href.replace(encodeURIComponent(built).replace(/%2F/g, "/"), encodeURIComponent(location.href));
    });
  });

  /* ---------- Appendix E: advocacy self-assessment (saved as gwt-advocacy) ---------- */
  const adv = $("[data-adv]");
  if (adv) {
    const KEY = "gwt-advocacy";
    let saved = store.get(KEY, { rate: {}, pri: {}, fields: {} });
    const rates = $$("[data-adv-rate]", adv), pris = $$("[data-adv-pri]", adv), fields = $$("[data-adv-field]", adv);
    const advStatus = $("[data-adv-status]", adv);
    rates.forEach((r) => { if (saved.rate[r.name] === r.value) r.checked = true; });
    pris.forEach((c) => { c.checked = !!saved.pri[c.name]; });
    fields.forEach((f) => { if (saved.fields[f.dataset.advField] != null) f.value = saved.fields[f.dataset.advField]; });
    const save = () => store.set(KEY, saved);
    function tally() {
      const tot = { not: 0, dev: 0, con: 0, pri: 0 };
      $$("[data-adv-section]", adv).forEach((sec) => {
        const n = sec.dataset.advSection, t = { not: 0, dev: 0, con: 0, pri: 0, answered: 0 };
        $$("[data-adv-rate]:checked", sec).forEach((r) => { t[r.value]++; t.answered++; });
        t.pri = $$("[data-adv-pri]:checked", sec).length;
        const tl = $(`[data-adv-tally="${n}"]`, adv), row = $(`[data-adv-row="${n}"]`, adv);
        Object.keys(t).forEach((k) => { $$(`[data-t="${k}"]`, tl).forEach((x) => (x.textContent = t[k])); if (row) $$(`[data-t="${k}"]`, row).forEach((x) => (x.textContent = t[k])); });
        ["not", "dev", "con", "pri"].forEach((k) => (tot[k] += t[k]));
      });
      const tr = $('[data-adv-row="total"]', adv);
      Object.keys(tot).forEach((k) => $$(`[data-t="${k}"]`, tr).forEach((x) => (x.textContent = tot[k])));
      const list = $("[data-adv-pri-list]", adv), checked = $$("[data-adv-pri]:checked", adv);
      list.innerHTML = "";
      checked.forEach((c) => {
        const li = document.createElement("li");
        const sec = $(`[data-adv-section="${c.dataset.sec}"] h2`, adv);
        li.textContent = c.dataset.item;
        const sm = document.createElement("small"); sm.textContent = " " + (sec ? sec.textContent.replace(/^Section \d+\s*/, "") : "");
        li.append(sm); list.append(li);
      });
      $("[data-adv-pri-none]", adv).hidden = checked.length > 0;
      if (checked.length > 5) advStatus.textContent = `You’ve marked ${checked.length} priorities. Consider narrowing to the ones that matter most right now.`;
      else if (advStatus.textContent.startsWith("You’ve marked")) advStatus.textContent = "";
    }
    rates.forEach((r) => r.addEventListener("change", () => { saved.rate[r.name] = r.value; save(); tally(); }));
    pris.forEach((c) => c.addEventListener("change", () => { if (c.checked) saved.pri[c.name] = true; else delete saved.pri[c.name]; save(); tally(); }));
    fields.forEach((f) => f.addEventListener("input", () => { saved.fields[f.dataset.advField] = f.value; save(); }));
    $("[data-adv-print]", adv).addEventListener("click", () => window.print());
    const clr = $("[data-adv-clear]", adv), clrLabel = clr.textContent;
    let armed = false;
    clr.addEventListener("click", () => {
      if (!armed) { armed = true; clr.textContent = "Click again to clear"; return; }
      armed = false; clr.textContent = clrLabel;
      saved = { rate: {}, pri: {}, fields: {} };
      try { localStorage.removeItem(KEY); } catch (e) { /* ignore */ }
      rates.forEach((r) => (r.checked = false)); pris.forEach((c) => (c.checked = false)); fields.forEach((f) => (f.value = ""));
      tally(); advStatus.textContent = "All answers cleared.";
    });
    tally();
  }

  /* ---------- final assessment status (home and My progress) ---------- */
  $$("[data-final-status]").forEach((el) => {
    const best = store.get("gwt-quiz-final", null);
    el.textContent = isDone("final") ? `Passed. Your best score is ${Number(best)}%.`
      : best !== null ? `Your best score so far is ${Number(best)}%. You need 80% to pass.` : "Not taken yet.";
  });

  /* ---------- knowledge check ---------- */
  $$("[data-quiz]").forEach((form) => {
    const result = $(".quiz-result", form);
    const retake = $("[data-retake]", form);
    const pass = +form.dataset.pass || 80;
    const best = store.get("gwt-quiz-" + form.dataset.key, null);
    if (best !== null) result.innerHTML = `<p>Your best score so far: ${Number(best)}%.</p>`;
    // Long forms (the final assessment) keep unsubmitted answers so a learner can stop partway.
    const ansKey = form.hasAttribute("data-save-answers") ? "gwt-answers-" + form.dataset.key : null;
    if (ansKey) {
      const saved = store.get(ansKey, {});
      for (const [name, val] of Object.entries(saved)) {
        const el = form.querySelector(`input[name="${CSS.escape(name)}"][value="${CSS.escape(String(val))}"]`);
        if (el) el.checked = true;
      }
      form.addEventListener("change", (ev) => {
        if (ev.target.type !== "radio") return;
        const cur = store.get(ansKey, {}); cur[ev.target.name] = ev.target.value; store.set(ansKey, cur);
      });
    }

    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const qs = $$("[data-qz]", form);
      const missing = qs.filter((q) => !$("input:checked", q));
      if (missing.length) {
        result.className = "quiz-result";
        result.textContent = `${missing.length} question${missing.length > 1 ? "s" : ""} still unanswered. Answer every question, then submit.`;
        const first = $("input", missing[0]);
        if (first) first.focus();
        return;
      }
      let right = 0;
      qs.forEach((q) => {
        const picked = $("input:checked", q);
        const correct = $("input[data-correct]", q);
        const ok = picked === correct;
        if (ok) right++;
        correct.closest(".opt").classList.add("is-right");
        if (!ok) picked.closest(".opt").classList.add("is-wrong");
        const ex = $(".qz-ex", q);
        ex.hidden = false;
        ex.classList.toggle("fb-wrong", !ok);
        $("[data-verdict]", q).textContent = ok ? "Correct." : "Not quite.";
        $$("input", q).forEach((i) => (i.disabled = true));
      });
      const pct = Math.round((100 * right) / qs.length);
      const passed = pct >= pass;
      const prevBest = store.get("gwt-quiz-" + form.dataset.key, 0);
      store.set("gwt-quiz-" + form.dataset.key, Math.max(prevBest, pct));
      if (passed) setDone(form.dataset.key, true);
      if (ansKey) { try { localStorage.removeItem(ansKey); } catch (e) { /* ignore */ } }
      result.className = "quiz-result" + (passed ? " pass" : "");
      result.innerHTML = `<strong>${right} of ${qs.length} (${pct}%)</strong>` +
        (passed ? (form.dataset.passMsg || "You passed. This module's knowledge check is marked complete.")
                : `You need ${pass}% to pass. Review the explanations below each question, then retake.`);
      $("button[type=submit]", form).hidden = true;
      retake.hidden = false;
      result.focus();
    });

    form.addEventListener("reset", () => {
      $$(".opt", form).forEach((o) => o.classList.remove("is-right", "is-wrong"));
      $$(".qz-ex", form).forEach((e) => (e.hidden = true));
      $$("input", form).forEach((i) => (i.disabled = false));
      result.className = "quiz-result"; result.textContent = "";
      $("button[type=submit]", form).hidden = false;
      retake.hidden = true;
      window.scrollTo({ top: form.offsetTop - 90 });
    });
  });

  /* ---------- reflection notes ---------- */
  $$("[data-reflect]").forEach((sec) => {
    const key = "gwt-notes-" + sec.dataset.reflect;
    const status = $(".rq-status", sec);
    const areas = $$("textarea[data-note]", sec);
    let notes = store.get(key, {});
    let timer;
    areas.forEach((t) => {
      t.value = notes[t.dataset.note] || "";
      t.addEventListener("input", () => {
        notes[t.dataset.note] = t.value;
        clearTimeout(timer);
        timer = setTimeout(() => {
          status.textContent = store.set(key, notes) ? "Notes saved in this browser." : "This browser isn't allowing saved notes. Copy them before you leave.";
        }, 500);
      });
    });
    const asText = () => {
      const title = $("h1").textContent.trim();
      const mod = $(".mod-nav-t") ? $(".mod-nav-t").textContent.trim() : "";
      return `Co-op Mode · ${mod}\nReflection notes\n\n` + areas.map((t, i) =>
        `${i + 1}. ${t.dataset.q}\n\n${t.value.trim() || "(no notes)"}\n`).join("\n");
    };
    $("[data-notes-copy]", sec).addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(asText()); status.textContent = "Copied to your clipboard."; }
      catch (e) { status.textContent = "Copy isn't available here. Select the text in each box to copy it."; }
    });
    $("[data-notes-download]", sec).addEventListener("click", () => {
      try {
        const blob = new Blob([asText()], { type: "text/plain" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `co-op-mode-module-${sec.dataset.reflect}-notes.txt`;
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        status.textContent = "Download started.";
      } catch (e) { status.textContent = "Download isn't available here. Use Copy instead."; }
    });
    const clr = $("[data-notes-clear]", sec);
    let armed = false;
    clr.addEventListener("click", () => {
      if (!armed) { armed = true; clr.textContent = "Click again to clear all notes"; status.textContent = ""; return; }
      armed = false; clr.textContent = "Clear notes";
      notes = {}; store.set(key, notes); areas.forEach((t) => (t.value = ""));
      status.textContent = "Notes cleared.";
    });
    clr.addEventListener("blur", () => { armed = false; clr.textContent = "Clear notes"; });
  });

  /* ---------- glossary search ---------- */
  const q = $("#gl-q");
  if (q) {
    const entries = $$("[data-gl]");
    const groups = $$(".gl-group");
    const count = $("[data-gl-count]");
    const none = $(".gl-none");
    entries.forEach((e) => (e.dataset.text = e.textContent.toLowerCase()));
    const run = () => {
      const term = q.value.trim().toLowerCase();
      let n = 0;
      entries.forEach((e) => {
        const hit = !term || e.dataset.text.includes(term);
        e.hidden = !hit;
        if (hit) n++;
      });
      groups.forEach((g) => (g.hidden = !$$("[data-gl]", g).some((e) => !e.hidden)));
      count.textContent = n;
      none.hidden = n > 0;
    };
    q.addEventListener("input", run);
  }


  /* ---------- games database filters ---------- */
  const gmTools = $("[data-gm-tools]");
  if (gmTools) {
    gmTools.hidden = false;
    const gq = $("#gm-q"), gcat = $("#gm-cat"), gskill = $("#gm-skill");
    const cards = $$("[data-gm]");
    const ggroups = $$(".gm-group");
    const gcount = $("[data-gm-count]");
    const gnone = $(".gm-none");
    const greset = $("[data-gm-reset]");
    cards.forEach((c) => (c.dataset.text = c.textContent.toLowerCase()));
    const grun = () => {
      const term = gq.value.trim().toLowerCase();
      const cat = gcat.value, skill = gskill.value;
      let n = 0;
      ggroups.forEach((g) => {
        const catOk = !cat || g.dataset.gmCat === cat;
        let shown = 0;
        $$("[data-gm]", g).forEach((c) => {
          const hit = catOk && (!term || c.dataset.text.includes(term)) &&
            (!skill || c.dataset.themes.split(" ").includes(skill));
          c.hidden = !hit;
          if (hit) shown++;
        });
        g.hidden = shown === 0;
        n += shown;
      });
      gcount.textContent = n;
      gnone.hidden = n > 0;
      greset.hidden = !(term || cat || skill);
    };
    gq.addEventListener("input", grun);
    gcat.addEventListener("change", grun);
    gskill.addEventListener("change", grun);
    greset.addEventListener("click", () => {
      gq.value = ""; gcat.value = ""; gskill.value = "";
      grun();
      gq.focus();
    });
    // Links from site search land on one game; re-scroll once the layout has settled.
    const gtarget = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (gtarget && gtarget.matches("[data-gm]")) {
      const goThere = () => gtarget.scrollIntoView();
      requestAnimationFrame(goThere);
      window.addEventListener("load", goThere, { once: true });
    }
  }

  /* ---------- reading settings ---------- */
  const RS_KEY = "gwt-reading";
  const rsDefaults = { theme: "dark", size: "md", spacing: "md", width: "md", focus: "off" };
  let rs = Object.assign({}, rsDefaults, store.get(RS_KEY, {}));
  const html = document.documentElement;
  const applyRS = () => {
    for (const k in rsDefaults) {
      if (rs[k] === rsDefaults[k]) html.removeAttribute("data-rs-" + k);
      else html.setAttribute("data-rs-" + k, rs[k]);
    }
    const saved = {};
    for (const k in rs) if (rs[k] !== rsDefaults[k]) saved[k] = rs[k];
    store.set(RS_KEY, saved);
    updateFocus();
  };
  // Dark / light toggle in the header (the other reading settings stay in the panel)
  const themeBtn = $("[data-theme-toggle]");
  const syncTheme = () => {
    if (!themeBtn) return;
    const toLight = rs.theme !== "light";
    const label = toLight ? "Light mode" : "Dark mode";
    $("[data-theme-label]", themeBtn).textContent = label;
    themeBtn.setAttribute("aria-label", "Switch to " + label.toLowerCase());
    themeBtn.title = label;
    themeBtn.dataset.to = toLight ? "light" : "dark";
  };
  if (themeBtn) {
    themeBtn.hidden = false;
    syncTheme();
    themeBtn.addEventListener("click", () => { rs.theme = rs.theme === "light" ? "dark" : "light"; applyRS(); syncTheme(); });
  }
  const rsBtn = $("[data-rs-toggle]");
  const rsPanel = $("#rs-panel");
  if (rsBtn && rsPanel) {
    rsBtn.hidden = false;
    const syncInputs = () => {
      ["size", "spacing", "width"].forEach((k) => {
        const inp = $(`input[name="rs-${k}"][value="${rs[k]}"]`, rsPanel);
        if (inp) inp.checked = true;
      });
      $('input[name="rs-focus"]', rsPanel).checked = rs.focus === "on";
    };
    const open = (v) => {
      rsPanel.hidden = !v;
      rsBtn.setAttribute("aria-expanded", v ? "true" : "false");
      if (v) { syncInputs(); const first = $("input:checked", rsPanel); if (first) first.focus(); }
    };
    rsBtn.addEventListener("click", () => open(rsPanel.hidden));
    $("[data-rs-close]", rsPanel).addEventListener("click", () => { open(false); rsBtn.focus(); });
    $("[data-rs-reset]", rsPanel).addEventListener("click", () => { rs = Object.assign({}, rsDefaults, { theme: rs.theme }); syncInputs(); applyRS(); });
    rsPanel.addEventListener("change", (e) => {
      const n = e.target.name;
      if (n === "rs-focus") rs.focus = e.target.checked ? "on" : "off";
      else if (n && n.startsWith("rs-")) rs[n.slice(3)] = e.target.value;
      applyRS();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !rsPanel.hidden) { open(false); rsBtn.focus(); }
    });
    document.addEventListener("click", (e) => {
      if (!rsPanel.hidden && !rsPanel.contains(e.target) && !rsBtn.contains(e.target)) open(false);
    });
  }

  /* ---------- focus mode: dim all but the block at the reading line ---------- */
  let focusRaf = 0;
  function updateFocus() {
    const proses = $$(".prose");
    proses.forEach((p) => { p.classList.remove("has-focus"); $$(".is-focus", p).forEach((e) => e.classList.remove("is-focus")); });
    if (html.getAttribute("data-rs-focus") !== "on") return;
    const line = window.innerHeight * 0.4;
    let best = null, bestD = Infinity;
    proses.forEach((p) => {
      const blocks = $$(":scope > .screen:not([hidden]) > *, :scope > :not(.screen)", p)
        .filter((b) => !/^H[23]$/.test(b.tagName) && b.offsetParent !== null);
      blocks.forEach((b) => {
        const r = b.getBoundingClientRect();
        const d = r.top <= line && r.bottom >= line ? 0 : Math.min(Math.abs(r.top - line), Math.abs(r.bottom - line));
        if (d < bestD) { bestD = d; best = b; }
      });
    });
    if (best) { best.classList.add("is-focus"); best.closest(".prose").classList.add("has-focus"); }
  }
  const queueFocus = () => { cancelAnimationFrame(focusRaf); focusRaf = requestAnimationFrame(updateFocus); };
  window.addEventListener("scroll", queueFocus, { passive: true });
  window.addEventListener("resize", queueFocus);
  document.addEventListener("focusin", (e) => {
    if (html.getAttribute("data-rs-focus") !== "on") return;
    const b = e.target.closest(".prose .screen > *, .reading .prose > *");
    if (b) { $$(".is-focus").forEach((x) => x.classList.remove("is-focus")); b.classList.add("is-focus"); b.closest(".prose").classList.add("has-focus"); }
  });

  /* ---------- listen: recorded narration (Kokoro "Heart"), with the device voice as backup ---------- */
  // Each readable block carries data-tts="<id>" (added at build time, see tools/narration.py).
  // If assets/audio/<id>.mp3 exists (listed in BA_AUDIO), it plays; otherwise the device voice reads it.
  const listen = $("[data-listen]");
  const hasSynth = "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
  if (listen && ($$("[data-tts]").length)) {
    const AUD = new Set(window.BA_AUDIO || []);
    const idxScript = $('script[src*="audio-index.js"]');
    const audioBase = idxScript ? new URL("../audio/", idxScript.src).href : "assets/audio/";
    const synth = hasSynth ? window.speechSynthesis : null;
    const player = new Audio(); player.preload = "auto";
    const prefetch = new Audio(); prefetch.preload = "auto";
    const play = $("[data-listen-play]", listen);
    const stopBtn = $("[data-listen-stop]", listen);
    const rateSel = $("[data-listen-rate]", listen);
    const status = $("[data-listen-status]", listen);
    const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const iosNote = $("[data-listen-ios]", listen);
    const allRecorded = $$("[data-tts]").every((el) => AUD.has(el.dataset.tts));
    if (!allRecorded && !hasSynth) { /* nothing to fall back on */ }
    listen.hidden = false;
    if (iosNote && isIOS && !allRecorded) iosNote.hidden = false;   // silent mode only mutes the device voice
    rateSel.value = String(store.get("gwt-listen-rate", "1"));
    const rate = () => parseFloat(rateSel.value) || 1;
    rateSel.addEventListener("change", () => { store.set("gwt-listen-rate", rateSel.value); player.playbackRate = rate(); });

    // Keep playing: at the end of a section, go on to the next section, then the next lesson.
    const lessonEl = $("[data-lesson]");
    const autoWrap = $("[data-listen-auto-wrap]", listen);
    const autoBox = $("[data-listen-auto]", listen);
    if (lessonEl && autoWrap) {
      autoWrap.hidden = false;
      autoBox.checked = !!store.get("gwt-listen-auto", false);
      autoBox.addEventListener("change", () => store.set("gwt-listen-auto", autoBox.checked));
    }
    const autoOn = () => !!(lessonEl && autoBox && autoBox.checked);
    const nextLessonLink = () => {
      const a = $(".pager-next");
      return a && /lesson-\d+\.html$/.test(a.getAttribute("href")) ? a : null;
    };
    function advance() {
      if (!autoOn()) return false;
      const cur = +lessonEl.dataset.cur || 0, total = +lessonEl.dataset.total || 1;
      if (lessonEl.classList.contains("is-step") && cur < total) {
        const my = ++gen;
        document.dispatchEvent(new CustomEvent("ba:section", { detail: cur + 1 }));
        setTimeout(() => { if (my !== gen || state !== "playing") return; build(); qi = 0; speakNext(); }, 350);
        return true;
      }
      const link = nextLessonLink();
      if (link) {
        gen++;
        try { sessionStorage.setItem("gwt-autoplay", String(Date.now())); } catch (e) { /* ignore */ }
        status.textContent = "Going on to the next lesson…";
        window.location.href = link.href;
        return true;
      }
      status.textContent = "That’s the last lesson in this module. The next step is on screen when you’re ready.";
      return false;
    }
    function mediaInfo() {
      if (!("mediaSession" in navigator) || !window.MediaMetadata) return;
      const h1 = $("h1"), sec = $$("[data-screen]").find((sc) => !sc.hidden);
      const sh = sec && $("h2, h3", sec);
      try {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: sh ? sh.textContent.trim() : (h1 ? h1.textContent.trim() : document.title),
          artist: "Co-op Mode", album: h1 ? h1.textContent.trim() : "" });
      } catch (e) { /* ignore */ }
    }
    let state = "idle", queue = [], qi = 0, current = null, gen = 0, alive = null, watchdog = null;
    const sentences = (t) => (t.match(/[^.!?…]+[.!?…]+[”"’)]*\s*|[^.!?…]+$/g) || [t]).map((x) => x.trim()).filter(Boolean);
    function regions() {
      const r = $$("[data-listen-read]");
      if (r.length) return r;
      return $$("[data-screen]").filter((sc) => !sc.hidden && sc.offsetParent !== null);
    }
    function deviceItems(el) {
      const raw = getComputedStyle(el).textTransform === "uppercase" || el.matches(".admonition-title") ? el.textContent : el.innerText;
      const text = (raw || "").replace(/\s*·\s*/g, ", ").replace(/\s+/g, " ").trim();
      return text ? sentences(text).map((t) => ({ el, t, kind: "voice" })) : [];
    }
    function build() {
      queue = [];
      regions().forEach((reg) => $$("[data-tts]", reg).forEach((el) => {
        // skip what isn't on screen: unanswered feedback, closed "reread" and reference sections
        if (el.closest("[hidden]")) return;
        const shut = el.closest("details:not([open])");
        if (shut && !el.closest("summary")) return;
        if (AUD.has(el.dataset.tts)) queue.push({ el, id: el.dataset.tts, kind: "audio" });
        else if (hasSynth) queue.push(...deviceItems(el));
      }));
    }
    const src = (id) => audioBase + id + ".mp3";
    function mark(el) {
      if (current && current !== el) current.classList.remove("is-reading");
      current = el;
      if (el) {
        el.classList.add("is-reading");
        const r = el.getBoundingClientRect();
        if (r.top < 90 || r.bottom > window.innerHeight - 40) el.scrollIntoView({ block: "center", behavior: "smooth" });
      }
    }
    // device-voice quirks (iPhone Safari): no speak() right after cancel(), keep the utterance referenced,
    // ignore events from a stopped run
    const quiet = () => { if (synth && (synth.speaking || synth.pending)) synth.cancel(); };
    const halt = () => { quiet(); player.pause(); };
    function next(my) { if (my !== gen) return; qi++; speakNext(); }
    function speakNext() {
      if (state !== "playing") return;
      if (qi >= queue.length) { if (advance()) return; stop(); return; }
      if (qi === 0) mediaInfo();
      const item = queue[qi], my = gen;
      if (item.kind === "audio") {
        const nextAudio = queue.slice(qi + 1).find((q) => q.kind === "audio");
        if (player.dataset.id !== item.id) { player.src = src(item.id); player.dataset.id = item.id; }
        player.playbackRate = rate();
        player.onended = () => next(my);
        player.onerror = () => {               // file missing or unreadable: read this block with the device voice
          if (my !== gen) return;
          queue.splice(qi, 1, ...(hasSynth ? deviceItems(item.el) : []));
          speakNext();
        };
        mark(item.el);
        const p = player.play();
        if (p && p.catch) p.catch((err) => {
          if (my !== gen) return;
          if (err && err.name === "NotAllowedError") {
            status.textContent = "Your browser blocked playback here. Press Listen to go on.";
            gen++; state = "idle"; mark(null); setUI();
          }
        });
        clearTimeout(watchdog); status.textContent = "";
        if (nextAudio && prefetch.dataset.id !== nextAudio.id) { prefetch.src = src(nextAudio.id); prefetch.dataset.id = nextAudio.id; }
        return;
      }
      const u = new SpeechSynthesisUtterance(item.t);
      u.lang = "en-US"; u.rate = rate();
      u.onstart = () => { if (my !== gen) return; clearTimeout(watchdog); status.textContent = ""; mark(item.el); };
      u.onend = () => next(my);
      u.onerror = (e) => { if (my !== gen || e.error === "interrupted" || e.error === "canceled") return; next(my); };
      alive = u;
      synth.speak(u);
      if (synth.paused) synth.resume();
      clearTimeout(watchdog);
      watchdog = setTimeout(() => {
        if (my === gen && state === "playing" && current !== item.el) {
          status.textContent = "Nothing is playing yet. Check that your volume is up (and on iPhone or iPad, that silent mode is off), then press Listen again.";
          gen++; state = "idle"; quiet(); setUI();
        }
      }, 3000);
    }
    function setUI() {
      play.textContent = state === "playing" ? "Pause" : state === "paused" ? "Resume" : "Listen";
      stopBtn.disabled = state === "idle";
      listen.classList.toggle("is-on", state !== "idle");
    }
    function stop() {
      gen++; state = "idle"; halt(); mark(null); qi = 0; alive = null; clearTimeout(watchdog); setUI();
    }
    const start = () => { halt(); build(); qi = 0; gen++; state = "playing"; speakNext(); setUI(); };
    play.addEventListener("click", () => {
      if (state === "idle") { start(); return; }
      else if (state === "playing") {
        gen++; state = "paused";
        if (queue[qi] && queue[qi].kind === "audio") player.pause(); else quiet();   // the device voice restarts its sentence
      } else {
        gen++; state = "playing";
        if (queue[qi] && queue[qi].kind === "audio" && player.dataset.id === queue[qi].id && player.currentTime > 0 && !player.ended) {
          const my = gen; player.onended = () => next(my); player.playbackRate = rate(); player.play();
        } else speakNext();
      }
      setUI();
    });
    stopBtn.addEventListener("click", stop);
    if ("mediaSession" in navigator) {
      try {
        navigator.mediaSession.setActionHandler("play", () => { if (state !== "playing") play.click(); });
        navigator.mediaSession.setActionHandler("pause", () => { if (state === "playing") play.click(); });
        navigator.mediaSession.setActionHandler("nexttrack", () => {
          if (state !== "playing") return;
          halt(); if (!advance()) stop();
        });
      } catch (e) { /* not supported */ }
    }
    // Arriving from "Keep playing": start this lesson from its first section.
    let auto = null;
    try { auto = sessionStorage.getItem("gwt-autoplay"); sessionStorage.removeItem("gwt-autoplay"); } catch (e) { /* ignore */ }
    if (auto && autoOn() && Date.now() - Number(auto) < 120000) {
      document.dispatchEvent(new CustomEvent("ba:section", { detail: 1 }));
      setTimeout(() => {
        start();
        if (state === "idle") status.textContent = "Keep playing paused between lessons. Press Listen to go on.";
      }, 400);
    }
    // moving to another section or view stops reading
    document.addEventListener("click", (e) => {
      if (state !== "idle" && e.target.closest("[data-step-next], [data-step-prev], [data-goto], [data-view]")) stop();
    }, true);
    window.addEventListener("pagehide", halt);
  }

  /* ---------- measure the sticky header for the lesson toolbar ---------- */
  const head = $(".topbar");
  if (head && "ResizeObserver" in window) {
    const setH = () => document.documentElement.style.setProperty("--head-h", head.offsetHeight + "px");
    new ResizeObserver(setH).observe(head); setH();
  }

  /* ---------- quick exit: button, or Esc twice within a second ---------- */
  const qe = $("[data-quick-exit]");
  if (qe) {
    const leave = (e) => {
      if (e) e.preventDefault();
      try { window.speechSynthesis && speechSynthesis.cancel(); } catch (err) { /* ignore */ }
      document.body.style.visibility = "hidden";
      window.location.replace(qe.href);
    };
    qe.addEventListener("click", leave);
    let lastEsc = 0;
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const now = Date.now();
      if (now - lastEsc < 1000) leave();
      lastEsc = now;
    });
  }

  /* ---------- remember the module page the learner is on ---------- */
  const curStep = $(".steps a[aria-current='page']");
  const curKey = curStep && curStep.closest("[data-step]").dataset.step;
  if (curKey && !curKey.endsWith("/index")) { markStarted(curKey); if (!$("[data-lesson]")) setLast(curKey); }

  /* ---------- this browser won't keep progress ---------- */
  if (!canStore && $("main")) {
    const w = document.createElement("p");
    w.className = "storage-warn";
    w.setAttribute("role", "note");
    w.textContent = "This browser isn’t letting the course save your progress. Private browsing or strict privacy settings can cause this. Your place won’t be kept after you close the tab.";
    $("main").prepend(w);
  }

  /* ---------- lesson stepper: one section at a time ---------- */
  const lesson = $("[data-lesson]");
  if (lesson) {
    const total = +lesson.dataset.total;
    const screens = $$("[data-screen]", lesson);
    const bar = $("[data-lesson-bar]", lesson);
    const nav = $("[data-step-nav]", lesson);
    const prev = $("[data-step-prev]", lesson);
    const next = $("[data-step-next]", lesson);
    const label = $("[data-step-label]", lesson);
    const fill = $("[data-step-fill]", lesson);
    const end = $("[data-lesson-end]", lesson);
    const tocLinks = $$("[data-goto]", lesson);
    const toc = $("[data-toc]", lesson);
    const posKey = "gwt-pos-" + lesson.dataset.lesson;
    /* Reaching the end of a lesson counts it as complete; the button below still undoes it. */
    const autoComplete = () => {
      const k = lesson.dataset.lesson;
      if (isDone(k)) return;
      setDone(k, true);
      const msg = $(".complete-msg", end);
      if (msg) msg.textContent = "Marked complete because you reached the end.";
    };
    let view = store.get("gwt-view", "step");
    let cur = 1;
    const seen = new Set(store.get(posKey + "-seen", []));
    const fromHash = () => { const m = location.hash.match(/^#s(\d+)$/); return m ? Math.min(Math.max(+m[1], 1), total) : null; };

    function render(focus) {
      const step = view === "step" && total > 1;
      lesson.classList.toggle("is-step", step);
      lesson.classList.toggle("is-all", !step);
      $$(".vs-btn", lesson).forEach((b) => b.setAttribute("aria-pressed", b.dataset.view === (step ? "step" : "all") ? "true" : "false"));
      screens.forEach((s) => (s.hidden = step && +s.dataset.screen !== cur));
      nav.hidden = !step;
      end.hidden = step && cur !== total;
      // the page-level Next goes to the next lesson, so in one-section-at-a-time view it waits for the last section
      const pagerNext = $(".pager-next");
      if (pagerNext) pagerNext.hidden = step && cur !== total;
      prev.disabled = cur === 1;
      next.hidden = cur === total;
      const nt = tocLinks[cur] ? tocLinks[cur].dataset.title : "";
      next.innerHTML = "";
      next.append(document.createTextNode(cur === total - 1 ? "Last section" : "Next section"));
      if (nt) { const sm = document.createElement("small"); sm.textContent = nt; next.append(sm); }
      label.textContent = `Section ${cur} of ${total}`;
      fill.style.width = (100 * cur / total) + "%";
      if (step) seen.add(cur);
      store.set(posKey + "-seen", Array.from(seen));
      tocLinks.forEach((a) => {
        const n = +a.dataset.goto;
        if (step && n === cur) a.setAttribute("aria-current", "step"); else a.removeAttribute("aria-current");
        a.classList.toggle("is-seen", seen.has(n));
      });
      lesson.dataset.cur = cur;
      if (step) store.set(posKey, cur);
      setLast(lesson.dataset.lesson, step ? cur : null, total);
      if (step && cur === total) autoComplete();
      if (focus) {
        const target = step ? screens[cur - 1] : screens[cur - 1];
        const top = lesson.getBoundingClientRect().top + window.scrollY - 80;
        if (step) window.scrollTo({ top: Math.max(top, 0) });
        else target.scrollIntoView();
        target.focus({ preventScroll: true });
      }
      queueFocus();
    }
    function go(n, focus = true) {
      cur = Math.min(Math.max(n, 1), total);
      try { history.replaceState(null, "", "#s" + cur); } catch (e) { location.hash = "s" + cur; }
      render(focus);
    }
    // one-section lessons keep Listen; the section switch and meter only matter with two or more
    if (total <= 1) {
      bar.hidden = false;
      const vs = $(".view-switch", bar), meter = $("[data-step-meter]", bar);
      if (vs) vs.hidden = true;
      if (meter) meter.hidden = true;
    }
    if (total > 1) {
      bar.hidden = false;
      cur = fromHash() || store.get(posKey, 1);
      if (cur > total) cur = 1;
      prev.addEventListener("click", () => go(cur - 1));
      next.addEventListener("click", () => go(cur + 1));
      tocLinks.forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); go(+a.dataset.goto); }));
      $$(".vs-btn", lesson).forEach((b) => b.addEventListener("click", () => {
        view = b.dataset.view; store.set("gwt-view", view); toc.open = view === "all"; render(false);
        if (view === "all") screens[cur - 1].scrollIntoView();
      }));
      window.addEventListener("hashchange", () => { const h = fromHash(); if (h && h !== cur) go(h); });
      document.addEventListener("ba:section", (e) => go(+e.detail));
      toc.open = !(view === "step");
      render(!!fromHash());
    } else {
      setLast(lesson.dataset.lesson, null, total);
    }
    // Whole-lesson view (or a one-section lesson): complete once the end of the lesson scrolls into view.
    if ("IntersectionObserver" in window) {
      const endSeen = new IntersectionObserver((es) => {
        if (es.some((e) => e.isIntersecting) && !end.hidden && (total <= 1 || !lesson.classList.contains("is-step"))) autoComplete();
      });
      endSeen.observe(end);
    }
  }


  /* ---------- My progress: save, restore, clear ---------- */
  const ppPage = $("[data-progress-page]");
  if (ppPage) {
    const APP = "game-world-therapy";   // internal ID in progress files; kept from the course's first name so older files still restore
    // progress files and transfer codes made before December 2026 use the old "ba-" key prefix
    const fromOld = (k) => (typeof k === "string" && k.startsWith("ba-") ? "gwt-" + k.slice(3) : k);
    const ours = () => {
      const out = {};
      try {
        for (let i = 0; i < localStorage.length; i++) {
          const k = localStorage.key(i);
          if (k && k.startsWith("gwt-")) out[k] = localStorage.getItem(k);
        }
      } catch (e) { /* storage unavailable */ }
      return out;
    };
    const today = () => {
      const d = new Date();
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    };
    const summarize = (data) => {
      let prog = {};
      try { prog = JSON.parse(data["gwt-progress-v1"] || "{}"); } catch (e) { prog = {}; }
      const parts = Object.keys(STEPS).sort().map((slug) => {
        const steps = STEPS[slug];
        const n = steps.filter((k) => prog[k]).length;
        return `Module ${Number(slug)}: ${n} of ${steps.length} steps`;
      });
      const notes = Object.keys(data).filter((k) => k.startsWith("gwt-notes-")).length;
      if (prog["final"]) parts.push("final assessment passed");
      return parts.join("; ") + (notes ? `; reflection notes for ${notes} module${notes > 1 ? "s" : ""}` : "");
    };

    // best quiz scores in the summary
    $$("[data-best]", ppPage).forEach((el) => {
      const best = store.get("gwt-quiz-" + el.dataset.best, null);
      if (best !== null) el.textContent = ` · best knowledge check score ${Number(best)}%`;
    });

    // flash message after a restore (the page reloads to apply everything)
    try {
      const flash = JSON.parse(sessionStorage.getItem("gwt-flash") || "null");
      if (flash) { const el = $(`[data-pp-${flash.where}-status]`); if (el) el.textContent = flash.text; sessionStorage.removeItem("gwt-flash"); }
    } catch (e) { /* ignore */ }

    const saveStatus = $("[data-pp-save-status]");
    $("[data-pp-save]").addEventListener("click", () => {
      const data = ours();
      if (!Object.keys(data).length) { saveStatus.classList.add("is-error"); saveStatus.textContent = "There's no progress in this browser to save yet."; return; }
      saveStatus.classList.remove("is-error");
      const file = { app: APP, version: 1, saved: new Date().toString(), data };
      try {
        const blob = new Blob([JSON.stringify(file, null, 1)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `co-op-mode-progress-${today()}.json`;
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        saveStatus.textContent = `Saved: ${summarize(data)}.`;
      } catch (e) {
        saveStatus.classList.add("is-error");
        saveStatus.textContent = "This browser blocked the download. Try another browser, or check its download settings.";
      }
    });

    const fileInput = $("[data-pp-file]");
    const preview = $("[data-pp-preview]");
    const previewText = $("[data-pp-preview-text]");
    const restoreStatus = $("[data-pp-restore-status]");
    let pending = null;
    let pendingMode = "file";
    const DEVICE_KEYS = ["gwt-reading", "gwt-view", "gwt-listen-rate", "gwt-listen-auto"];
    const isNote = (k) => k.startsWith("gwt-notes-");
    const fail = (msg) => { pending = null; preview.hidden = true; restoreStatus.classList.add("is-error"); restoreStatus.textContent = msg; fileInput.value = ""; };
    fileInput.addEventListener("change", () => {
      restoreStatus.textContent = ""; restoreStatus.classList.remove("is-error");
      const f = fileInput.files && fileInput.files[0];
      if (!f) return;
      if (f.size > 5 * 1024 * 1024) return fail("That file is too large to be a progress file.");
      const reader = new FileReader();
      reader.onload = () => {
        let parsed;
        try { parsed = JSON.parse(reader.result); } catch (e) { return fail("That file isn't a Co-op Mode progress file."); }
        if (!parsed || parsed.app !== APP || typeof parsed.data !== "object" || parsed.data === null)
          return fail("That file isn't a Co-op Mode progress file.");
        const data = {};
        for (const [k0, v] of Object.entries(parsed.data)) {
          const k = fromOld(k0);
          if (typeof k === "string" && k.startsWith("gwt-") && typeof v === "string") data[k] = v;
        }
        if (!Object.keys(data).length) return fail("That progress file is empty.");
        pending = data; pendingMode = "file";
        $("[data-pp-restore]").textContent = "Replace my progress with this file";
        const when = parsed.saved ? new Date(parsed.saved) : null;
        const whenText = when && !isNaN(when) ? ` It was saved ${when.toLocaleString([], { dateStyle: "long", timeStyle: "short" })}.` : "";
        previewText.textContent = `This file has: ${summarize(data)}.${whenText}`;
        preview.hidden = false;
        $("[data-pp-restore]").focus();
      };
      reader.onerror = () => fail("That file couldn't be read.");
      reader.readAsText(f);
    });
    $("[data-pp-cancel]").addEventListener("click", () => { pending = null; preview.hidden = true; fileInput.value = ""; restoreStatus.textContent = "Nothing was changed."; });
    $("[data-pp-restore]").addEventListener("click", () => {
      if (!pending) return;
      try {
        const sentNotes = Object.keys(pending).some(isNote);
        Object.keys(ours()).forEach((k) => {
          if (pendingMode === "transfer" && (DEVICE_KEYS.includes(k) || (isNote(k) && !sentNotes))) return;
          localStorage.removeItem(k);
        });
        for (const [k, v] of Object.entries(pending)) localStorage.setItem(k, v);
        sessionStorage.setItem("gwt-flash", JSON.stringify({ where: "restore", text: pendingMode === "transfer"
          ? "Progress moved. Everything from your other device is now in this browser."
          : "Progress restored. Everything from the file is back in place." }));
      } catch (e) {
        return fail("This browser isn't allowing saved progress, so the file couldn't be restored here. Private windows often block it.");
      }
      location.reload();
    });

    /* ---------- move to another device: progress carried inside a QR code or link ---------- */
    const b64u = (bytes) => { let s = ""; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
      return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
    const unb64u = (s) => { const b = atob(s.replace(/-/g, "+").replace(/_/g, "/")); const out = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) out[i] = b.charCodeAt(i); return out; };
    const pack = async (obj) => {
      const bytes = new TextEncoder().encode(JSON.stringify(obj));
      if (!("CompressionStream" in window)) return "0" + b64u(bytes);
      const z = new Blob([bytes]).stream().pipeThrough(new CompressionStream("deflate-raw"));
      return "1" + b64u(new Uint8Array(await new Response(z).arrayBuffer()));
    };
    const unpack = async (code) => {
      let bytes = unb64u(code.slice(1));
      if (code[0] === "1") {
        if (!("DecompressionStream" in window)) throw new Error("old");
        const z = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
        bytes = new Uint8Array(await new Response(z).arrayBuffer());
      } else if (code[0] !== "0") throw new Error("bad");
      return JSON.parse(new TextDecoder().decode(bytes));
    };
    const moveStatus = $("[data-pp-move-status]");
    const transfer = $("[data-pp-transfer]");
    const qrBox = $("[data-pp-qr]");
    let link = "";
    const say = (msg, err) => { moveStatus.classList.toggle("is-error", !!err); moveStatus.textContent = msg; };
    const drawQR = (text) => {
      if (typeof window.qrcode !== "function") return false;
      let q;
      try { q = window.qrcode(0, "L"); q.addData(text); q.make(); } catch (e) { return false; }
      const n = q.getModuleCount(), pad = 4, size = n + pad * 2;
      let d = "";
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + pad} ${r + pad}h1v1h-1z`;
      qrBox.innerHTML = `<svg viewBox="0 0 ${size} ${size}" shape-rendering="crispEdges" aria-hidden="true" focusable="false"><rect width="${size}" height="${size}" fill="#fff"/><path d="${d}" fill="#141414"/></svg>`;
      return true;
    };
    $("[data-pp-move]").addEventListener("click", async () => {
      const withNotes = $("[data-pp-notes]").checked;
      const data = {};
      for (const [k, v] of Object.entries(ours())) {
        if (DEVICE_KEYS.includes(k) || (isNote(k) && !withNotes)) continue;
        // a finished lesson doesn't need its saved section, which keeps the code small enough to scan
        const pos = k.match(/^gwt-pos-(.+?)(-seen)?$/);
        if (pos && progress[pos[1]]) continue;
        data[k] = v;
      }
      if (!Object.keys(data).length) { transfer.hidden = true; return say("There’s no progress in this browser to move yet.", true); }
      try {
        const code = await pack({ app: APP, version: 1, saved: new Date().toISOString(), data });
        link = location.origin + location.pathname + "#t=" + code;
      } catch (e) { transfer.hidden = true; return say("This browser couldn’t create a transfer code. Use a progress file instead.", true); }
      transfer.hidden = false;
      if (link.length <= 1500 && drawQR(link)) {
        qrBox.hidden = false;
        say(`Ready: ${summarize(data)}. Scan the code with your other device’s camera.`);
      } else {
        qrBox.hidden = true;
        say(`Your progress is too large for a QR code${withNotes ? ", usually because of long reflection notes. Turn off notes, or" : "."} Copy the transfer link instead, or use a progress file.`, true);
      }
    });
    $("[data-pp-copy]").addEventListener("click", async () => {
      if (!link) return;
      try { await navigator.clipboard.writeText(link); say("Link copied. Open it in the browser you want your progress in."); }
      catch (e) { say("This browser didn’t allow copying. Use the QR code or a progress file instead.", true); }
    });

    // Arriving from a transfer code: preview it, and let the learner choose.
    if (location.hash.startsWith("#t=")) {
      const code = location.hash.slice(3);
      try { history.replaceState(null, "", location.pathname); } catch (e) { /* ignore */ }
      unpack(code).then((parsed) => {
        if (!parsed || parsed.app !== APP || typeof parsed.data !== "object" || parsed.data === null) throw new Error("bad");
        const data = {};
        for (const [k0, v] of Object.entries(parsed.data)) { const k = fromOld(k0); if (k.startsWith("gwt-") && typeof v === "string") data[k] = v; }
        if (!Object.keys(data).length) throw new Error("bad");
        pending = data; pendingMode = "transfer";
        const when = new Date(parsed.saved);
        const whenText = !isNaN(when) ? ` It was created ${when.toLocaleString([], { dateStyle: "long", timeStyle: "short" })}.` : "";
        const notesText = Object.keys(data).some(isNote) ? "" : " Reflection notes already in this browser will stay.";
        previewText.textContent = `This transfer code has: ${summarize(data)}.${whenText} Bringing it in replaces the progress in this browser.${notesText}`;
        $("[data-pp-restore]").textContent = "Bring this progress into this browser";
        preview.hidden = false;
        preview.closest(".pp-block").scrollIntoView();
        $("[data-pp-restore]").focus({ preventScroll: true });
      }).catch((e) => fail(e && e.message === "old"
        ? "This browser is too old to open transfer codes. Update it, or move your progress with a progress file."
        : "That transfer link is incomplete or damaged. Make a new code on your other device and try again."));
    }

    const clearBtn = $("[data-pp-clear]");
    const clearStatus = $("[data-pp-clear-status]");
    let armed = false;
    clearBtn.addEventListener("click", () => {
      if (!armed) { armed = true; clearBtn.textContent = "Click again to erase everything"; clearStatus.textContent = ""; return; }
      try { Object.keys(ours()).forEach((k) => localStorage.removeItem(k)); } catch (e) { /* ignore */ }
      try { sessionStorage.setItem("gwt-flash", JSON.stringify({ where: "clear", text: "All progress was cleared from this browser." })); } catch (e) { /* ignore */ }
      location.reload();
    });
    clearBtn.addEventListener("blur", () => { armed = false; clearBtn.textContent = "Clear all progress"; });
  }

  /* ---------- practice audit (Module 3 step and Appendix C page) ---------- */
  $$("[data-audit]").forEach((root) => {
    const key = "gwt-audit-" + root.dataset.audit;
    const status = $("[data-audit-status]", root);
    const inputs = $$("[data-audit-input]", root);
    const fields = $$("[data-audit-field]", root);
    let saved = store.get(key, { answers: {}, fields: {} });
    saved.answers = saved.answers || {}; saved.fields = saved.fields || {};
    inputs.forEach((r) => { r.checked = saved.answers[r.name] === r.value; });
    fields.forEach((f) => { f.value = saved.fields[f.dataset.auditField] || ""; });
    const save = () => {
      if (!store.set(key, saved)) status.textContent = "This browser isn't allowing saved answers. Print or save as PDF before you leave.";
    };
    const KEYS = ["ip", "prog", "not", "na"];
    function tally() {
      const totals = { ip: 0, prog: 0, not: 0, na: 0, answered: 0 };
      $$("[data-audit-domain]", root).forEach((dom) => {
        const di = dom.dataset.auditDomain;
        const c = { ip: 0, prog: 0, not: 0, na: 0, answered: 0 };
        $$("[data-audit-input]:checked", dom).forEach((r) => { c[r.value]++; c.answered++; });
        const line = $(`[data-audit-tally="${di}"]`, root);
        Object.keys(c).forEach((k) => { const el = $(`[data-t="${k}"]`, line); if (el) el.textContent = c[k]; totals[k] += c[k]; });
        const row = $(`[data-sum-row="${di}"]`, root);
        if (row) KEYS.forEach((k) => { $(`[data-t="${k}"]`, row).textContent = c[k]; });
      });
      const tot = $('[data-sum-row="total"]', root);
      if (tot) KEYS.forEach((k) => { $(`[data-t="${k}"]`, tot).textContent = totals[k]; });
      const ans = $("[data-audit-answered]", root);
      if (ans) ans.textContent = `${totals.answered} of ${inputs.length / 4} items answered.`;
      const bands = $$("[data-band-min]", root);
      let hit = null;
      if (totals.answered) hit = bands.find((b) => totals.ip >= Number(b.dataset.bandMin));
      bands.forEach((b) => {
        b.classList.toggle("is-yours", b === hit);
        $(".audit-yours", b).hidden = b !== hit;
      });
    }
    inputs.forEach((r) => r.addEventListener("change", () => {
      saved.answers[r.name] = r.value; save(); tally();
    }));
    let timer;
    fields.forEach((f) => {
      const ev = f.tagName === "SELECT" || f.type === "date" ? "change" : "input";
      f.addEventListener(ev, () => {
        saved.fields[f.dataset.auditField] = f.value;
        clearTimeout(timer); timer = setTimeout(save, 400);
      });
    });
    const pr = $("[data-audit-print]", root);
    if (pr) pr.addEventListener("click", () => window.print());
    const clr = $("[data-audit-clear]", root);
    if (clr) {
      const label = clr.textContent;
      let armed = false;
      clr.addEventListener("click", () => {
        if (!armed) { armed = true; clr.textContent = "Click again to clear"; status.textContent = ""; return; }
        armed = false; clr.textContent = label;
        saved = { answers: {}, fields: {} };
        try { localStorage.removeItem(key); } catch (e) { /* ignore */ }
        inputs.forEach((r) => { r.checked = false; });
        fields.forEach((f) => { f.value = ""; });
        tally();
        status.textContent = "Answers cleared.";
      });
      clr.addEventListener("blur", () => { armed = false; clr.textContent = label; });
    }
    tally();
  });

  /* practice audit step: office or telehealth version (choice kept in gwt-audit-version) */
  $$("[data-audit-version]").forEach((fs) => {
    const radios = $$("input[type=radio]", fs);
    const show = (key) => {
      $$("[data-audit-variant]").forEach((r) => { r.hidden = r.dataset.auditVariant !== key; });
      radios.forEach((r) => { r.checked = r.value === key; });
    };
    const savedV = store.get("gwt-audit-version", null);
    if (savedV && radios.some((r) => r.value === savedV)) show(savedV);
    radios.forEach((r) => r.addEventListener("change", () => { show(r.value); store.set("gwt-audit-version", r.value); }));
  });

  /* ---------- pre-course quiz: instant feedback, one question at a time, not scored ---------- */
  const PRE = "gwt-precourse";
  const preState = () => { const s = store.get(PRE, {}); s.a = s.a || {}; return s; };
  $$("[data-pre-status]").forEach((el) => {
    const n = Object.keys(preState().a).length, t = +el.dataset.preStatus;
    el.textContent = !n ? "Not started." : n >= t ? "Done. You can look back at your answers anytime." : `${n} of ${t} answered.`;
  });
  const pre = $("[data-pre]");
  if (pre) {
    const qs = $$("[data-pre-q]", pre), total = qs.length, end = $("[data-pre-end]", pre);
    const nav = $("[data-pre-nav]", pre), back = $("[data-pre-back]", pre), next = $("[data-pre-next]", pre);
    const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    let st = preState(), pos = 0;

    const reveal = (q, i, announce) => {
      const opts = $$(".pre-opt", q), chosen = opts[i], right = opts.find((o) => o.hasAttribute("data-correct"));
      const fb = (o) => esc($(`[data-fb="${o.dataset.opt}"]`, q).textContent);
      const txt = (o) => esc($(".pre-text", o).textContent);
      opts.forEach((o) => {
        o.setAttribute("aria-disabled", "true");
        o.setAttribute("aria-pressed", o === chosen ? "true" : "false");
        o.classList.toggle("is-right", o === right);
        o.classList.toggle("is-wrong", o === chosen && o !== right);
      });
      const ok = chosen === right;
      let first = `<p class="fb ${ok ? "fb-right" : "fb-wrong"}"><strong>${ok ? "Yes." : "Not quite."}</strong> ${fb(chosen)}</p>`;
      if (!ok) first += `<p class="fb fb-right"><strong>The answer that fits:</strong> ${txt(right)} ${fb(right)}</p>`;
      const others = opts.filter((o) => o !== chosen && o !== right);
      const more = $("[data-pre-more]", q);
      $$(".pre-why", more).forEach((d) => d.remove());
      if (others.length) {
        more.insertAdjacentHTML("afterbegin", `<details class="pre-why"><summary>Why the other ${others.length > 1 ? "answers miss" : "answer misses"}</summary>`
          + others.map((o) => `<p><strong>${txt(o)}</strong> ${fb(o)}</p>`).join("") + "</details>");
      }
      const live = $("[data-pre-live]", q);
      if (announce) { live.innerHTML = ""; setTimeout(() => { live.innerHTML = first; }, 50); } else live.innerHTML = first;
      more.hidden = false;
      q.classList.add("is-answered");
    };

    const show = (n, focus) => {
      pos = Math.max(0, Math.min(total, n));
      qs.forEach((q, k) => { q.hidden = k !== pos; });
      end.hidden = pos !== total;
      $("[data-pre-count]", pre).textContent = pos < total ? `Question ${pos + 1} of ${total}` : `Finished: ${Object.keys(st.a).length} of ${total} answered`;
      $("[data-pre-bar]", pre).style.width = `${(Math.min(pos + 1, total) / total) * 100}%`;
      back.hidden = pos === 0;
      next.hidden = pos === total;
      next.textContent = pos === total - 1 ? "Finish" : "Next question";
      st.pos = pos; store.set(PRE, st);
      if (focus) $(pos < total ? `#pq${pos + 1}` : "#pre-end-h", pre).focus();
    };

    qs.forEach((q, k) => {
      const opts = $$(".pre-opt", q);
      opts.forEach((o, i) => o.addEventListener("click", () => {
        if (q.classList.contains("is-answered")) return;
        st.a[k + 1] = i; store.set(PRE, st);
        reveal(q, i, true);
      }));
      if (st.a[k + 1] != null && opts[st.a[k + 1]]) reveal(q, st.a[k + 1], false);
    });
    $("[data-pre-top]", pre).hidden = false;
    nav.hidden = false;
    back.addEventListener("click", () => show(pos - 1, true));
    next.addEventListener("click", () => show(pos + 1, true));
    $("[data-pre-clear]", pre).addEventListener("click", () => {
      st = { a: {} }; store.set(PRE, st);
      qs.forEach((q) => {
        q.classList.remove("is-answered");
        $$(".pre-opt", q).forEach((o) => { o.removeAttribute("aria-disabled"); o.removeAttribute("aria-pressed"); o.classList.remove("is-right", "is-wrong"); });
        $("[data-pre-live]", q).innerHTML = "";
        const more = $("[data-pre-more]", q); more.hidden = true; $$(".pre-why", more).forEach((d) => d.remove());
      });
      show(0, true);
    });
    show(Number.isInteger(st.pos) ? st.pos : 0, false);
  }

  /* collapse module contents on narrow screens */
  const nav = $(".mod-nav-d");
  if (nav && window.matchMedia("(max-width: 1000px)").matches) nav.open = false;

  paint();
  queueFocus();
}
