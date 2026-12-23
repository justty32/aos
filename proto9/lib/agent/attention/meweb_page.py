# The meweb page and its local script and stylesheet.

PAGE_HTML = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Attention | aos</title>
  <link rel="stylesheet" href="/app.css">
  <script src="/app.js" defer></script>
</head>
<body>
  <header class="masthead">
    <div>
      <p class="eyebrow">aos / meweb</p>
      <h1>Attention</h1>
      <p class="meta" id="node"></p>
    </div>
    <p class="meta" id="refresh-time">Last refresh: none</p>
  </header>
  <main>
    <p class="banner offline" id="offline" role="alert" hidden>meweb is not running (the aos tree may be down)</p>
    <p class="banner upstream" id="no-key" role="alert" hidden>This browser has no key yet: open the address that "meweb status" shows.</p>
    <p class="banner upstream" id="upstream" role="alert" hidden>the node is not answering</p>
    <p class="banner" id="read-only" role="status" hidden>Read-only: actions are off.</p>
    <p class="banner notice" id="notice" role="status" hidden></p>
    <div class="layout">
      <aside aria-label="User settings">
        <section class="panel" aria-labelledby="presence-heading">
          <h2 id="presence-heading">Presence</h2>
          <p class="pre" id="presence">Not loaded yet.</p>
          <div data-actions hidden>
            <label>Note <input id="state-note" type="text" autocomplete="off"></label>
            <div class="buttons">
              <button id="afk" type="button">AFK</button>
              <button id="back" type="button">Back</button>
            </div>
          </div>
        </section>
        <section class="panel" id="leave" aria-labelledby="leave-heading" hidden>
          <h2 id="leave-heading">Leave time</h2>
          <p class="pre" id="leave-state"></p>
          <div data-actions hidden>
            <label>Time <input id="leave-time" type="time"></label>
            <div class="buttons">
              <button id="set-leave" type="button">Set</button>
              <button id="clear-leave" type="button" class="secondary">Clear</button>
            </div>
          </div>
        </section>
      </aside>
      <div class="work">
        <section class="panel" aria-labelledby="queue-heading">
          <h2 id="queue-heading">Queue</h2>
          <p id="queued">Not loaded yet.</p>
          <p id="outside" hidden></p>
          <div class="buttons" data-actions hidden>
            <button id="next" type="button">Next batch</button>
            <button id="more" type="button" class="secondary">More</button>
          </div>
        </section>
        <section aria-labelledby="open-heading">
          <h2 id="open-heading">Open asks</h2>
          <div class="panel" id="bulk" data-actions hidden>
            <p id="bulk-empty">No unmarked recommendations.</p>
            <p id="bulk-intro" hidden>Answers this will send:</p>
            <ul id="bulk-list" hidden></ul>
            <button id="accept-recommended" type="button">Accept recommended</button>
          </div>
          <div id="open"><p>Not loaded yet.</p></div>
        </section>
        <section aria-labelledby="batch-heading">
          <h2 id="batch-heading">Last batch</h2>
          <div id="batch"><p>No batch shown yet.</p></div>
        </section>
      </div>
    </div>
  </main>
</body>
</html>
'''

APP_JS = r'''"use strict";

const byId = (id) => document.getElementById(id);
const list = (value) => Array.isArray(value) ? value : [];
const text = (value) => value == null ? "" : typeof value === "object" ? JSON.stringify(value) : String(value);
const drafts = new Map();
const boxes = new Map();
let actions = null;
let connected = false;
let sending = false;
let viewSerial = 0;
let activeView = 0;
let openStamp;
let batchStamp;
let bulkIds = [];
const key = pageKey();

// The key comes once, in the address "meweb status" shows (after "#": never sent to a server), and stays in this browser.
function pageKey() {
  const given = new URLSearchParams(window.location.hash.slice(1)).get("key");
  if (given) {
    window.localStorage.setItem("meweb-key", given);
    window.history.replaceState(null, "", "/");
  }
  return given || window.localStorage.getItem("meweb-key") || "";
}

function element(tag, content, className) {
  const node = document.createElement(tag);
  if (content != null) node.textContent = text(content);
  if (className) node.className = className;
  return node;
}

function action(label, callback, className) {
  const button = element("button", label, className);
  button.type = "button";
  button.addEventListener("click", callback);
  return button;
}

function syncControls() {
  const canSend = actions === true && connected && !sending;
  for (const group of document.querySelectorAll("[data-actions]")) {
    group.hidden = actions !== true;
    for (const button of group.querySelectorAll("button")) {
      button.disabled = !canSend || (button.id === "accept-recommended" && !bulkIds.length);
    }
  }
  byId("read-only").hidden = actions !== false;
}

function connection(problem) {
  connected = !problem;
  byId("offline").hidden = problem !== "offline";
  byId("no-key").hidden = problem !== "no-key";
  byId("upstream").hidden = problem !== "upstream";
  syncControls();
}

function notice(message, failed = false) {
  const box = byId("notice");
  box.textContent = message;
  box.classList.toggle("failed", failed);
  box.hidden = !message;
}

function paragraph(parent, value, className) {
  if (value != null && value !== "") parent.append(element("p", value, className));
}

function itemTitle(item) {
  return item.doc?.title || item.id || "Untitled";
}

function answerText(item) {
  const answer = item?.answer;
  if (!answer) return "Answer text unavailable.";
  return [answer.text, [answer.at, answer.via].filter(Boolean).map(text).join(" / ")].filter(Boolean).map(text).join("\n");
}

function itemCard(item, editable) {
  const doc = item.doc || {};
  const card = element("article", null, "card");
  const meta = [item.id, item.type, item.state, item.at].filter(Boolean).map(text).join(" / ");
  paragraph(card, meta, "eyebrow");
  card.append(element("h3", itemTitle(item)));
  if (item.from) paragraph(card, `From: ${text(item.from)}`, "meta");
  if (item.topic) paragraph(card, `Topic: ${text(item.topic)}`, "meta");
  if (item.marks && (!Array.isArray(item.marks) || item.marks.length)) {
    const marks = Array.isArray(item.marks) ? item.marks.map(text).join(", ") : text(item.marks);
    paragraph(card, `Marks: ${marks}`, "marks");
  }
  paragraph(card, doc.text, "pre body-text");
  const options = list(doc.options);
  if (options.length) {
    const rows = element("ul", null, "options");
    for (const option of options) {
      const row = element("li");
      row.append(element("span", [option.key, option.text].filter(Boolean).map(text).join(": "), "pre"));
      paragraph(row, option.then, "pre meta");
      if (editable) {
        const controls = element("div", null, "buttons");
        controls.dataset.actions = "";
        controls.append(action(`Choose ${text(option.key)}`, () => answer(item.id, option.key), "secondary"));
        row.append(controls);
      }
      rows.append(row);
    }
    card.append(rows);
  }
  if (doc.recommend) {
    paragraph(card, `Recommended: ${text(doc.recommend)}`, "recommendation");
    paragraph(card, doc.why, "pre");
  }
  if (list(doc.steps).length) {
    card.append(element("h4", "Steps"));
    const steps = element("ol");
    for (const step of doc.steps) steps.append(element("li", step, "pre"));
    card.append(steps);
  }
  for (const figure of list(doc.figures)) {
    card.append(element("pre", figure?.text ?? figure, "figure"));
  }
  if (doc.detail) paragraph(card, `Detail: ${text(doc.detail)}`, "pre meta");
  if (item.answer) paragraph(card, `Earlier answer:\n${answerText(item)}`, "pre previous");
  if (editable) card.append(answerControls(item));
  return card;
}

function answerControls(item) {
  const fields = element("div", null, "answer-controls");
  fields.dataset.actions = "";
  const label = element("label", "Free answer");
  const box = element("textarea");
  box.rows = 3;
  box.value = drafts.get(item.id) || "";
  box.addEventListener("input", () => drafts.set(item.id, box.value));
  boxes.set(item.id, box);
  label.append(box);
  fields.append(label);
  const buttons = element("div", null, "buttons");
  buttons.append(action("Send answer", () => {
    if (!box.value.trim()) {
      notice("Write an answer first.", true);
      box.focus();
      return;
    }
    answer(item.id, box.value, true);
  }));
  if (item.doc?.recommend) {
    buttons.append(action("Use recommended", () => answer(item.id, item.doc.recommend), "secondary"));
  }
  buttons.append(action("Later", () => change("later", {id: item.id}), "secondary"));
  buttons.append(action("Drop", () => {
    const why = window.prompt("Why drop this ask? (Optional)", "");
    if (why !== null) change("drop", {id: item.id, why});
  }, "danger"));
  fields.append(buttons);
  return fields;
}

function renderOpen(items) {
  const stamp = JSON.stringify(items);
  if (stamp === openStamp) return;
  openStamp = stamp;
  const focused = Array.from(boxes).find(([, box]) => box === document.activeElement);
  const open = byId("open");
  open.replaceChildren();
  boxes.clear();
  for (const item of items) open.append(itemCard(item, true));
  if (!items.length) open.append(element("p", "No open asks.", "meta"));

  const eligible = items.filter((item) => item.type === "ask" && item.state === "shown" && item.doc?.recommend &&
    (Array.isArray(item.marks) ? !item.marks.length : !item.marks));
  bulkIds = eligible.map((item) => item.id);
  const recommendations = byId("bulk-list");
  recommendations.replaceChildren();
  for (const item of eligible) {
    recommendations.append(element("li", `${text(item.id)}: ${text(itemTitle(item))} -> ${text(item.doc.recommend)}`));
  }
  byId("bulk-empty").hidden = !!eligible.length;
  byId("bulk-intro").hidden = !eligible.length;
  recommendations.hidden = !eligible.length;
  syncControls();
  if (focused && actions && boxes.has(focused[0])) {
    const box = boxes.get(focused[0]);
    box.focus({preventScroll: true});
    box.setSelectionRange(focused[1].selectionStart, focused[1].selectionEnd);
  }
}

function renderBatch(batch) {
  const stamp = JSON.stringify(batch);
  if (stamp === batchStamp) return;
  batchStamp = stamp;
  const holder = byId("batch");
  holder.replaceChildren();
  if (!batch) {
    holder.append(element("p", "No batch shown yet.", "meta"));
    return;
  }
  for (const item of list(batch.items)) holder.append(itemCard(item, false));
  if (!list(batch.items).length) holder.append(element("p", "No items in this batch.", "meta"));
  if (list(batch.low).length) paragraph(holder, `Low notes: ${batch.low.map(text).join(", ")}`, "meta");
  if (batch.missed) paragraph(holder, `Notes expired unseen: ${text(batch.missed)}`, "meta");
  if (list(batch.seen).length) paragraph(holder, `Shown earlier: ${batch.seen.map(text).join(", ")}`, "meta");
}

function renderView(view) {
  actions = view.actions === true;
  byId("node").textContent = text(view.node);
  const state = view.user_state || {};
  byId("presence").textContent = [state.state || "Unknown", state.since && `Since ${text(state.since)}`, state.note].filter(Boolean).map(text).join("\n");
  byId("leave").hidden = !view.butler;
  byId("leave-state").textContent = text(view.leave) || "No leave time set.";
  const queued = view.queued || {};
  byId("queued").textContent = `Waiting: ${text(queued.asks ?? 0)} asks, ${text(queued.notes ?? 0)} notes.`;
  const outside = list(view.outside);      // parked rounds with no item: only this line tells that someone waits
  byId("outside").hidden = !outside.length;
  byId("outside").textContent = `Waiting, but not in the queue: ${outside.length} spoken question(s), ` +
    `${outside.map((ids) => text(ids[0])).join(", ")} (someone asked this node directly and waits for a reply). ` +
    "In a terminal, see one: me ls <id>; answer: me answer <id> <words>";
  renderOpen(list(view.open));
  renderBatch(view.batch);
  const now = new Date();
  byId("refresh-time").textContent = `Last refresh: ${now.toLocaleTimeString()}`;
  byId("refresh-time").title = now.toLocaleString();
}

async function refresh() {
  if (activeView) return;
  const ticket = ++viewSerial;
  activeView = ticket;
  try {
    const response = await fetch("/api/view", {cache: "no-store", headers: {"X-Aos-Me": key}});
    if (ticket !== activeView) return;
    if (response.status === 502) {
      connection("upstream");
      return;
    }
    if (response.status === 403) {
      connection("no-key");
      return;
    }
    if (!response.ok) throw new Error("View unavailable");
    const view = await response.json();
    if (ticket !== activeView) return;
    renderView(view);
    connection(null);
  } catch {
    if (ticket === activeView) connection("offline");
  } finally {
    if (ticket === activeView) activeView = 0;
  }
}

async function post(route, data) {
  let response;
  try {
    response = await fetch(`/api/${route}`, {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Aos-Me": key},
      body: JSON.stringify(data),
    });
  } catch {
    connection("offline");
    notice("No reply. Check the current state before sending again.", true);
    return null;
  }
  if (response.status === 502) connection("upstream");
  let body;
  try {
    body = await response.json();
  } catch {
    notice("No usable reply. Check the current state before sending again.", true);
    return null;
  }
  if (response.status === 403 && body.error === "read-only") {
    actions = false;
    syncControls();
  }
  return {response, body};
}

async function change(route, data, options = {}) {
  if (sending || !connected || !actions) return;
  sending = true;
  // A poll started before this write must not replace its result.
  activeView = 0;
  syncControls();
  notice("");
  try {
    let result = await post(route, data);
    if (route === "answer" && result?.response.status === 409) {
      const earlier = `Earlier answer:\n${answerText(result.body.item)}`;
      notice(earlier);
      if (!window.confirm(`${earlier}\n\nsend as a correction?`)) return;
      result = await post(route, {...data, correct: true});
    }
    if (!result) return;
    const {response, body} = result;
    if (!response.ok || body.ok !== true) {
      notice([body.error, body.out].filter(Boolean).map(text).join("\n") || `Request failed (${response.status}).`, true);
      return;
    }
    if (route === "next") renderBatch(body.batch);
    if (options.sent) options.sent();
    notice(text(body.out).trim() || "Done.");
    await refresh();
  } finally {
    sending = false;
    syncControls();
  }
}

function answer(id, value, free = false) {
  change("answer", {id, text: value, correct: false}, {sent: () => {
    if (free && drafts.get(id) === value) {
      drafts.delete(id);
      if (boxes.has(id)) boxes.get(id).value = "";
    }
  }});
}

for (const state of ["afk", "back"]) {
  byId(state).addEventListener("click", () => change("state", {state, note: byId("state-note").value}));
}
byId("set-leave").addEventListener("click", () => {
  const time = byId("leave-time").value;
  if (time) change("leave", {time});
  else byId("leave-time").reportValidity();
});
byId("leave-time").required = true;
byId("clear-leave").addEventListener("click", () => change("leave", {time: "clear"}, {sent: () => {
  byId("leave-time").value = "";
}}));
byId("next").addEventListener("click", () => change("next", {more: false}));
byId("more").addEventListener("click", () => change("next", {more: true}));
byId("accept-recommended").addEventListener("click", () => {
  if (bulkIds.length) change("recommended", {ids: bulkIds.slice()});
});
refresh();
window.setInterval(() => { if (!sending) refresh(); }, 10000);
'''

APP_CSS = '''[hidden] { display: none !important; }

:root {
  color-scheme: light;
  --ink: #1d322c;
  --muted: #4d6056;
  --pine: #175345;
  --pine-dark: #103c33;
  --line: #ced9cd;
  --paper: #fffdf7;
  --warm: #f0e5cc;
  --rust: #8d3025;
  background: #f5f4eb;
  color: var(--ink);
  font: 15px/1.55 Verdana, sans-serif;
}

*, *::before, *::after { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  background: radial-gradient(ellipse at 0 0, #dceade, transparent 62%), linear-gradient(115deg, #f5f4eb, #f7eedb);
}
.masthead, main { max-width: 72rem; margin: 0 auto; padding: 1.25rem clamp(.9rem, 4vw, 2.5rem); }
.masthead {
  display: flex;
  align-items: end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .4rem 1.5rem;
  border-bottom: 1px solid var(--line);
}
h1, h2, h3 { font-family: Georgia, serif; line-height: 1.12; overflow-wrap: anywhere; }
h1 { font-size: clamp(2.6rem, 7vw, 4.4rem); font-weight: normal; letter-spacing: -.045em; margin: 0 0 .35rem; }
h2 { font-size: 1.6rem; margin: 0 0 .65rem; }
h3 { font-size: 1.4rem; margin: 0 0 .55rem; }
h4 { margin: .8rem 0 .25rem; }
p { margin: 0 0 .55rem; overflow-wrap: anywhere; }
.eyebrow {
  color: var(--pine);
  font: bold .76rem/1.5 "Courier New", monospace;
  letter-spacing: .09em;
  text-transform: uppercase;
  margin: 0 0 .25rem;
}
.meta { color: var(--muted); font-size: .84rem; }
#refresh-time { white-space: nowrap; }
.layout { display: grid; grid-template-columns: minmax(12rem, 15rem) minmax(0, 1fr); gap: clamp(1rem, 3vw, 2rem); }
.layout aside, .work { min-width: 0; }
.work { animation: enter .26s ease-out both; }
@keyframes enter { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .work { animation: none; } }
.panel, .card {
  padding: .9rem 1.05rem;
  margin: 0 0 .8rem;
  border: 1px solid var(--line);
  border-radius: .4rem;
  background: var(--paper);
  min-width: 0;
  overflow-wrap: anywhere;
}
.card { border-left: .24rem solid var(--pine); }
.work > section { margin-bottom: 1.35rem; }
.banner {
  margin-bottom: .75rem;
  padding: .55rem .8rem;
  border-left: .24rem solid var(--pine);
  background: #e6eee3;
}
.offline, .failed { background: #f8e2dd; border-color: var(--rust); color: #75261f; }
.upstream, .marks { background: var(--warm); border-color: #94621f; color: #583913; }
.marks { padding: .2rem .45rem; }
.notice, .pre { white-space: pre-wrap; overflow-wrap: anywhere; }
.previous { border-left: .15rem solid var(--line); padding-left: .6rem; }
.body-text { margin-top: .65rem; }
.recommendation { color: var(--pine-dark); font-weight: bold; }
ul, ol { margin: .35rem 0 .7rem; padding-left: 1.5rem; }
li { overflow-wrap: anywhere; }
.options > li + li { margin-top: .6rem; }
.figure { max-width: 100%; overflow: auto; padding: .65rem; background: #eff2ea; }
.answer-controls { margin-top: .85rem; padding-top: .7rem; border-top: 1px solid var(--line); }
label { display: block; font-size: .86rem; font-weight: bold; }
input, textarea {
  display: block;
  width: 100%;
  margin: .25rem 0 .55rem;
  border: 1px solid #82968a;
  border-radius: .25rem;
  background: #fff;
  color: var(--ink);
  padding: .45rem .5rem;
  font: inherit;
  font-weight: normal;
}
textarea { resize: vertical; }
.buttons { display: flex; flex-wrap: wrap; gap: .4rem; margin: .35rem 0 .15rem; }
button {
  border: 1px solid var(--pine);
  border-radius: .25rem;
  padding: .4rem .65rem;
  background: var(--pine);
  color: #fff;
  font: inherit;
  font-size: .85rem;
  cursor: pointer;
}
button.secondary { background: var(--paper); color: var(--pine-dark); }
button.danger { background: var(--paper); color: var(--rust); border-color: var(--rust); }
button:hover:not(:disabled) { box-shadow: inset 0 0 0 1px currentColor; }
button:disabled { opacity: .5; cursor: default; }
:focus-visible { outline: 2px solid #9a5019; outline-offset: 2px; }
@media (max-width: 42rem) {
  .layout { grid-template-columns: minmax(0, 1fr); gap: .45rem; }
  .masthead { align-items: start; }
}
'''
