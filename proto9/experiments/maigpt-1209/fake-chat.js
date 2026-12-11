// fake-chat.js: the state, the input box, the model and effort buttons, sending and the answers of fake-chat.html (see its first comment); the side list is in fake-chat-side.js.
'use strict';
const MODELS = [
  ['Claude Haiku 5.5 (Bedrock)', ['預設', '多模態', '思考']],
  ['Claude Sonnet 5.5 (Bedrock)', ['多模態', '思考']],
  ['Gemini 3.8 (Vertex AI)', ['多模態', '思考']],
  ['GPT-6.1 Sol (Bedrock)', ['多模態']],
  ['GPT-6.1 Terra (Bedrock)', ['多模態']],
  ['GPT-6 Luna (Bedrock)', ['多模態']],
  ['Grok 4.7 (Bedrock)', ['多模態']],
];
const EFFORTS = [['預設', '跟隨助理設定'], ['關閉', '不進行思考'], ['低', '更快回應'], ['中', '平衡速度與深度'], ['高', '更深入的推理']];
const $ = (s) => document.querySelector(s);
const uuid = () => (crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => (Math.random() * 16 | 0).toString(16)));
const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };
// the chats, kept over reloads: {next, convs: [{id, title, msgs: [{r: 'u'|'a', t}], old?}]}; a chat is in it from its first message
const DB = JSON.parse(localStorage.getItem('aosFakeConvs') || '{"next": 1, "convs": []}');
const save = () => localStorage.setItem('aosFakeConvs', JSON.stringify(DB));
const newId = () => { const id = 'f' + DB.next++; save(); return id; };
// the page's own state (Vue-like): the text that gets sent is S.draft, changed only by input events
const S = {
  draft: '', busy: false, timer: null, btn: 'send', cur: null, panel: null,
  model: localStorage.getItem('fake-model') || 'Grok 4.7 (Bedrock)',
  effort: localStorage.getItem('fake-effort') || '預設',
};
const msgs = $('#msgs');
const P = new URLSearchParams(location.search);
const LIM = { maxlength: +P.get('maxlength') || 0, cut: +P.get('cut') || 0, block: +P.get('block') || 0, lateeffort: +P.get('lateeffort') || 0, freeze: +P.get('freeze') || 0,
  staybox: +P.get('staybox') || 0, trusted: !!P.get('trusted'), deaf: !!P.get('deaf'), redraw: +P.get('redraw') || 0, linger: window.__fakeLinger || 0 };
S.research = P.get('research');
// hidden=1 is played by fake-env.js (first in <head>: the browser's fake, before any other code)
LIM.hidden = !!window.__fakeHidden;
// idlate=ms (kept in this tab): a new chat's address gets its id ms later than it would (-1: never; fake-chat-side.js newAddress)
if (P.get('idlate')) sessionStorage.setItem('fake-idlate', P.get('idlate'));
LIM.idlate = +(sessionStorage.getItem('fake-idlate') || 0);
// the answer's timing: the page's own timers, or (net=1, fake-env.js) a Worker's, as network events would come
const NET = window.__fakeNet || { timeout: (f, ms) => setTimeout(f, ms), interval: (f, ms) => setInterval(f, ms), clear: (id) => clearInterval(id) };
// raf=1 (kept in this tab): the same swap on the browser's own frames, nothing faked (for a tab the browser really hides)
if (P.get('raf')) sessionStorage.setItem('fake-raf', '1');
LIM.raf = LIM.hidden || sessionStorage.getItem('fake-raf') === '1';
// window.__fakeFrames: how many frames this page asked for and how many ran (for measuring what a script does to them)
window.__fakeFrames = { asked: 0, ran: 0 };
const frame1 = (cb) => { window.__fakeFrames.asked++; requestAnimationFrame((t) => { window.__fakeFrames.ran++; cb(t); }); };   // looked up at call time
const frame = (cb) => frame1(() => frame1(cb));   // as Vue's <Transition> waits
// the input part: a new one each time it is drawn, and drawn a moment late (on load and after 新對話), as on the real page
function dropBox() { const b = $('#box'); if (b) b.remove(); }
// staybox=ms (the real page's timeline, measured 12-10): after 新對話 the address changes at 0.4 s, the old box stays
// (empty, dead: typing in it does nothing) until ms, then none for 0.6 s, then a new one (fake-chat-side.js);
// trusted: the box takes only the browser's own input events; deaf: it takes none
function drawBox(later) {
  const o = $('#box');
  if (LIM.staybox && o) { o.dead = true; setTimeout(() => o.remove(), LIM.staybox); } else dropBox();
  setTimeout(() => {
    dropBox();
    const b = el('<div id="box"><textarea data-v-e927d4f2="" name="text" placeholder="請輸入您想問的問題" class="w-full resize-none outline-transparent bg-transparent"></textarea>' +
      '<div id="row"><span id="chip-slot"></span><button type="button" aria-label="新增">+</button><span id="think-slot"></span><span id="model-slot"></span><span id="btn-slot"></span></div></div>');
    const t = b.querySelector('textarea');
    if (LIM.maxlength) t.maxLength = LIM.maxlength;
    t.value = S.draft;
    t.addEventListener('input', (e) => {
      if (b.dead || LIM.deaf || (LIM.trusted && !e.isTrusted)) return;
      if (LIM.cut && t.value.length > LIM.cut) t.value = t.value.slice(0, LIM.cut);   // a page that cuts what is typed
      S.draft = t.value; paint();
    });
    $('main').appendChild(b);
    if (LIM.redraw && !LIM.redrawn) {   // redraw=ms: ms after the first text typed, the box is swapped for a new empty one (as 12-10, claude-win, saw after the quiet call)
      t.addEventListener('input', () => {
        if (LIM.redrawn || !t.value) return;
        LIM.redrawn = true;
        setTimeout(() => { S.draft = ''; const o = $('#box'); if (o) o.remove(); drawBox(0); }, LIM.redraw);
      });
    }
    S.effortAt = Date.now() + LIM.lateeffort;
    if (LIM.lateeffort) setTimeout(paint, LIM.lateeffort + 10);
    paint();
  }, later);
}
const ta = () => $('#box textarea') || { value: '' };
const short = (m) => m.replace(/ \(.*\)$/, '');
const thinks = () => MODELS.find((m) => m[0] === S.model)[1].includes('思考');
function setAddress(id) { history.pushState(null, '', location.pathname + (id ? '?conversation=' + id : '')); }
function closePanels() { for (const p of document.querySelectorAll('.model-selector-panel, .thinking-effort-popover')) p.remove(); S.panel = null; }

function paint() {
  // the send / stop button: swapped whole (never the same element), with a gap where neither is there
  paintSide();
  const slot = $('#btn-slot');
  if (!slot) return;
  const have = slot.firstChild ? slot.firstChild.dataset.kind : 'none';
  if (have !== S.btn) {
    slot.innerHTML = '';
    if (S.btn === 'send') {
      const b = el('<button data-v-e927d4f2="" class="css-n8qk3n ant-btn ant-btn-circle ant-btn-primary transition-all duration-300" type="button" data-kind="send"><svg class="iconify iconify--ion" viewBox="0 0 512 512" width="14" height="14"><path d="M256 64v384" stroke="#fff"/></svg></button>');
      b.onclick = send;
      slot.appendChild(b);
    } else if (S.btn === 'stop') {
      const b = el('<button data-v-e927d4f2="" class="css-n8qk3n ant-btn ant-btn-circle ant-btn-default stop-response-btn" type="button" data-kind="stop"><svg class="iconify iconify--mdi" viewBox="0 0 24 24" width="14" height="14"><rect x="6" y="6" width="12" height="12"/></svg></button>');
      b.onclick = () => stopNow(' (stopped)');
      slot.appendChild(b);
    }
  }
  if (S.btn === 'send') slot.firstChild.disabled = !S.draft.trim();
  // the model button and, for models that think, the effort button
  const ms = $('#model-slot');
  ms.innerHTML = '';
  const mb = el('<button type="button" class="model-selector-trigger"></button>');
  mb.setAttribute('aria-label', '選擇模型: ' + short(S.model));
  mb.textContent = short(S.model);
  mb.onclick = modelClick;
  ms.appendChild(mb);
  const ts = $('#think-slot');
  ts.innerHTML = '';
  const cs = $('#chip-slot');
  cs.innerHTML = '';
  if (S.research) {
    const c = el('<button type="button" class="selected-chip inline-flex items-center gap-1.5 px-3 py-1 text-sm font-medium rounded-full border" title="深度研究">深度研究<span class="chip-x">×</span></button>');
    c.querySelector('.chip-x').onclick = (ev) => { ev.stopPropagation(); if (S.research === '1') { S.research = null; paint(); } };
    cs.appendChild(c);
  }
  if (thinks() && Date.now() >= (S.effortAt || 0)) {
    const tb = el('<button type="button" class="thinking-trigger"></button>');
    tb.textContent = S.effort;
    tb.onclick = effortClick;
    ts.appendChild(tb);
  }
}
function modelClick() {
  if (S.cur && S.cur.msgs.length) {     // the real page: 對話開始後即無法更換模型
    const t = el('<div class="ant-tooltip">對話開始後即無法更換模型</div>');
    document.body.appendChild(t); setTimeout(() => t.remove(), 1500);
    return;
  }
  if (S.panel === 'model') { closePanels(); return; }
  closePanels(); S.panel = 'model';
  const p = el('<div class="model-selector-panel"><input role="combobox" aria-label="搜尋模型…"></div>');
  MODELS.forEach(([name, tags], i) => {
    const o = el('<div role="option"></div>');
    o.id = 'model-selector-v-7-option-' + i;
    o.setAttribute('aria-selected', String(name === S.model));
    o.innerHTML = '<span class="name"></span>' + tags.map((t) => '<span class="tag">' + t + '</span>').join('');
    o.querySelector('.name').textContent = name;
    o.onclick = () => { S.model = name; localStorage.setItem('fake-model', name); closePanels(); paint(); };
    p.appendChild(o);
  });
  document.body.appendChild(p);
}
function effortClick() {
  if (S.panel === 'effort') { closePanels(); return; }
  closePanels(); S.panel = 'effort';
  const p = el('<div class="ant-popover thinking-effort-popover"><div class="ant-popover-title">思考力度</div></div>');
  for (const [label, about] of EFFORTS) {
    const b = el('<button type="button" class="thinking-opt"><span class="thinking-opt__label"></span><span class="thinking-opt__desc"></span></button>');
    if (label === S.effort) b.classList.add('thinking-opt--active');
    b.querySelector('.thinking-opt__label').textContent = label;
    b.querySelector('.thinking-opt__desc').textContent = about;
    b.onclick = () => { S.effort = label; localStorage.setItem('fake-effort', label); closePanels(); paint(); };
    p.appendChild(b);
  }
  document.body.appendChild(p);
}
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Escape') return;
  closePanels();
  for (const d of document.querySelectorAll('.ant-dropdown')) d.classList.add('ant-dropdown-hidden');
});

// the messages of a chat, drawn as the page does after a reload (and when it is picked in the side list)
function show(c) {
  msgs.innerHTML = '';
  c.msgs.forEach((m, k) => {
    const u = m.r === 'u';
    const e = el('<div class="max-w-full message-item ' + (u ? 'message-client' : 'message-agent') + '"><div class="' + (u ? 'markdown-renderer' : 'message-content-with-citations') + '"><p class="paragraph-node"></p></div></div>');
    e.setAttribute('index', String(k)); e.querySelector('p').textContent = m.t;
    if (!u) e.appendChild(el('<div data-testid="message-feedback-actions"><div>複製</div></div>'));
    msgs.appendChild(e);
  });
}
function send() {
  const text = S.draft;
  if (!text.trim() || S.busy) return;
  if (LIM.block && text.length > LIM.block) return;     // a page that refuses long messages without a word
  S.draft = ''; ta().value = '';
  if (LIM.freeze && text.length > 5000) {   // the page freezes on a long message, then shows it a moment later
    setTimeout(() => { const end = Date.now() + LIM.freeze; while (Date.now() < end) { /* frozen */ } setTimeout(() => sent(text), 500); }, 0);
    return;
  }
  sent(text);
}
function sent(text) {
  if (!S.cur) { S.cur = { id: newId(), title: null, msgs: [] }; newAddress(S.cur.id, 0); }
  const c = S.cur;
  if (!c.msgs.length) { c.title = text.split('\n')[0].slice(0, 20); DB.convs.unshift(c); }
  c.msgs.push({ r: 'u', t: text }); save();
  const n = msgs.querySelectorAll('.message-item').length;   // (index of this message)
  const u = el('<div class="max-w-full message-item message-client" message-controller="[object Object]"><div class="markdown-renderer"><p class="paragraph-node" typewriter="false"></p></div></div>');
  u.setAttribute('index', String(n + 1)); u.id = 'message-item-' + uuid();
  u.querySelector('p').textContent = text;
  msgs.appendChild(u);
  const said = text;
  S.busy = true; S.btn = 'none'; paint();
  NET.timeout(() => { if (S.busy) { S.btn = 'stop'; paint(); } }, 200);      // the gap: neither button there
  if (said.includes('TOO FAST')) {
    setTimeout(() => { msgs.appendChild(el('<div class="fake-error">請求太頻繁，請稍後再試 (429)</div>')); S.busy = false; S.btn = 'send'; paint(); }, 500);
    return;
  }
  const turn = c.msgs.filter((m) => m.r === 'u').length;
  let reply = 'turn ' + turn + ' on ' + c.id + ': you said ' + said.length + ' chars, ends ' + said.slice(-20);
  let step = Math.max(7, Math.ceil(reply.length / 80)), every = 30;
  if (said.includes('SLOW') || said.includes('STOP ME')) { reply = 'slow '.repeat(100); step = 1; every = 300; }
  if (said.includes('LOG ME OUT')) reply = 'bye';
  if (said.includes('ASK BACK')) reply = said.includes('ASK BACK EMPTY') ? '' : '你還沒說要做什麼。先選一個方向。';
  if (said.includes('SORRY')) reply = '很抱歉，系統暫時無法處理您的請求。請稍後再試。\nSorry, the system is temporarily unable to process your request. Please try again later.';
  if (S.research) reply = 'DEEP RESEARCH PLAN (1 of 7 sub-questions). 是否要依照此研究計畫進行？';
  if (said.includes('ECHO ALL')) reply = said;
  if (said.includes('LIST CHATS')) reply = 'chats: ' + DB.convs.map((x) => x.id).join(' ');   // the side list's chats, for tests
  if (said.includes('WHICH MODEL')) reply = 'model: ' + S.model + ', effort: ' + (thinks() ? S.effort : '-');
  if (said.includes('WHERE')) reply = 'address: ' + location.search + location.hash;
  if (said.includes('HOW MANY CHATS')) reply = 'chats in the side list: ' + DB.convs.map((x) => x.id).sort().join(' ');
  if (said.includes('UNMARKED')) c.unmarked = true;
  const a = el('<div class="max-w-full message-item message-agent" message-controller="[object Object]"></div>');
  a.setAttribute('index', String(n)); a.id = 'message-item-' + uuid();
  if (!(thinks() && S.effort === '關閉')) {
    a.appendChild(el('<div class="reasoning"><button type="button" class="reasoning-trigger">已思考</button><div class="markdown-renderer"><p class="paragraph-node">THINKING: what does the user want here</p></div></div>'));
  }
  const body = el('<div class="message-content-with-citations"></div>');
  if (reply) a.appendChild(body);       // ASK BACK EMPTY: only a tool step, no text part (as seen 12-09)
  else a.appendChild(el('<div class="tool-step">已使用工具</div>'));
  NET.timeout(() => {
    if (!S.busy) return;
    msgs.appendChild(a);
    let k = 0;
    S.timer = NET.interval(() => {
      k += step;
      // the renderer is rebuilt on every tick (a long answer may be redrawn while it is written)
      const r = el('<div class="markstream-vue markdown-renderer stream-markdown"><p class="paragraph-node" typewriter="true"></p></div>');
      r.querySelector('p').textContent = reply.slice(0, k);
      body.replaceChildren(r);
      if (said.includes('STOP ME') && k >= 8) { stopNow(''); return; }      // stopped in the tab: no finished row
      if (k >= reply.length) finish(a, said, c, reply);
    }, every);
  }, 600);
}
function stopNow(note) {
  NET.clear(S.timer); S.timer = null; S.busy = false; S.btn = LIM.linger ? 'stop' : 'none'; paint();   // stoplinger=ms: the stop button stays
  const bodies = msgs.querySelectorAll('.message-agent .message-content-with-citations p');
  if (note && bodies.length) bodies[bodies.length - 1].textContent += note;
  setTimeout(() => { S.btn = 'send'; paint(); }, LIM.linger || 300);
}
function finish(a, said, c, reply) {
  NET.clear(S.timer); S.timer = null; S.busy = false;
  c.msgs.push({ r: 'a', t: reply }); save();
  S.btn = 'none';                       // the stop button goes and the row shows up at the same moment
  a.appendChild(el('<span class="time">10:00</span>'));
  a.appendChild(el('<div data-testid="message-feedback-actions" class="flex cursor-pointer text-xs"><div data-testid="message-feedback-copy">複製</div>' +
    '<div data-testid="message-feedback-like">讚</div><div data-testid="message-feedback-dislike">倒讚</div><div data-testid="message-feedback-fork">分支</div></div>'));
  paint();
  setTimeout(() => { S.btn = 'send'; paint(); }, 300);
  if (said.includes('ASK BACK')) {
    // the real one (seen 12-09): the panel takes the input box's place until an option or 略過 is clicked
    const p = el('<div class="ask-tray ask-tray--single"><span class="ask-tray__label">你希望這支程式做什麼？</span>' +
      '<button class="ask-tray__close-btn" aria-label="關閉"></button><button class="ask-tray__pill ask-tray__pill--active" tabindex="-1">基礎練習</button>' +
      '<button class="ask-tray__pill" tabindex="-1">資料結構</button><button class="ask-tray__skip-btn">略過</button><div>↑↓ 切換 · Enter 選取 · Esc 略過</div></div>');
    p.querySelector('.ask-tray__skip-btn').onclick = () => { p.remove(); drawBox(0); };
    const show = () => { dropBox(); $('main').appendChild(p); };
    if (said.includes('ASK BACK LATE')) setTimeout(show, 3000); else show();   // LATE: after the answer was taken
  }
  if (said.includes('NEW ID')) history.replaceState(null, '', location.pathname + '?conversation=' + uuid());
  if (said.includes('LOG ME OUT')) setTimeout(() => { document.body.innerHTML = '<form id="login"><h1>請登入</h1><input name="u"></form>'; }, 2000);
  if (said.includes('RELOAD ME')) setTimeout(() => location.reload(), 1500);
  if (said.includes('ALL CHATS')) setTimeout(showChats, 1500);
}

if (P.get('seed') && !DB.convs.some((x) => x.old)) {   // a chat the script did not open
  DB.convs.push({ id: newId(), title: 'old chat', old: true, msgs: [{ r: 'u', t: 'an older question' }, { r: 'a', t: 'an older answer' }] }); save();
}
if (P.get('conversation')) {            // opened by its address: the chat's earlier messages, or an empty page
  const c = DB.convs.find((x) => x.id === P.get('conversation'));
  if (c) { S.cur = c; show(c); } else $('#title').textContent = '找不到這段對話';
}
if (P.get('draft')) S.draft = P.get('draft');
if (P.get('decoy')) {                   // decoy=1: a hidden textarea and a disabled button that match the input box's and the send button's selectors, first in the page
  document.body.prepend(el('<textarea name="text" style="display:none"></textarea>'), el('<button type="button" class="ant-btn ant-btn-circle ant-btn-primary" disabled>?</button>'));
}
paint();
if (P.get('selfbusy')) setTimeout(() => sent('SLOW selfbusy'), 300);   // selfbusy=1: as if someone sent a slow question in this tab: the stop button is up for a long time
if (P.get('view') === 'chats') showChats(true); else drawBox(1000);
if (window.__fakeInject && window.__fakeLate) {   // late=1: the userscript after the page's own code (else fake-env.js put it in first)
  for (const src of ['gm-shim.js', 'maigpt.test.user.js']) {
    const e = document.createElement('script');
    e.src = src; e.async = false;
    document.body.appendChild(e);
  }
}
