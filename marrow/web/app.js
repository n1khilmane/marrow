{
  const $ = (id) => document.getElementById(id);
  // Private browsing can block storage. The pages still work without it.
  const store = {
    get(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } },
    set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* not saved */ } },
  };
  const make = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props);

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
