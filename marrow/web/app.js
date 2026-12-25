{
  const $ = (id) => document.getElementById(id);
  // Private browsing can block storage. The pages still work without it.
  const store = {
    get(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } },
    set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* not saved */ } },
  };
  const make = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props);

  // Whiteboard: pen outlines at each box's real size, then draw things as they come into view
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const NS = "http://www.w3.org/2000/svg";
  const outline = (box, seed) => {
    let n = seed * 97 + 13;
    const j = (size) => ((n = (n * 1103515245 + 12345) % 2147483648) / 2147483648 - 0.5) * 2 * size;
    const w = box.offsetWidth, h = box.offsetHeight;
    const p = (x, y) => `${(x + j(2.5)).toFixed(1)} ${(y + j(2.5)).toFixed(1)}`;
    const side = (x1, y1, x2, y2) => `C${p(x1 + (x2 - x1) * 0.3, y1 + (y2 - y1) * 0.3)} ${p(x1 + (x2 - x1) * 0.7, y1 + (y2 - y1) * 0.7)} ${p(x2, y2)}`;
    return `M${p(3, 1)}${side(3, 1, w, 2)}${side(w, 2, w - 1, h)}${side(w - 1, h, 1, h - 1)}${side(1, h - 1, 2, -4)}`;
  };
  const boxes = [...document.querySelectorAll(".box")];
  const fit = (box) => box.querySelector(".outline path").setAttribute("d", outline(box, boxes.indexOf(box) + 1));
  for (const box of boxes) {
    const svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path");
    svg.setAttribute("class", "outline");
    svg.setAttribute("aria-hidden", "true");
    path.setAttribute("pathLength", "1");
    svg.append(path);
    box.prepend(svg);
    box.classList.add("drawn");
    fit(box);
  }
  if (self.ResizeObserver) {
    const sizes = new ResizeObserver((entries) => entries.forEach((entry) => fit(entry.target)));
    boxes.forEach((box) => sizes.observe(box));
  }
  const play = (board) => {
    const marks = [...board.querySelectorAll("path, .word, text, .bar")];
    // The arrow comes after the words of its own box, which is the order in the page
    const length = Math.min(4.5, marks.length * 0.2), each = length / Math.max(marks.length, 1);
    marks.forEach((mark, i) => {
      mark.style.setProperty("--at", `${(i * each).toFixed(2)}s`);
      mark.style.setProperty("--for", `${Math.max(0.25, each * 1.6).toFixed(2)}s`);
    });
    board.classList.remove("wait", "play");
    void board.getBoundingClientRect();
    board.classList.add("play");
  };
  const marks = [...document.querySelectorAll("mark")];
  if (!still && self.IntersectionObserver) {
    const swipe = new IntersectionObserver((entries) => {
      for (const { isIntersecting, target } of entries) {
        if (!isIntersecting) continue;
        swipe.unobserve(target);
        target.classList.add("lit");
        target.classList.remove("dry");
      }
    }, { rootMargin: "0px 0px -12% 0px" });
    for (const mark of marks) { mark.classList.add("dry"); swipe.observe(mark); }
  }
  const boards = [...document.querySelectorAll(".board, .scene")];
  if (!still && self.IntersectionObserver) {
    const seen = new IntersectionObserver((entries) => {
      for (const { isIntersecting, target } of entries) if (isIntersecting) { seen.unobserve(target); play(target); }
    }, { rootMargin: "0px 0px -20% 0px" });
    for (const board of boards) {
      board.classList.add("wait");
      seen.observe(board);
      const button = board.querySelector(".replay");
      if (button) { button.hidden = false; button.addEventListener("click", () => play(board)); }
    }
    // Words must never stay hidden: draw anything on screen that the observer missed
    addEventListener("scrollend", () => setTimeout(rescue, 1500));
    setTimeout(rescue, 2000);
    function rescue() {
      for (const board of boards) {
        const { top, bottom } = board.getBoundingClientRect();
        if (board.classList.contains("wait") && top < innerHeight * 0.8 && bottom > 0) play(board);
      }
    }
  }

  // Digest page: how much to show
  const depth = document.querySelector(".depth");
  if (depth) {
    const show = (level) => { document.body.dataset.show = level; };
    const saved = String(store.get("marrow-depth", 3));
    for (const input of depth.querySelectorAll("input")) {
      input.checked = input.value === saved;
      input.addEventListener("change", () => { store.set("marrow-depth", +input.value); show(input.value); });
    }
    show(saved);
    depth.hidden = false;
  }

  // Papers: guess the surprising result before reading it
  for (const game of document.querySelectorAll(".guess")) {
    const buttons = [...game.querySelectorAll(".options button")], answer = game.querySelector("details");
    game.querySelector(".options").hidden = false;
    answer.hidden = true;
    for (const button of buttons) button.addEventListener("click", () => {
      const right = "right" in button.dataset;
      for (const other of buttons) { other.disabled = true; other.classList.toggle("right", "right" in other.dataset); }
      button.classList.add("picked");
      game.querySelector(".verdictline").textContent = right ? "Good guess!" : "Not quite. That's why it's worth reading.";
      answer.hidden = false;
      game.classList.add("played");
      answer.open = true;
    });
  }

  // Library: search and topic filter
  if ($("find")) {
    const rows = [...document.querySelectorAll(".cards li")];
    const filter = () => {
      const words = $("find").value.toLowerCase().split(/\s+/).filter(Boolean);
      const topic = $("topic").value;
      for (const row of rows) {
        const text = row.textContent.toLowerCase();
        row.hidden = !words.every((w) => text.includes(w)) || (topic && row.dataset.topic !== topic);
      }
      $("none").hidden = rows.some((row) => !row.hidden);
    };
    $("find").addEventListener("input", filter);
    $("topic").addEventListener("change", filter);
  }

  // Recall: each right answer pushes the question further out; a miss brings it back tomorrow
  if ($("cards")) {
    const DAY = 864e5, GAPS = [1, 3, 7, 21, 60];
    const cards = JSON.parse($("cards").textContent);
    const progress = store.get("marrow-recall", {});
    const dueAt = (card) => progress[card.key]?.due ?? Date.parse(card.made) + DAY;
    let early = false;
    const next = () => {
      const now = Date.now();
      const due = cards.filter((card) => dueAt(card) <= now).sort((a, b) => dueAt(a) - dueAt(b));
      const box = $("card");
      box.replaceChildren();
      if (!cards.length) { $("due").textContent = "Questions appear here after your first digest."; return; }
      $("due").textContent = due.length ? `${due.length} to answer now.` : "Nothing due.";
      const card = due[0] ?? (early ? [...cards].sort((a, b) => dueAt(a) - dueAt(b))[0] : null);
      if (!card) {
        const when = new Date(Math.min(...cards.map(dueAt)));
        box.append(make("h2", `Next question on ${when.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}`));
        const go = make("button", "Practise one now", { className: "quiet" });
        go.addEventListener("click", () => { early = true; next(); });
        box.append(go);
        return;
      }
      early = false;
      const reveal = make("button", "Show the answer");
      reveal.addEventListener("click", () => {
        const row = make("div", "", { className: "row" });
        const grade = (right) => () => {
          const step = right ? Math.min((progress[card.key]?.step ?? -1) + 1, GAPS.length - 1) : 0;
          progress[card.key] = { step, due: Date.now() + GAPS[step] * DAY };
          store.set("marrow-recall", progress);
          next();
        };
        const yes = make("button", "I had it"), no = make("button", "I missed it", { className: "quiet" });
        yes.addEventListener("click", grade(true));
        no.addEventListener("click", grade(false));
        row.append(yes, no);
        reveal.replaceWith(make("p", card.answer, { className: "answer" }), row);
        yes.focus();
      });
      const from = make("p", "From ");
      from.append(make("a", card.from, { href: card.page }));
      box.append(make("h2", card.question), reveal, from);
    };
    next();
  }

  // Front page on your own computer: paste a link, wait, open the digest
  if ($("add")) {
    const say = (text) => { $("status").textContent = text; };
    const call = async (path, options) => {
      const reply = await fetch(path, { headers: { "X-Marrow": "1", "Content-Type": "application/json" }, ...options });
      const data = await reply.json();
      if (!reply.ok) throw new Error(data.error);
      return data;
    };
    $("add").addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = $("add").querySelector("button");
      button.disabled = true;
      say("Starting...");
      try {
        const { job } = await call("api/digest", { method: "POST", body: JSON.stringify({ url: $("url").value }) });
        for (;;) {
          const state = await call(`api/jobs/${job}`);
          if (state.error) throw new Error(state.error);
          if (state.page) { location.href = state.page; return; }
          say(state.note);
          await new Promise((done) => setTimeout(done, 1200));
        }
      } catch (error) {
        say(error.message || "Lost contact with marrow. Is it still running?");
        button.disabled = false;
      }
    });
  }
}
