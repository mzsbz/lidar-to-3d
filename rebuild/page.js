"use strict";
// The review page: one step at a time, and answers that are kept. page.py puts this file into the
// page. Everything is on the page already: names and notes are read from the table of all parts.
(() => {
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  // "since" is the version of the list that the user answered earlier, if the page knows it.
  const { title, list, since } = document.body.dataset;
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
    approval: { approved: "I approve this list", "not-yet": "Not yet" },
  };

  /** What the id of an answer says, or null: entry-12, or entry-12-de62bd34 for one version. */
  function parse(id) {
    const form = /^(?:(question|entry)-(\d+)|(region)-([a-z_]+)|(approval))(?:-(\w+))?$/;
    const found = form.exec(id);
    if (!found) return null;
    const [, numbered, number, inRegion, region, approval, version] = found;
    const base = version ? id.slice(0, -version.length - 1) : id;
    const kind = numbered ?? inRegion ?? approval;
    return { kind, number: Number(number), region, base, version };
  }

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
    let revision = 0; // counts every change of an answer

    const time = (answer) => Date.parse(answer.at);
    const isNewer = (answer, other) => !other || time(answer) > time(other);
    const isSaved = (id) => saved.get(id) === answers.get(id).at;

    /** What came from outside, or null if it is no answer. */
    function read(id, found) {
      const { kind, number, region } = parse(id) ?? {};
      if (!kind || !found || Number.isNaN(Date.parse(found.at))) return null;
      if (found.gone === true) return { gone: true, at: String(found.at) };
      if (!Object.hasOwn(SAID[kind], found.choice)) return null;
      const result = { kind, choice: found.choice, at: String(found.at) };
      for (const name of ["name", "text", "list"]) result[name] = String(found[name] ?? "");
      if (kind === "region") result.region = region;
      else if (kind !== "approval") result.number = number;
      return result;
    }

    function set(id, answer) {
      answers.set(id, answer);
      revision += 1;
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
        if (answer && isNewer(answer, answers.get(id))) set(id, answer);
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
        if (isNewer(answer, answers.get(found.id))) set(found.id, answer);
        // Our own answers appear here before they are written.
        const isWritten = !isCopy && !found.metadata?.hasPendingWrites;
        if (isWritten && answers.get(found.id).at === answer.at) saved.set(found.id, answer.at);
      }
      if (!isCopy) {
        for (const id of there) {
          const mine = answers.get(id);
          if (now.has(id) || mine.gone || !isSaved(id) || writing.has(id)) continue;
          set(id, { gone: true, at: mine.at }); // taken back on another device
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
      revision: () => revision,
      /** A new answer, or none in place of the present one. It is later than the one at "after". */
      put(id, answer, after = id) {
        const before = answers.get(id) ?? answers.get(after);
        // Later than the one before it, also if the clock of another device was ahead.
        const at = new Date(Math.max(Date.now(), before ? time(before) + 1 : 0)).toISOString();
        set(id, answer ? { ...answer, at, list } : { gone: true, at });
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

  // --- which answers still count

  /**
   * The answers to each thing: entry-12, question-70, region-towers or approval. An answer to
   * something that changed since is old. It stays where it is, and a new one gets its own id.
   */
  const given = (() => {
    const things = new Map([["approval", { version: list }]]);
    for (const { id, dataset } of all("#list tr[id], #decide .card, .step[data-region]")) {
      const { version, change, changed, region } = dataset;
      const isChanged = Boolean(changed) || Boolean(change && change !== "new");
      things.set(region ? "region-" + region : id, { version, isChanged });
    }
    // What is gone from the list has only its card.
    for (const { dataset } of all("#changes .card")) {
      const base = "entry-" + dataset.number;
      if (!things.has(base)) things.set(base, { version: dataset.version, isChanged: true });
    }

    /** "valid", "old", or "unknown" for an answer to a list that the page knows nothing about. */
    function standing(id, answer) {
      const { kind, base, version } = parse(id);
      const thing = things.get(base);
      if (answer.list === list) return "valid";
      if (version && thing?.version) return version === thing.version ? "valid" : "old";
      if (kind === "approval" || thing?.isChanged) return "old";
      return since && answer.list === since ? "valid" : "unknown";
    }

    let groups = new Map();
    let seen = -1;

    /** Everything that was answered, by thing, the newest first. */
    function held() {
      if (seen === store.revision()) return groups;
      seen = store.revision();
      groups = new Map();
      for (const id of store.ids()) {
        const answer = store.get(id);
        const { base } = parse(id);
        const group = groups.get(base) ?? [];
        group.push({ id, answer, standing: standing(id, answer) });
        groups.set(base, group.sort((a, b) => Date.parse(b.answer.at) - Date.parse(a.answer.at)));
      }
      return groups;
    }

    const counting = (base) =>
      (held().get(base) ?? []).filter((each) => each.standing !== "old");

    return {
      get: (base) => counting(base)[0]?.answer,
      isUnknown: (base) => counting(base)[0]?.standing === "unknown",
      /** The newest answer that no longer counts. */
      old: (base) => held().get(base)?.find((each) => each.standing === "old")?.answer,
      bases: () => [...held().keys()],
      put(base, answer) {
        const present = counting(base);
        if (!answer) {
          for (const { id } of present) store.put(id, null);
          return;
        }
        const thing = things.get(base);
        const isTaken = thing?.isChanged || held().get(base)?.some((each) =>
          each.id === base && each.standing === "old");
        const own = isTaken ? base + "-" + thing.version : base;
        store.put(present.find(({ id }) => id !== base)?.id ?? own, answer, present[0]?.id);
      },
    };
  })();

  // --- two buttons and a text field

  const asked = new Set();
  const drafts = new Map(); // what was written and is not part of the answer at present

  const BEFORE = {
    entry: "Before it changed you said: ",
    question: "Before the question changed you said: ",
    region: "Before parts of it changed you said: ",
  };

  /** An answer in words. */
  function inWords({ kind, choice, text }) {
    return SAID[kind][choice] + (text ? ". “" + text + "”" : ".");
  }

  /** What there is to say about older answers to the same thing. */
  function remarks(id, answer) {
    if (answer) {
      return given.isUnknown(id) ? ["You answered this for an earlier list."] : [];
    }
    const { kind, number } = parse(id);
    const old = given.old(id);
    const lines = [];
    if (kind === "approval") {
      lines.push("The list is not approved yet.");
      if (old?.choice === "approved") {
        lines.push("You approved another version of the list. It has changed since.");
      } else if (old) {
        lines.push("About another version of the list you said: " + inWords(old));
      }
      return lines;
    }
    if (old) lines.push(BEFORE[kind] + inWords(old));
    if (old && kind === "region") {
      lines.push("This counts again when every change in it is judged.");
    }
    const question = "question-" + number;
    const settled = kind === "entry" && !document.getElementById(question) && newest(question);
    if (settled) lines.push("Your answer to the question: " + inWords(settled));
    return lines;
  }

  const newest = (base) => given.get(base) ?? given.old(base);

  /** Asks for one answer. "meta" says what it is about, "prompt" stands over the text field. */
  function ask(id, meta, prompt, { whenSure = () => {}, words = SAID[meta.kind] } = {}) {
    const [sure, unsure] = Object.keys(words);
    let timer = 0;
    let isWriting = false;

    const field = make("textarea", { rows: "2", maxlength: "4000" });
    const label = make("label", {}, prompt, field);
    const back = button("Take back my answer", takeBack, "quiet");
    const older = make("div", { class: "older" });
    const buttons = [sure, unsure].map((choice) =>
      button(words[choice], () => choose(choice), choice === sure ? "sure" : ""),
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
        if (given.get(id)?.choice !== sure) given.put(id, { ...meta, choice, text: "" });
        whenSure();
        return;
      }
      if (given.get(id)?.choice !== unsure) {
        const text = (drafts.get(id) ?? "").trim();
        given.put(id, { ...meta, choice, text });
      }
      field.focus();
    }

    function takeBack() {
      stop();
      if (field.value) drafts.set(id, field.value);
      given.put(id, null);
      buttons[0].focus();
    }

    /** Keep what was written since the last time. */
    function flush() {
      if (!isWriting) return;
      stop();
      const text = field.value.trim();
      drafts.set(id, text);
      const answer = given.get(id);
      if (answer?.choice !== unsure || answer.text !== text) {
        given.put(id, { ...meta, choice: unsure, text });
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
      const answer = given.get(id);
      const hasFocus = document.activeElement === field;
      buttons[0].setAttribute("aria-pressed", String(answer?.choice === sure));
      buttons[1].setAttribute("aria-pressed", String(answer?.choice === unsure));
      label.hidden = answer?.choice !== unsure && !hasFocus;
      back.hidden = !answer;
      const lines = remarks(id, answer);
      older.replaceChildren(...lines.map((line) => make("p", {}, line)));
      older.hidden = !lines.length;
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
      return [number, { number, cell, name: cell("Name").textContent, change: row.dataset.change }];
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

  // --- one card at a time: the changes and the questions

  const CHANGES = {
    kind: "entry",
    end: "changes-end",
    prompt: "What is wrong?",
    words: { right: "Right", wrong: "Something is wrong" },
    all: (count) => "Accept all " + count + " remaining changes",
    last: "Accept the last change",
    left: (count, of) => count + " of " + of + " changes are still open.",
    done: (of) => (of ? "All " + of + " changes are judged." : "Nothing on the list has changed."),
    accepted: (count) => count + " changes were accepted just now.",
  };

  const QUESTIONS = {
    kind: "question",
    end: "decided",
    prompt: "What shall it be?",
    words: SAID.question,
    all: (count) => "Accept all " + count + " remaining recommendations",
    last: "Accept the last recommendation",
    left: (count, of) => count + " of " + of + " questions are still open.",
    done: (of) => "All " + of + " questions are answered.",
    accepted: (count) => count + " recommendations were accepted just now.",
  };

  /** The approval of the whole list. It stands after the last change and in the summary. */
  function approval() {
    const answer = ask("approval", { kind: "approval", name: "Parts list" }, "What is missing?");
    const heading = make("h3", {}, "Do you approve this list?");
    return make("div", { class: "approval" }, heading, answer.element);
  }

  /** The cards of a step. "says" has its words, "more" stands after the last card. */
  function prepareCards(step, says, more = []) {
    const cards = step.items;
    const ids = cards.map((card) => card.id);
    const things = cards.map(({ dataset }) => says.kind + "-" + dataset.number);
    const metas = cards.map(({ dataset }) => ({
      kind: says.kind,
      number: Number(dataset.number),
      name: dataset.name,
    }));
    const [sure] = Object.keys(says.words);
    const isOpen = (thing) => !given.get(thing);
    let accepted = []; // what the last "accept all" answered
    let timer = 0;

    const result = make("div", { class: "result" });
    const end = make("div", { class: "item end", id: says.end }, result, ...more);
    const count = make("span");
    const buttons = pager(count);
    const rest = button("", acceptRest, "quiet");
    step.section.classList.add("cards");
    step.section.append(end, make("div", { class: "rest" }, rest), buttons.element);
    step.items = [...cards, end];

    cards.forEach((card, i) => {
      const whenSure = () => {
        clearTimeout(timer);
        // Long enough to see the tick, and for a double tap to stay on this card.
        timer = setTimeout(() => {
          const isLeft = step.at !== i || given.get(things[i])?.choice !== sure;
          if (isLeft) return;
          const later = things.findIndex((thing, j) => j > i && isOpen(thing));
          const at = later >= 0 ? later : things.findIndex(isOpen);
          go(at >= 0 ? ids[at] : end.id, { replace: true });
          focusHeading();
        }, 450);
      };
      const answer = ask(things[i], metas[i], says.prompt, { whenSure, words: says.words });
      one(".words", card).append(answer.element);
      one("h3", card).tabIndex = -1;
    });

    function focusHeading() {
      one("h3", step.items[step.at]).focus({ preventScroll: true });
    }

    function acceptRest() {
      accepted = things.filter(isOpen);
      for (const thing of accepted) {
        given.put(thing, { ...metas[things.indexOf(thing)], choice: sure, text: "" });
      }
      go(end.id, { replace: true });
      focusHeading();
    }

    step.start = () => {
      const open = things.findIndex(isOpen);
      return open >= 0 ? open : ids.length;
    };
    step.open = () => things.filter(isOpen).length;
    step.isDone = () => !step.open();
    step.after = () => go(next(step).id);
    step.show = () => {
      step.items.forEach((item, i) => (item.hidden = i !== step.at));
      // The next picture too, so that it is there when it is wanted.
      for (const card of cards.slice(step.at, step.at + 2)) one("img", card).loading = "eager";
      if (step.at < ids.length) accepted = [];
      scrollTo(0, 0);
    };
    /** On a phone a long text takes its room from the picture, so that the buttons are seen. */
    function fit() {
      const look = cards[step.at] && one(".look", cards[step.at]);
      if (!look || one("textarea", cards[step.at]).offsetParent) return; // not while writing
      look.style.height = "";
      const missing = step.section.offsetHeight - (innerHeight - one("header").offsetHeight);
      if (wide.matches || missing <= 0) return;
      look.style.height = Math.max(180, look.offsetHeight - missing - 1) + "px"; // 1 for rounding
    }
    addEventListener("resize", () => present === step && fit());

    step.leave = () => clearTimeout(timer);
    step.update = () => {
      const open = step.open();
      const isEnd = step.at === ids.length;
      rest.textContent = open === 1 ? says.last : says.all(open);
      rest.parentElement.hidden = !open || isEnd;
      count.textContent = isEnd ? "" : step.at + 1 + " of " + ids.length;
      buttons.update(step, "Next: " + next(step).name);
      const text = open ? says.left(open, ids.length) : says.done(ids.length);
      result.replaceChildren(make("h3", { tabindex: "-1" }, text));
      if (open) {
        const first = () => go(ids[things.findIndex(isOpen)], { replace: true });
        result.append(button("Go to the first open one", first, "main"));
      }
      if (accepted.length) {
        const takeBack = () => {
          for (const thing of accepted.splice(0)) given.put(thing, null);
        };
        result.append(make("p", {}, says.accepted(accepted.length)));
        result.append(button("Take these back", takeBack));
      }
      fit();
    };
  }

  function prepareChanges(step) {
    prepareCards(step, CHANGES, [approval()]);
    step.isDone = () => !step.open() && Boolean(given.get("approval"));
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

    const changed = (section.dataset.changed ?? "").split(" ").filter(Boolean);
    const isJudged = (number) => Boolean(given.get("entry-" + number));
    // An old answer counts again once every change in the region is judged.
    step.isDone = () =>
      Boolean(given.get(id) || (given.old(id) && changed.every(isJudged)));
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

    function changeOf(thing) {
      const { change } = entries.get(numberOf(thing));
      if (given.old(thing)) return "Changed since your answer";
      return !change ? "" : change === "new" ? "New" : "Changed";
    }

    step.update = () => {
      if (items.length) buttons.update(step, "Decision");
      for (const line of all(".line", lines)) {
        const thing = "entry-" + line.dataset.number;
        const choice = given.get(thing)?.choice;
        const said = one(".said", line);
        said.textContent = choice ? SAID.entry[choice] : changeOf(thing);
        said.classList.toggle("wrong", choice === "wrong");
        said.classList.toggle("changed", !choice);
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

  const KINDS = {
    approval: "The whole list",
    question: "Questions",
    region: "Parts of the building",
    entry: "Single entries",
  };
  const FOLDED = 12; // more answers than this are folded

  function prepareSummary(step) {
    const questions = all("#decide .card");
    const regions = steps.filter(({ region }) => region);
    const changes = steps.find(({ id }) => id === "changes");
    const order = [
      ...questions.map((card) => card.id),
      ...regions.map(({ region }) => "region-" + region),
      ...[...entries.keys()].map((number) => "entry-" + number),
    ];
    if (changes) order.unshift("approval");

    const open = make("div");
    const answered = make("div");
    const text = make("textarea", { rows: "10", readonly: "", "aria-label": "My answers" });
    const said = make("p", { role: "status" });
    const copy = button("Copy my answers", copyAnswers, "main");
    text.hidden = true;
    if (changes) step.section.append(approval());
    step.section.append(open, answered, text, make("div", { class: "pager" }, said, copy));

    const nameOf = ({ number, name }) => (number === undefined ? name : number + " " + name);

    /** What nobody has answered: [address, name]. */
    function stillOpen() {
      const cards = questions.filter((card) => !given.get(card.id));
      const parts = regions.filter((region) => !region.isDone());
      const result = [
        ...cards.map(({ id, dataset }) => [id, dataset.number + " " + dataset.name]),
        ...parts.map(({ id, name }) => [id, name + ": is it complete?"]),
      ];
      if (!changes) return result;
      if (!given.get("approval")) result.unshift(["changes-end", "Do you approve this list?"]);
      const count = changes.open();
      const all = changes.items.length - 1;
      // In one line: on their own cards they are quicker to go through.
      const text = "Changes: " + count + " of " + all + " are still open";
      if (count) result.unshift(["changes", text]);
      return result;
    }

    /** Where it can be answered, or nothing if the list no longer has it. */
    function addressOf(base) {
      if (!order.includes(base)) return undefined;
      if (base === "approval") return "changes-end";
      return base.startsWith("region-") ? base.slice("region-".length) : base;
    }

    /** Whether the list no longer asks this question. */
    const isSettled = (base) => parse(base).kind === "question" && !order.includes(base);

    /** Every answer under its heading: [heading, what follows it, rows of {base, answer}]. */
    function groups() {
      // In the order of the page, and at the end what the list lost.
      const rank = (base) => (order.includes(base) ? order.indexOf(base) : order.length);
      const bases = given.bases().sort((a, b) => rank(a) - rank(b));
      const rows = (found, get) => found.map((base) => ({ base, answer: get(base) }));
      const result = Object.entries(KINDS).map(([kind, name]) => {
        const found = bases.filter((base) =>
          parse(base).kind === kind && !isSettled(base) && given.get(base));
        return [name, ", answered", rows(found, given.get)];
      });
      result.push(["Settled questions", "", rows(bases.filter(isSettled), newest)]);
      const old = bases.filter((base) => !isSettled(base) && given.old(base));
      result.push(["Answered before a change", "", rows(old, given.old)]);
      return result.filter(([, , found]) => found.length);
    }

    /** Behind an answer to another list, unless its heading says so already. */
    function remark({ base, answer }, words) {
      const isPlain = !isSettled(base) && answer === given.get(base);
      return isPlain && given.isUnknown(base) ? words : "";
    }

    function line(address, name, row) {
      const content = address ? make("a", { href: "#" + address }) : make("div");
      if (!row) {
        content.append(name);
        content.classList.add("open-one");
      } else {
        const { answer } = row;
        content.append(make("b", {}, name));
        const choice = SAID[answer.kind][answer.choice] + remark(row, " (for an earlier list)");
        content.append(make("span", { class: "said" }, ": " + choice));
        if (answer.text) content.append(make("span", { class: "text" }, answer.text));
      }
      return make("li", {}, content);
    }

    const unfolded = new Set();

    /** One heading with its answers. Many are folded, because the user has seen them. */
    function group([name, suffix, found]) {
      const heading = name + suffix + ": " + found.length;
      const rows = found.map((row) => line(addressOf(row.base), nameOf(row.answer), row));
      const items = make("ul", { class: "answers" }, ...rows);
      if (found.length <= FOLDED) return [make("h3", {}, heading), items];
      const element = make("details", {}, make("summary", {}, heading), items);
      element.open = unfolded.has(name);
      element.addEventListener("toggle", () =>
        element.open ? unfolded.add(name) : element.isConnected && unfolded.delete(name),
      );
      return [element];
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
      // The approval stands above, with its buttons.
      const shown = groups().filter(([name]) => name !== KINDS.approval);
      answered.replaceChildren(...shown.flatMap(group));
      copy.disabled = !store.ids().length;
    };
    step.show = () => {
      said.textContent = "";
      text.hidden = true;
    };

    function asText() {
      const rows = [title + ": my answers", "List " + list];
      for (const [name, , found] of groups()) {
        rows.push("", name);
        for (const row of found) {
          const { answer } = row;
          const choice = SAID[answer.kind][answer.choice];
          const earlier = remark(row, " (for list " + answer.list + ")");
          const words = [nameOf(answer), choice + earlier, answer.text];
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
    if (step.id === "changes") prepareChanges(step);
    else if (step.id === "decide") prepareCards(step, QUESTIONS);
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
