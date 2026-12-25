"use strict";
// The review page: one step at a time, and answers that are kept. page.py puts this file into the
// page. Everything is on the page already: names and notes are read from the table of all parts.
(() => {
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const { title, list } = document.body.dataset;
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const wide = matchMedia("(min-width: 900px)");
  const glide = () => (calm.matches ? "auto" : "smooth");

  /** An element. Text only ever becomes text, never markup. */
  function make(tag, attributes = {}, ...children) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...children);
    return element;
  }

  function button(text, whenPressed, look = "") {
    const element = make("button", { type: "button", class: look }, text);
    element.addEventListener("click", whenPressed);
    return element;
  }

  // --- the answers

  const SAID = {
    question: { recommended: "As recommended", other: "Something else" },
    entry: { right: "Right", wrong: "Wrong" },
    region: { complete: "This part is complete", missing: "Something is missing or wrong" },
  };

  /** Keeps every answer in the browser, and in the artifact's database if there is one. */
  const store = (() => {
    const place = "rebuild-review:" + title;
    // By id. One that was taken back stays as {gone, at}, so that an old copy does not return.
    const answers = new Map();
    const saved = new Map(); // id -> the time of the answer that the database is known to hold
    const writing = new Set();
    const failures = new Map();
    let there = new Set(); // what the database held at last
    let onDevice = true;
    let database = null;
    let hasAnswered = false;
    let changed = () => {};

    const time = (answer) => Date.parse(answer.at);
    const isNewer = (answer, other) => !other || time(answer) > time(other);
    const isSaved = (id) => saved.get(id) === answers.get(id).at;

    /** What came from outside, or null if it is no answer. */
    function read(id, found) {
      const kind = /^(question|entry|region)-[\w-]+$/.exec(id)?.[1];
      if (!kind || !found || Number.isNaN(Date.parse(found.at))) return null;
      if (found.gone === true) return { gone: true, at: String(found.at) };
      if (!Object.hasOwn(SAID[kind], found.choice)) return null;
      const result = { kind, choice: found.choice, at: String(found.at) };
      for (const name of ["name", "text", "list"]) result[name] = String(found[name] ?? "");
      if (kind === "region") result.region = id.slice("region-".length);
      else result.number = Number(id.slice(kind.length + 1));
      return result;
    }

    function takeFromDevice() {
      let found = {};
      try {
        found = JSON.parse(localStorage.getItem(place)) ?? {};
      } catch {
        return; // refused or damaged: the answers of this visit still work
      }
      for (const [id, value] of Object.entries(found)) {
        const answer = read(id, value);
        if (answer && isNewer(answer, answers.get(id))) answers.set(id, answer);
      }
    }

    function keep() {
      takeFromDevice(); // another tab may have written meanwhile
      try {
        localStorage.setItem(place, JSON.stringify(Object.fromEntries(answers)));
        onDevice = true;
      } catch {
        onDevice = false;
      }
    }

    /** Bring one document up to date, with one write at a time. */
    async function send(id) {
      if (!hasAnswered || writing.has(id) || isSaved(id)) return;
      const answer = answers.get(id);
      const target = database.doc("answers/" + id);
      writing.add(id);
      changed();
      try {
        await (answer.gone ? target.delete() : target.set({ ...answer }));
        failures.delete(id);
        saved.set(id, answer.at);
      } catch {
        const count = (failures.get(id) ?? 0) + 1;
        failures.set(id, count);
        setTimeout(() => send(id), Math.min(2 ** count, 60) * 1000);
      }
      writing.delete(id);
      changed();
      if (!failures.has(id)) send(id); // it may have changed meanwhile
    }

    /** The database says what it holds. */
    function take(snapshot) {
      // A copy from an earlier visit can be older than what another device wrote since.
      const isCopy = Boolean(snapshot.metadata?.fromCache);
      const now = new Set();
      for (const found of snapshot.docs) {
        const answer = read(found.id, found.data());
        if (!answer) continue;
        now.add(found.id);
        if (isNewer(answer, answers.get(found.id))) answers.set(found.id, answer);
        // Our own answers appear here before they are written.
        const isWritten = !isCopy && !found.metadata?.hasPendingWrites;
        if (isWritten && answers.get(found.id).at === answer.at) saved.set(found.id, answer.at);
      }
      if (!isCopy) {
        for (const id of there) {
          const mine = answers.get(id);
          if (now.has(id) || mine.gone || !isSaved(id) || writing.has(id)) continue;
          answers.set(id, { gone: true, at: mine.at }); // taken back on another device
        }
        there = now;
        hasAnswered = true;
        for (const [id, answer] of answers) {
          if (answer.gone && !now.has(id)) saved.set(id, answer.at);
        }
      }
      keep();
      for (const id of answers.keys()) send(id);
      changed();
    }

    return {
      async open(whenChanged) {
        changed = whenChanged;
        takeFromDevice();
        addEventListener("storage", (event) => {
          if (event.key !== place) return;
          takeFromDevice();
          for (const id of answers.keys()) send(id);
          changed();
        });
        try {
          database = (await window.claude?.use?.("db")) ?? null;
          database?.collection("answers").onSnapshot(take, () => changed());
        } catch {
          database = null;
        }
        changed();
      },
      get(id) {
        const answer = answers.get(id);
        return answer?.gone ? undefined : answer;
      },
      ids: () => [...answers.keys()].filter((id) => !answers.get(id).gone),
      /** A new answer, or none in place of the present one. */
      put(id, answer) {
        const before = answers.get(id);
        // Later than the one before it, also if the clock of another device was ahead.
        const at = new Date(Math.max(Date.now(), before ? time(before) + 1 : 0)).toISOString();
        answers.set(id, answer ? { ...answer, at, list } : { gone: true, at });
        keep();
        send(id);
        changed();
      },
      state() {
        if (!answers.size) return "";
        const waiting = [...answers.keys()].filter((id) => !isSaved(id));
        if (!waiting.length) return "Saved";
        if (waiting.every((id) => writing.has(id) && !failures.has(id))) return "Saving";
        return onDevice ? "Saved only on this device" : "Not saved";
      },
    };
  })();

  // --- two buttons and a text field

  const asked = new Set();
  const drafts = new Map(); // what was written and is not part of the answer at present

  /** Asks for one answer. "meta" says what it is about, "prompt" stands over the text field. */
  function ask(id, meta, prompt, whenSure = () => {}) {
    const [sure, unsure] = Object.keys(SAID[meta.kind]);
    let timer = 0;
    let isWriting = false;

    const field = make("textarea", { rows: "2", maxlength: "4000" });
    const label = make("label", {}, prompt, field);
    const back = button("Take back my answer", takeBack, "quiet");
    const older = make("p", { class: "older" }, "You answered this for an earlier list.");
    const buttons = [sure, unsure].map((choice) =>
      button(SAID[meta.kind][choice], () => choose(choice), choice === sure ? "sure" : ""),
    );
    const choices = make("div", { class: "choices" }, ...buttons);
    const element = make("div", { class: "answer" }, choices, label, older, back);

    function stop() {
      clearTimeout(timer);
      isWriting = false;
    }

    function choose(choice) {
      stop();
      if (choice === sure) {
        if (field.value) drafts.set(id, field.value);
        if (store.get(id)?.choice !== sure) store.put(id, { ...meta, choice, text: "" });
        whenSure();
        return;
      }
      if (store.get(id)?.choice !== unsure) {
        const text = (drafts.get(id) ?? "").trim();
        store.put(id, { ...meta, choice, text });
      }
      field.focus();
    }

    function takeBack() {
      stop();
      if (field.value) drafts.set(id, field.value);
      store.put(id, null);
      buttons[0].focus();
    }

    /** Keep what was written since the last time. */
    function flush() {
      if (!isWriting) return;
      stop();
      const text = field.value.trim();
      drafts.set(id, text);
      const answer = store.get(id);
      if (answer?.choice !== unsure || answer.text !== text) {
        store.put(id, { ...meta, choice: unsure, text });
      }
    }

    field.addEventListener("input", () => {
      isWriting = true;
      clearTimeout(timer);
      timer = setTimeout(flush, 700);
    });
    field.addEventListener("blur", () => {
      flush();
      update();
    });

    function update() {
      const answer = store.get(id);
      const hasFocus = document.activeElement === field;
      buttons[0].setAttribute("aria-pressed", String(answer?.choice === sure));
      buttons[1].setAttribute("aria-pressed", String(answer?.choice === unsure));
      label.hidden = answer?.choice !== unsure && !hasFocus;
      back.hidden = !answer;
      older.hidden = !answer || answer.list === list;
      // Whoever is writing is not disturbed.
      if (answer?.choice === unsure && !hasFocus && !isWriting) field.value = answer.text;
    }

    const result = { element, update, flush };
    asked.add(result);
    update();
    return result;
  }

  // --- what is on the page

  const entries = new Map(
    all("#list tr[id]").map((row) => {
      const cell = (label) => one('td[data-label="' + label + '"]', row);
      const number = numberOf(row.id);
      return [number, { number, cell, name: cell("Name").textContent }];
    }),
  );

  const steps = all(".step").map((section) => ({
    id: section.id,
    name: section.dataset.name,
    region: section.dataset.region,
    section,
    items: all(".item", section),
    at: 0,
    link: one('nav a[href="#' + section.id + '"]'),
    update: () => {},
  }));

  /** Of an address or an id such as entry-12. */
  function numberOf(id) {
    return Number(/entry-(\d+)$/.exec(id)?.[1]);
  }

  function numbersIn(item) {
    const found = item ? all(".picture .number", item).map((link) => numberOf(link.hash)) : [];
    return [...new Set(found)].sort((a, b) => a - b);
  }

  let present = null; // the step that is shown
  let panel = null; // the entry that is open

  // --- where one is

  /** The step, picture and entry that an address means. */
  function find(id) {
    const entry = entries.get(numberOf(id));
    if (entry) {
      const { number } = entry;
      if (present?.region && numbersIn(present.items[present.at]).includes(number)) {
        return { step: present, at: present.at, entry };
      }
      const item = one('.picture .number[href="#entry-' + number + '"]').closest(".item");
      const step = steps.find(({ items }) => items.includes(item));
      return { step, at: step.items.indexOf(item), entry };
    }
    const target = document.getElementById(id);
    const step = steps.find(({ section }) => target && section.contains(target)) ?? steps[0];
    const at = step.items.indexOf(target);
    return { step, at: at >= 0 ? at : (step.start?.() ?? step.at) };
  }

  /** Go to an address. Within a step the present one is replaced, so that Back leaves the step. */
  function go(id, { replace = false, state = null } = {}) {
    const change = replace || "#" + id === location.hash ? "replaceState" : "pushState";
    try {
      history[change](state, "", "#" + id);
    } catch {
      // A page inside another one may not be allowed to. It works, only without Back.
    }
    show(find(id));
  }

  function show({ step, at, entry }) {
    const isNew = step !== present;
    const isOther = isNew || at !== step.at;
    if (isOther || !entry) closePanel();
    if (isOther) present?.leave?.();
    present = step;
    step.at = at;
    if (isNew) {
      for (const { section, link } of steps) {
        section.hidden = section !== step.section;
        link.removeAttribute("aria-current");
      }
      step.link.setAttribute("aria-current", "step");
      document.body.dataset.step = step.id;
      const bar = step.link.parentElement;
      bar.scrollLeft = step.link.offsetLeft - (bar.clientWidth - step.link.offsetWidth) / 2;
      opened.add(step.id);
    }
    if (isOther) step.show?.(isNew);
    if (isNew) scrollTo(0, 0);
    if (entry) openPanel(entry);
    refresh();
  }

  /** One picture, question or camera further or back. */
  function move(by) {
    const at = present.at + by;
    if (at < 0 || !present.items.length) return;
    if (at >= present.items.length) present.after();
    else go(present.items[at].id, { replace: true });
  }

  const next = (step) => steps[steps.indexOf(step) + 1];

  function onwards(step) {
    const { id, name } = next(step);
    return make("p", { class: "on" }, make("a", { class: "go", href: "#" + id }, "Next: " + name));
  }

  function pager(middle) {
    const back = button("Back", () => move(-1));
    const forward = button("Next", () => move(1));
    const element = make("div", { class: "pager" }, back, middle, forward);
    const update = (step, last) => {
      back.disabled = step.at === 0;
      forward.textContent = step.at === step.items.length - 1 ? last : "Next";
    };
    return { element, update };
  }

  /** The steps without an answer of their own count as done once they were opened. */
  const opened = (() => {
    const place = "rebuild-review-opened:" + title;
    const found = new Set();
    try {
      for (const id of JSON.parse(localStorage.getItem(place)) ?? []) found.add(id);
    } catch {
      // Only the ticks of an earlier visit are missing.
    }
    return {
      has: (id) => found.has(id),
      add(id) {
        found.add(id);
        try {
          localStorage.setItem(place, JSON.stringify([...found]));
        } catch {
          // The same.
        }
      },
    };
  })();

  // --- Decide

  function prepareQuestions(step) {
    const cards = step.items;
    const ids = cards.map((card) => card.id);
    const metas = cards.map(({ dataset }) => ({
      kind: "question",
      number: Number(dataset.number),
      name: dataset.name,
    }));
    const isOpen = (id) => !store.get(id);
    let accepted = []; // what the last "accept all" answered
    let timer = 0;

    const end = make("div", { class: "item end", id: "decided" });
    const count = make("span");
    const buttons = pager(count);
    const rest = button("", acceptRest, "quiet");
    step.section.append(end, make("div", { class: "rest" }, rest), buttons.element);
    step.items = [...cards, end];

    cards.forEach((card, i) => {
      const answer = ask(card.id, metas[i], "What shall it be?", () => {
        clearTimeout(timer);
        // Long enough to see the tick, and for a double tap to stay on this question.
        timer = setTimeout(() => {
          const isLeft = step.at !== i || store.get(card.id)?.choice !== "recommended";
          if (isLeft) return;
          const later = ids.findIndex((id, j) => j > i && isOpen(id));
          const at = later >= 0 ? later : ids.findIndex(isOpen);
          go(at >= 0 ? ids[at] : end.id, { replace: true });
          focusHeading();
        }, 450);
      });
      one(".words", card).append(answer.element);
      one("h3", card).tabIndex = -1;
    });

    function focusHeading() {
      one("h3", step.items[step.at]).focus({ preventScroll: true });
    }

    function acceptRest() {
      accepted = ids.filter(isOpen);
      for (const id of accepted) {
        store.put(id, { ...metas[ids.indexOf(id)], choice: "recommended", text: "" });
      }
      go(end.id, { replace: true });
      focusHeading();
    }

    step.start = () => {
      const open = ids.findIndex(isOpen);
      return open >= 0 ? open : ids.length;
    };
    step.isDone = () => !ids.some(isOpen);
    step.after = () => go(next(step).id);
    step.show = () => {
      step.items.forEach((item, i) => (item.hidden = i !== step.at));
      // The next picture too, so that it is there when it is wanted.
      for (const card of cards.slice(step.at, step.at + 2)) one("img", card).loading = "eager";
      if (step.at < ids.length) accepted = [];
      scrollTo(0, 0);
    };
    step.leave = () => clearTimeout(timer);
    step.update = () => {
      const open = ids.filter(isOpen);
      const isEnd = step.at === ids.length;
      const remaining = "Accept all " + open.length + " remaining recommendations";
      rest.textContent = open.length === 1 ? "Accept the last recommendation" : remaining;
      rest.parentElement.hidden = !open.length || isEnd;
      count.textContent = isEnd ? "" : step.at + 1 + " of " + ids.length;
      buttons.update(step, "Next: " + next(step).name);
      const left = open.length + " of " + ids.length + " questions are still open.";
      const text = open.length ? left : "All " + ids.length + " questions are answered.";
      end.replaceChildren(make("h3", { tabindex: "-1" }, text));
      if (open.length) {
        const first = () => go(open[0], { replace: true });
        end.append(button("Go to the first open one", first, "main"));
      }
      if (accepted.length) {
        const words = accepted.length + " recommendations were accepted just now.";
        const takeBack = () => {
          for (const id of accepted.splice(0)) store.put(id, null);
        };
        end.append(make("p", {}, words), button("Take these back", takeBack));
      }
    };
  }

  // --- a region

  const FIRST_LINES = 6;

  function prepareRegion(step) {
    const { section, items } = step;
    const id = "region-" + step.region;
    const gallery = one(".gallery", section);
    let isEnlarged = false;
    let showsAll = false;

    section.classList.add("region");
    const enlarge = button("Enlarge", () => setEnlarged(!isEnlarged));
    const buttons = pager(enlarge);
    const lines = make("div", { class: "lines" });
    const meta = { kind: "region", region: step.region, name: step.name };
    const answer = ask(id, meta, "What is missing or wrong?");
    const heading = make("h3", { tabindex: "-1" }, step.name + ": is it complete?");
    const decision = make("div", { class: "decision" }, heading, answer.element, onwards(step));
    section.append(make("div", { class: "side" }, lines, one(".legend", section), decision));
    if (items.length) section.append(buttons.element);

    items.forEach((item, i) => {
      one("figcaption", item).append(" (" + (i + 1) + " of " + items.length + ")");
      one(".frame", item).tabIndex = -1;
      // The lines below lead to the same entries, and there are far fewer of them.
      for (const number of all(".number", item)) number.tabIndex = -1;
      one(".picture", item).addEventListener("click", tapNear);
    });

    /** The small numbers are smaller than a finger: what is tapped is the nearest one. */
    function tapNear(event) {
      if (event.target.closest("a")) return;
      let nearest = null;
      let least = 28;
      for (const number of all(".number", event.currentTarget)) {
        const box = number.getBoundingClientRect();
        const across = Math.max(box.left - event.clientX, 0, event.clientX - box.right);
        const up = Math.max(box.top - event.clientY, 0, event.clientY - box.bottom);
        const away = Math.hypot(across, up);
        if (away < least) [nearest, least] = [number, away];
      }
      if (nearest) openEntry(numberOf(nearest.hash));
    }

    function setEnlarged(value) {
      isEnlarged = value;
      gallery.classList.toggle("enlarged", value);
      enlarge.textContent = value ? "Whole picture" : "Enlarge";
      const frame = one(".frame", items[step.at]);
      for (const other of all(".frame", gallery)) other.tabIndex = -1;
      if (value) frame.tabIndex = 0;
      center(frame, one(".number.chosen", frame));
      fit();
    }

    // The row is as high as the picture that is shown, not as the highest one.
    function fit() {
      const height = items[step.at]?.offsetHeight;
      if (height) gallery.style.height = height + "px";
    }
    const watch = new ResizeObserver(fit);
    for (const item of items) watch.observe(item);

    // Swiping: once the row stands still, the picture that is shown is the present one.
    let timer = 0;
    gallery.addEventListener("scroll", () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        const at = Math.round(gallery.scrollLeft / gallery.clientWidth);
        if (present === step && items[at] && at !== step.at) go(items[at].id, { replace: true });
      }, 100);
    });
    const place = (behavior) =>
      gallery.scrollTo({ left: step.at * gallery.clientWidth, behavior });
    addEventListener("resize", () => present === step && place("instant"));

    step.isDone = () => Boolean(store.get(id));
    step.after = () => {
      heading.scrollIntoView({ behavior: glide() });
      heading.focus({ preventScroll: true });
    };
    step.show = (isNew) => {
      showsAll = false;
      items.forEach((item, i) => (item.inert = i !== step.at));
      if (isEnlarged) setEnlarged(false);
      fit();
      place(isNew ? "instant" : glide());
      drawLines();
    };

    function drawLines() {
      const numbers = numbersIn(items[step.at]);
      // One more line takes no more room than the button for it.
      const isShort = showsAll || numbers.length <= FIRST_LINES + 1;
      const shown = isShort ? numbers : numbers.slice(0, FIRST_LINES);
      lines.replaceChildren(...shown.map(lineOf));
      if (isShort) return;
      const showAll = () => {
        showsAll = true;
        drawLines();
        refresh();
        lines.children[FIRST_LINES].focus({ preventScroll: true });
      };
      lines.append(button("Show all " + numbers.length, showAll, "quiet"));
    }

    function lineOf(number) {
      const mark = one('.number[href="#entry-' + number + '"]', items[step.at]);
      const line = button("", () => openEntry(number), "line");
      line.dataset.number = number;
      const badge = make("span", { class: mark.className }, mark.textContent);
      badge.classList.remove("chosen", "dot");
      const name = make("span", {}, entries.get(number).name);
      line.append(badge, name, make("span", { class: "said" }));
      return line;
    }

    step.update = () => {
      if (items.length) buttons.update(step, "Decision");
      for (const line of all(".line", lines)) {
        const choice = store.get("entry-" + line.dataset.number)?.choice;
        const said = one(".said", line);
        said.textContent = choice ? SAID.entry[choice] : "";
        said.classList.toggle("wrong", choice === "wrong");
      }
    };
  }

  /** Scroll a frame until this number, or else the middle of the picture, is in its middle. */
  function center(frame, number) {
    const x = number ? number.offsetLeft : frame.scrollWidth / 2;
    const y = number ? number.offsetTop : frame.scrollHeight / 2;
    frame.scrollTo(x - frame.clientWidth / 2, y - frame.clientHeight / 2);
  }

  // --- an entry, in a panel over the bottom of the screen

  function openEntry(number) {
    // Opening is a place of its own, so that Back closes the panel. Another entry replaces it.
    go("entry-" + number, { replace: Boolean(panel), state: { hasPanel: true } });
  }

  function openPanel({ number, name, cell }) {
    if (panel?.number === number) return;
    closePanel();
    const copy = (label) => [...cell(label).cloneNode(true).childNodes];
    const answer = ask("entry-" + number, { kind: "entry", number, name }, "What is wrong?");
    const heading = make("h3", { id: "panel-name", tabindex: "-1" }, number + " " + name);
    const close = button("×", leavePanel, "close");
    close.setAttribute("aria-label", "Close");
    const facts = make("p", { class: "facts" }, ...copy("In the scan"), " · ", ...copy("Action"));
    const count = cell("Count").textContent;
    if (count !== "1") facts.append(" · " + count + " of them");
    const about = make("div", { class: "about", tabindex: "0", role: "group" }, facts);
    about.setAttribute("aria-label", "About it");
    if (cell("Note").textContent !== "-") about.append(make("p", {}, ...copy("Note")));
    about.append(make("p", { class: "where" }, "In: ", ...copy("Pictures")));
    const element = make(
      "aside",
      { class: "panel", role: "dialog", "aria-labelledby": "panel-name" },
      make("div", {}, heading, close),
      about,
      answer.element,
    );
    document.body.append(element);
    const marks = all('.number[href="#entry-' + number + '"]', present.items[present.at]);
    for (const mark of marks) mark.classList.add("chosen");
    const watch = new ResizeObserver(() => uncover(marks[0]));
    watch.observe(element);
    panel = { number, element, answer, watch };
    heading.focus({ preventScroll: true });
  }

  /** Scroll until the number can be seen between the bar and the panel. */
  function uncover(mark) {
    if (!panel) return;
    const frame = mark.closest(".frame");
    center(frame, mark);
    if (wide.matches) return; // there the panel stands beside the picture
    const height = panel.element.offsetHeight;
    document.body.style.paddingBottom = height + "px";
    const top = one("header").offsetHeight;
    const room = innerHeight - height - top;
    const picture = frame.getBoundingClientRect();
    let by = picture.top - top;
    if (picture.height > room) {
      const box = mark.getBoundingClientRect();
      const middle = box.top + box.height / 2 - (top + room / 2);
      by = Math.min(Math.max(middle, by), picture.bottom - (top + room));
    } else if (picture.top >= top && picture.bottom <= top + room) {
      return;
    }
    scrollBy({ top: by, behavior: glide() });
  }

  function closePanel() {
    if (!panel) return;
    const { number, element, answer, watch } = panel;
    const hadFocus = element.contains(document.activeElement);
    answer.flush();
    panel = null;
    watch.disconnect();
    asked.delete(answer);
    element.remove();
    document.body.style.paddingBottom = "";
    for (const mark of all(".number.chosen")) mark.classList.remove("chosen");
    const line = one('.line[data-number="' + number + '"]', present.section);
    if (hadFocus) line?.focus({ preventScroll: true });
  }

  /** Back to where it was opened. */
  function leavePanel() {
    if (history.state?.hasPanel) history.back();
    else go(present.items[present.at].id, { replace: true });
  }

  // --- Compare

  function prepareCompare(step) {
    const { section, items } = step;
    const count = make("span");
    const buttons = pager(count);
    const looks = { colour: "Colour", grey: "Grey" };
    const switches = Object.entries(looks).map(([look, name]) => {
      const element = button(name, () => {
        section.dataset.look = look;
        refresh();
      });
      return [look, element];
    });
    section.dataset.look = "colour";
    const row = make("div", { class: "switch", role: "group" }, ...switches.map(([, b]) => b));
    row.setAttribute("aria-label", "Colour or grey");
    one("h2", section).after(row);
    section.append(buttons.element);
    step.after = () => go(next(step).id);
    step.show = () => items.forEach((item, i) => (item.hidden = i !== step.at));
    step.update = () => {
      for (const [look, element] of switches) {
        element.setAttribute("aria-pressed", String(section.dataset.look === look));
      }
      count.textContent = step.at + 1 + " of " + items.length;
      buttons.update(step, "Next: " + next(step).name);
    };
  }

  // --- Summary

  const KINDS = { question: "Questions", region: "Parts of the building", entry: "Single entries" };

  function prepareSummary(step) {
    const questions = all(".card");
    const regions = steps.filter(({ region }) => region);
    const order = [
      ...questions.map((card) => card.id),
      ...regions.map(({ region }) => "region-" + region),
      ...[...entries.keys()].map((number) => "entry-" + number),
    ];

    const open = make("div");
    const given = make("div");
    const text = make("textarea", { rows: "10", readonly: "", "aria-label": "My answers" });
    const said = make("p", { role: "status" });
    const copy = button("Copy my answers", copyAnswers, "main");
    text.hidden = true;
    step.section.append(open, given, text, make("div", { class: "pager" }, said, copy));

    /** The ids of one kind in the order of the page, and at the end what the list lost. */
    function idsOf(kind) {
      const rank = (id) => (order.includes(id) ? order.indexOf(id) : order.length);
      const found = store.ids().filter((id) => store.get(id).kind === kind);
      return found.sort((a, b) => rank(a) - rank(b));
    }

    const nameOf = ({ number, name }) => (number === undefined ? name : number + " " + name);

    /** What nobody has answered: [address, name]. */
    function stillOpen() {
      const cards = questions.filter((card) => !store.get(card.id));
      const parts = regions.filter(({ region }) => !store.get("region-" + region));
      return [
        ...cards.map(({ id, dataset }) => [id, dataset.number + " " + dataset.name]),
        ...parts.map(({ id, name }) => [id, name + ": is it complete?"]),
      ];
    }

    /** Where it can be answered, or nothing if the list no longer has it. */
    function addressOf(id) {
      if (!order.includes(id)) return undefined;
      return id.startsWith("region-") ? id.slice("region-".length) : id;
    }

    function line(address, name, answer) {
      const content = address ? make("a", { href: "#" + address }) : make("div");
      if (!answer) {
        content.append(name);
        content.classList.add("open-one");
      } else {
        content.append(make("b", {}, name));
        const earlier = answer.list === list ? "" : " (for an earlier list)";
        const choice = SAID[answer.kind][answer.choice];
        content.append(make("span", { class: "said" }, ": " + choice + earlier));
        if (answer.text) content.append(make("span", { class: "text" }, answer.text));
      }
      return make("li", {}, content);
    }

    step.isDone = () => !stillOpen().length;
    step.update = () => {
      const missing = stillOpen();
      const heading = missing.length ? "Still open: " + missing.length : "Nothing is open.";
      open.replaceChildren(make("h3", {}, heading));
      if (missing.length) {
        const rows = missing.map(([address, name]) => line(address, name));
        open.append(make("ul", { class: "answers" }, ...rows));
      }
      given.replaceChildren();
      for (const [kind, name] of Object.entries(KINDS)) {
        const rows = idsOf(kind).map((id) =>
          line(addressOf(id), nameOf(store.get(id)), store.get(id)),
        );
        if (!rows.length) continue;
        given.append(make("h3", {}, name + ", answered: " + rows.length));
        given.append(make("ul", { class: "answers" }, ...rows));
      }
      copy.disabled = !store.ids().length;
    };
    step.show = () => {
      said.textContent = "";
      text.hidden = true;
    };

    function asText() {
      const rows = [title + ": my answers", "List " + list];
      for (const [kind, heading] of Object.entries(KINDS)) {
        const ids = idsOf(kind);
        if (ids.length) rows.push("", heading);
        for (const id of ids) {
          const answer = store.get(id);
          const earlier = answer.list === list ? "" : " (for list " + answer.list + ")";
          const words = [nameOf(answer), SAID[kind][answer.choice] + earlier, answer.text];
          rows.push("- " + words.filter(Boolean).join(": "));
        }
      }
      const missing = stillOpen();
      if (missing.length) rows.push("", "Still open", ...missing.map(([, name]) => "- " + name));
      return rows.join("\n") + "\n";
    }

    async function copyAnswers() {
      text.value = asText();
      try {
        await navigator.clipboard.writeText(text.value);
        text.hidden = true;
        said.textContent = "Copied.";
      } catch {
        text.hidden = false;
        text.focus();
        text.select();
        said.textContent = "The browser did not let the page copy. Copy the selected text above.";
      }
    }
  }

  // --- everything together

  const kept = make("span", { class: "kept", role: "status" });

  function refresh() {
    for (const answer of asked) answer.update();
    present.update();
    for (const { link, name, isDone } of steps) {
      if (link.classList.contains("done") === isDone()) continue;
      link.classList.toggle("done", isDone());
      link.replaceChildren(name);
      if (isDone()) link.append(make("span", { class: "unseen" }, ", done"));
    }
    const state = store.state();
    if (kept.textContent !== state) kept.textContent = state;
    kept.classList.toggle("lost", state === "Not saved");
  }

  one("h1").after(kept);
  const root = document.documentElement;
  const measure = () => root.style.setProperty("--bar", one("header").offsetHeight + "px");
  new ResizeObserver(measure).observe(one("header"));
  measure();

  for (const step of steps) {
    step.isDone = () => opened.has(step.id);
    if (step.id === "decide") prepareQuestions(step);
    else if (step.region) prepareRegion(step);
    else if (step.id === "compare") prepareCompare(step);
    else if (step.id === "summary") prepareSummary(step);
    else step.section.append(onwards(step));
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const id = link.hash.slice(1);
    if (entries.has(numberOf(id))) openEntry(numberOf(id));
    else go(id, { replace: find(id).step === present });
  });

  document.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === "Escape" && panel) leavePanel();
    const by = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!by || event.target.closest("textarea, nav, .enlarged .frame")) return;
    event.preventDefault();
    move(by);
  });

  addEventListener("popstate", () => show(find(location.hash.slice(1))));
  const flushAll = () => asked.forEach((answer) => answer.flush());
  addEventListener("pagehide", flushAll);
  document.addEventListener("visibilitychange", () => document.hidden && flushAll());

  // The keyboard of an iPhone covers what stands at the bottom of the screen.
  visualViewport?.addEventListener("resize", () => {
    const covered = innerHeight - visualViewport.height * visualViewport.scale;
    root.style.setProperty("--keys", Math.max(0, Math.round(covered)) + "px");
  });

  history.scrollRestoration = "manual";
  store.open(refresh);
  show(find(location.hash.slice(1)));
})();
