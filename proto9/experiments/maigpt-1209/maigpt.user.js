// maigpt.user.js: the Tampermonkey script for the MaiGPT tab, the page half of a webchat proc W (04a "跟分頁的協定", line p9-wca-1210) -- asks W (127.0.0.1) for jobs by long poll; a send opens a new chat (the model and thinking effort the job names) or opens the chat it names by its address (the tab reloads and takes the same job again), types the message (at most W's limit, which comes with each job), waits for the answer's finished mark and sends the text back with the chat's id; an rm deletes a chat, only one this script opened (kept in GM storage); errors go back with a code (notsent, bad, sent, gone, human); everything about how the page looks is in the CONFIG block below (filled from the real page on 12-09, see 真頁面DOM-1209.md).
// ==UserScript==
// @name         aos webchat MaiGPT
// @namespace    aos-maigpt-1209
// @version      0.3.9
// @description  The MaiGPT tab first opened with #aos at the end of its address works for aos's webchat proc (on 127.0.0.1): sends messages, reads answers, deletes the chats it opened.
// @match        https://MAIGPT-HOST-FILL-ME/maigpt*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-start
// @noframes
// ==/UserScript==

/* eslint-disable no-await-in-loop */
(function () {
  'use strict';

  // ==CONFIG==
  // Everything that depends on how the MaiGPT page looks; filled from the real page on 12-09 (真頁面DOM-1209.md).
  // No data-v-... or css-... names: those are build hashes and change with every new version of the page.
  // A "target" is: a CSS selector string; or {text: 'visible text', tag?: 'button', within?: 'css'} (the smallest
  // element, of that tag if given, whose text is exactly that); or a function (doc) => element; or null = not used.
  const CONFIG = {
    webchat: 'http://127.0.0.1:41319',  // the webchat proc W (WSL); Chrome on Windows reaches WSL's 127.0.0.1 (WSL networking mirrored, or NAT with localhost forwarding)
    token: '1',                         // sent as X-Aos-Bridge; put the token here if W's conf.json names a token_file
    tabMarker: '#aos',                  // a tab first opened with this at the end of its address works for aos (remembered per tab)
    // the model and thinking effort come with each job (send --new or --throwaway with --model, --effort): a model is picked by the
    // start of the choice's text; an effort is one of '預設' | '關閉' | '低' | '中' | '高' (models tagged 思考 only)
    // the most characters sent in one message is W's limit (its conf.json; it comes with each job as "limit", counted as
    // textarea.value.length counts them; null = none): longer = not sent (code bad). The box's maxlength and a read-back are checked anyway.

    input: 'textarea[name="text"]',                     // a plain textarea (Vue); may take a second or two to show up
    sendButton: 'button.ant-btn-circle.ant-btn-primary', // disabled while the box is empty
    stopButton: 'button.stop-response-btn',             // replaces the send button while an answer is being written
    question: '.message-item.message-client',           // one per message sent; a new one = the page took the message
    answer: '.message-item.message-agent',              // one per answer, oldest first; the last one is the newest
    answerText: '.message-content-with-citations',      // the answer's text inside it (not the 已思考 part)
    doneMark: '[data-testid="message-feedback-actions"]', // the copy / like / dislike / fork row, inside a finished answer
    // 0.3.6 (12-15): an answer that is only a code box (a ```lang fence drawn with a title bar: language, buttons) has no
    // answerText; then each code block in the answer is read and its fence put back (null = not done)
    codeBlock: 'pre, code, .cm-content, .view-lines',
    answerSkip: 'div.reasoning, button, svg, [data-testid="message-feedback-actions"]',   // never read in a code-block read
    // an error looks just like an answer (same box, text, row): a finished answer whose text STARTS with one of these failed
    errorTexts: ['很抱歉，系統暫時無法處理您的請求'],
    // the 深度研究 (deep research) tag: it stays on after sending, so a new chat still having it gets it removed first
    researchChip: 'button.selected-chip[title="深度研究"]',
    // steps clicked in order to open a new chat: the 新對話 button of the side list (the all-chats page has a second
    // one, so with two the one nearest to the side list's #maigpt-recent-section wins)
    newChat: [(d) => {
      const bs = Array.from(d.querySelectorAll('button')).filter((b) => (b.textContent || '').trim() === '新對話');
      const side = d.querySelector('#maigpt-recent-section');
      if (bs.length < 2 || !side) return bs[0] || null;
      const up = (b) => { let n = 0; for (let a = b.parentElement; a; a = a.parentElement, n++) if (a.contains(side)) return n; return 1e9; };
      return bs.sort((x, y) => up(x) - up(y))[0];
    }],
    chatId() { return new URLSearchParams(location.search).get('conversation'); },   // this chat's id (from the address)
    chatUrl(loc, id) { return loc.origin + loc.pathname + '?conversation=' + encodeURIComponent(id); },   // opens chat id (12-09: a chat opened from the side list has this address, no inboxId, and works)
    offPage(loc) { return /\/chats\/?$/.test(loc.pathname); },   // the all-chats page (/maigpt/chats): go back before a question
    homeUrl(loc) { return loc.origin + '/maigpt'; },

    modelButton: 'button.model-selector-trigger',       // aria-label "選擇模型: <model>"
    modelNow(el) { return (el.getAttribute('aria-label') || el.textContent || '').replace(/^[^:：]*[:：]\s*/, '').trim(); },
    modelOption: '.model-selector-panel [role="option"]',
    effortButton: 'button.thinking-trigger',            // only with models tagged 思考; its text is the current effort
    effortOption: '.thinking-effort-popover button.thinking-opt',
    effortLabel(el) { const l = el.querySelector('.thinking-opt__label'); return ((l || el).textContent || '').trim(); },

    deleteChat: {                       // used by W's rm, only for chats this script opened; null = rm fails (notsent)
      item: '#maigpt-recent-section .conversation-item',   // one per chat in the side list
      current: '.bg-gray-200\\/60',                         // the class the open chat's item has
      menu: 'button[aria-label="更多操作"]',                 // inside the item (hidden until hover; a script click works)
      del: '.ant-dropdown:not(.ant-dropdown-hidden) li[data-menu-id="delete"]',
      confirm: '.ant-modal-confirm .ant-btn-dangerous',     // 確認 in the 刪除對話 box
      notice: '.ant-message-notice',                        // the note at the top; 2-3 s after 確認 it says noticeText
      noticeText: '刪除成功',
      doneMs: 10000,                                        // wait this long for the note or the item to go
    },
    // NOT SEEN: the login page; guessed as "neither the input box nor the side list is there"
    loginMark: (d) => (!d.querySelector('textarea[name="text"]') && !d.querySelector('#maigpt-recent-section') ? d.body : null),
    errorBox: null,                     // a box where an error shows; null = not looked for (12-09: the one error seen was the answer's own text, no box, no class: errorTexts)
    choicePanel: '.ask-tray',           // the panel where MaiGPT asks back (seen 12-09 on GPT, drawing a picture: it takes the input box's place); null = not looked for
    choiceSkip: ['.ask-tray__skip-btn'], // steps that close that panel (its button 略過)

    sentMs: 10000,                      // the sent message must show up as a new question within this after sending
    slowMsPer1000: 300,                 // plus this per 1000 chars (12-09: the page froze ~45 s on a 300000-char message);
                                        // also added to startMs and told to W, so a frozen page is not taken for gone
    startMs: 30000,                     // an answer must show up within this after sending
    endMs: 5000,                        // no stop button and no finished mark for this long = the answer ended unfinished
    graceMs: 15000,                     // the script gives up this long after W's timeout (if W cannot say stop)
    stopGoneMs: 10000,                  // after the script clicked stop, it waits up to this long for the stop button to go before it reports the job (12-11: the real page keeps it a while)
    busyWaitMs: 5000,                   // a job that finds the stop button shown waits up to this long for it to go before it fails with notsent
    idWaitMs: 10000,                    // a new chat whose address has no conversation id yet when the answer is in: wait up to this long for it
                                        // (12-11: 'address' on the real page had none at the answer); none by then = W is told the chat has
                                        // no id (NOID), and W's rm of it then fails: the chat may still be on the page
    readyMs: 15000,                     // the input box must be there (and, after clicking newChat, empty) within this
    effortMs: 30000,                    // the thinking-effort button must show up within this when a job names an effort, else
                                        // notsent (W's 1: a later try may do); 0.3.7 (12-15: not there in 15 s once): 30 s is a guess, not measured.
                                        // 0.3.8: not there 3 s after the new chat opened = the model is chosen again in the list first
    settleMs: 300,                      // after clicking newChat the new input box (another element) must stay the same this long
    openedMs: 20000,                    // a chat opened by its address must show its earlier messages within this, else it is gone
    stepMs: 400,                        // pause between clicks
    // 0.3.9 (12-15: the tab once went silent mid-job, no error, no reload): every step that clicks the page is logged
    // before and after (its name, ms); choosing the model again has a time limit; a job with no sign of life (no wait,
    // no step) for stuckMs is given up (notsent, or sent once sent) and the page reloaded; the script reloads the page
    // itself when W has not answered for lostMs after it had (once in reloadEveryMs at most: W may simply be stopped).
    stepLog: true,
    rechooseMs: 20000,
    stuckMs: 60000,
    lostMs: 180000,
    reloadEveryMs: 1800000,
    // A tab nobody can see (in the background, its window minimised) gets no animation frames from Chrome, and the page
    // (Vue) takes each step of a swap -- the old input box going, the new one coming -- on the next frame: so after
    // 新對話 it hangs (12-10, 13:31 and 15:58). frames: 'pump' (shipped) = the page's requestAnimationFrame is put in
    // front of at document-start: while the tab is visible the browser's own is used; while hidden the frames the
    // page asks for wait in the script's own queue and are run by it (at each of its waits, and every ~250 ms by a
    // timer in a Worker, which Chrome does not slow down); the ones already asked for when the tab turns hidden are
    // taken over; all that wait run when it shows again. null = the page's requestAnimationFrame left alone.
    frames: 'pump',
    // newChat: 'click' = the 新對話 button (above; shipped: 12-10 on the real page 'address' failed twice for a reason
    // not known, and a chat opened by the address has no number before its first message); 'address' = the tab loads
    // homeUrl (a whole new page, no swap) and W hands the job back ("resumed"), as for a chat opened by its address
    newChatBy: 'click',

    // put the question into the input box: Vue listens for input events, so the native setter plus an input event.
    // Used to empty the box too. (12-10: works on the real page, the button lights in ~11 ms; without the input event it does not)
    setInput(el, text) {
      el.focus();
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    },
    // the ways to type the question, tried in this order until the send button becomes clickable; the box is emptied
    // and checked empty before each way, so the text is never in it twice. A way that throws is skipped.
    fills: {
      setter(el, text) { CONFIG.setInput(el, text); },
      // the browser types it (its input events are trusted, as a person's are); select() first: it replaces, never adds
      insertText(el, text) {
        el.focus(); el.select();
        if (!document.execCommand('insertText', false, text)) throw new Error('execCommand said no');
      },
      // the events a person's typing makes, around the native setter
      events(el, text) {
        el.focus(); el.click();
        el.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, key: 'Process' }));
        el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true }));
        el.dispatchEvent(new InputEvent('beforeinput', { bubbles: true, cancelable: true, inputType: 'insertText', data: text }));
        const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
        el.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: 'insertText', data: text }));
        el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: text }));
        el.dispatchEvent(new KeyboardEvent('keyup', { bubbles: true, key: 'Process' }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
      },
      // the setter and the event taken from the page's own window (unsafeWindow), for a script run in a sandbox;
      // skipped where unsafeWindow is this window. (No <script> put into the page: its CSP is not known.)
      page(el, text) {
        const P = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window;   // eslint-disable-line no-undef
        if (P === window) throw new Error('skipped, unsafeWindow is this window');
        el.focus();
        const proto = el.tagName === 'TEXTAREA' ? P.HTMLTextAreaElement.prototype : P.HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
        el.dispatchEvent(new P.InputEvent('input', { bubbles: true, inputType: 'insertText', data: text }));
      },
    },
    fillOrder: ['setter', 'insertText', 'events', 'page'],
    // the text now in the input box (to see whether someone is typing there)
    inputText(el) { return el.isContentEditable ? el.innerText : el.value; },
    // the answer text from its answerText element (rendered markdown, as shown)
    readAnswer(el) { return el.innerText; },
    // the text of the ask-back panel (its question and options), added after the answer
    readChoice(el) {     // the question, then the options
      const q = el.querySelector('.ask-tray__label');
      if (!q) return el.innerText;
      return q.innerText + '\n' + Array.from(el.querySelectorAll('.ask-tray__pill')).map((o) => '- ' + o.innerText).join('\n');
    },
    // is the newest answer finished? s = {stopShown, doneShown, text}
    isDone(s) { return s.doneShown && !s.stopShown; },
  };
  // ==/CONFIG==

  const W = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window;   // eslint-disable-line no-undef
  const doc = document;
  // 0.3.9: the version is this constant (the same as @version in the header above, checked when it is put out): loaded
  // by the loader (@require), GM_info names the loader's header, not this file's. OPS: the jobs it can do, told to W
  // with each poll (W gives reload only to a script that says it can); LOAD: this load of the page, told likewise.
  const VERSION = '0.3.9';
  const OPS = ['send', 'rm', 'reload'];
  const LOAD = Math.random().toString(36).slice(2, 10);

  // ----- this tab or not -----
  // The marker is looked at on load only and remembered in sessionStorage (per tab, kept over reloads): clicking
  // 新對話 changes the address to ?inboxId=...&conversation=... and the marker is gone.
  try {
    if (location.hash === CONFIG.tabMarker || location.href.endsWith(CONFIG.tabMarker)) sessionStorage.setItem('aos-maigpt-tab', '1');
  } catch (e) { /* no sessionStorage: then only with the marker */ }
  let mine = location.href.endsWith(CONFIG.tabMarker);
  try { mine = mine || sessionStorage.getItem('aos-maigpt-tab') === '1'; } catch (e) { /* as above */ }

  if (!mine) return;

  // ----- talking to W -----
  // 0.3.9: with a time limit of its own as well: when Tampermonkey goes away under the tab (its settings changed, it was
  // updated) a request may never call back, and a wait on it would never end
  function http(method, path, body, timeoutMs) {
    let to;
    const own = new Promise((resolve, reject) => { to = () => reject(new Error('no reply through Tampermonkey')); });
    localSleep(timeoutMs + 5000).then(() => to());
    return Promise.race([own, http1(method, path, body, timeoutMs)]);
  }
  function http1(method, path, body, timeoutMs) {
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({   // eslint-disable-line no-undef
        method,
        url: CONFIG.webchat + path,
        headers: { 'Content-Type': 'application/json', 'X-Aos-Bridge': CONFIG.token },
        data: body == null ? undefined : JSON.stringify(body),
        timeout: timeoutMs,
        onload: (r) => {
          let json = null;
          try { json = r.responseText ? JSON.parse(r.responseText) : null; } catch (e) { json = null; }
          resolve({ status: r.status, json });
        },
        onerror: () => reject(new Error('W not reachable')),
        ontimeout: () => reject(new Error('W timed out')),
      });
    });
  }
  // A timer that a background tab does not slow down: a Worker (made from a Blob) does the setTimeout, the page asks
  // by postMessage and gets the id back. Where no Worker can be made (a page's CSP, say) a plain setTimeout is used.
  const timers = { by: 'setTimeout (fallback)', w: null, n: 0, wait: new Map(), noted: false };
  function timersFail(why) {
    timers.w = null; timers.by = 'setTimeout (fallback)';
    for (const [, w] of timers.wait) setTimeout(w.f, w.ms);
    timers.wait.clear();
    if (!timers.noted) { timers.noted = true; timers.why = why; log(`timers by setTimeout, no Worker timer (${why}); a hidden tab slows them down`); }
  }
  try {
    const url = URL.createObjectURL(new Blob(['onmessage = (e) => { setTimeout(() => postMessage(e.data.id), e.data.ms); };'], { type: 'text/javascript' }));
    timers.w = new Worker(url);
    timers.by = 'worker';
    timers.w.onmessage = (e) => { const w = timers.wait.get(e.data); if (w) { timers.wait.delete(e.data); w.f(); } };
    timers.w.onerror = (e) => timersFail('the Worker failed: ' + ((e && e.message) || 'error'));
  } catch (e) { timers.why = e.message || String(e); timers.by = 'setTimeout (fallback)'; }
  const localSleep = (ms) => new Promise((r) => {
    if (!timers.w) { setTimeout(r, ms); return; }
    const id = ++timers.n;
    timers.wait.set(id, { f: r, ms });
    try { timers.w.postMessage({ id, ms }); } catch (e) { timers.wait.delete(id); timersFail(e.message || String(e)); setTimeout(r, ms); }
  });
  function log(line) {
    console.log('[aos-maigpt] ' + line);   // never the question or the answer, only lengths
    http('POST', '/script/log', { line }, 5000).catch(() => {});
  }
  // A pause driven by W (it holds the request ms milliseconds): a background tab's timers are slowed down by Chrome,
  // network replies are not. With a job it is also the heartbeat (its phase: opening, typing, sent; the chat's id once
  // known); the reply says whether to stop.
  let job = null;
  let chars = 0;
  // the page's id of the job's chat, as far as it is known (told to W with each beat and the answer). Only an id that is
  // this chat's: for a new chat an id the address got after the job began (12-11: before that the address may still
  // name the chat shown before, or none); a new chat already sent with no id yet is NOID (W then never takes it for
  // a chat that was never on the page)
  const NOID = 'aos-no-id';
  const newId = () => { const i = CONFIG.chatId(); return i && job && i !== job.before ? i : null; };
  const jobConv = () => (!job ? null : job.fresh ? newId() || (job.sent ? NOID : null) : CONFIG.chatId() === job.conv ? job.conv : null);
  const beatBody = (extra) => (job ? Object.assign({ id: job.id, phase: job.phase, chars }, jobConv() ? { conv: jobConv() } : {}, extra) : {});
  async function pause(ms) {
    if (job) job.alive = Date.now();
    try {
      const r = await http('POST', '/script/beat?ms=' + ms, beatBody(), ms + 10000);
      return (r.json && r.json.cancel) ? (r.json.why || 'cancelled') : null;
    } catch (e) {
      await localSleep(ms);
      return null;
    } finally {
      runFrames();
    }
  }

  // ----- animation frames for a tab nobody can see (CONFIG.frames) -----
  // The page's requestAnimationFrame (looked up by the page each time it is called) is put in front of, as soon as the
  // script loads (document-start, before the page's own code): while the tab is visible it is the browser's own; while
  // hidden the callbacks wait here and are run by runFrames (at each pause, and by a Worker timer every ~250 ms while
  // any wait), and all of them as soon as the tab shows again. Set on the page's own window (unsafeWindow).
  const frames = { q: [], n: 0, ticking: false, ours: null };
  const oursNow = () => (CONFIG.frames ? (frames.ours && W.requestAnimationFrame === frames.ours ? 'yes' : 'no') : null);
  const framesFact = () => (CONFIG.frames ? `page frames ${CONFIG.frames}, the page's requestAnimationFrame is ours: ${oursNow()}` : 'page frames left alone');
  function tick() {   // while hidden and something waits: run the frames about every 250 ms, timed by the Worker
    if (frames.ticking || !frames.q.length || doc.visibilityState === 'visible') return;
    frames.ticking = true;
    localSleep(250).then(() => { frames.ticking = false; runFrames(); });
  }
  function runFrames() {
    if (frames.q.length) {
      const due = frames.q; frames.q = [];   // frames asked for while these run wait for the next round
      const now = W.performance.now();
      for (const f of due) { try { f.cb(now); } catch (e) { console.error(e); } }
    }
    tick();
  }
  if (CONFIG.frames === 'pump') {
    const raf = W.requestAnimationFrame.bind(W); const caf = W.cancelAnimationFrame.bind(W);
    const native = new Map();   // asked for while visible and not run yet: id -> {cb, nid}
    frames.ours = W.requestAnimationFrame = function (cb) {
      const id = -(++frames.n);
      if (doc.visibilityState === 'visible') native.set(id, { cb, nid: raf((t) => { native.delete(id); cb(t); }) });
      else { frames.q.push({ id, cb }); tick(); }
      return id;
    };
    W.cancelAnimationFrame = function (id) {
      const n = native.get(id);
      if (n) { caf(n.nid); native.delete(id); } else frames.q = frames.q.filter((f) => f.id !== id);
    };
    doc.addEventListener('visibilitychange', () => {
      if (doc.visibilityState === 'visible') { runFrames(); return; }
      // a frame asked for just before the tab was hidden would never come (12-10, claude-win): taken over here
      for (const [id, n] of native) { caf(n.nid); frames.q.push({ id, cb: n.cb }); }
      native.clear(); tick();
    });
  }
  // tell W the page may freeze for up to s seconds (typing or sending a long message); also says the phase now
  async function quiet(s) {
    if (job) { job.alive = Date.now(); job.quietUntil = Date.now() + Math.ceil(s) * 1000; }
    try { await http('POST', '/script/beat?ms=0', beatBody({ quiet: Math.ceil(s) }), 10000); } catch (e) { /* W's own rule then */ }
  }
  // 0.3.9: a step that clicks the page, logged before and after (name, ms; never the page's text), so a tab that goes
  // silent shows where; job.step names it for the watchdog's message
  async function step(name, fn) {
    const id = job ? job.id : '-';
    if (job) { job.step = name; job.alive = Date.now(); }
    if (CONFIG.stepLog) log(`job ${id}: ${name} ...`);
    const t = Date.now();
    try {
      const r = await fn();
      if (CONFIG.stepLog) log(`job ${id}: ${name} done (${Date.now() - t} ms)`);
      return r;
    } catch (e) {
      if (CONFIG.stepLog) log(`job ${id}: ${name} failed (${Date.now() - t} ms)`);
      throw e;
    } finally {
      if (job) job.alive = Date.now();
    }
  }
  // fn() within ms, else an error with code (the work left behind may go on: the page is reloaded after the answer)
  async function within(ms, fn, code, msg) {
    let late = false;
    const t = localSleep(ms).then(() => { late = true; });
    const r = await Promise.race([fn(), t]);
    if (late) { if (job) job.reloadAfter = true; throw fail(code, msg); }
    return r;
  }
  // the first truthy fn() within ms, else null
  async function waitFor(fn, ms) {
    const end = Date.now() + ms;
    for (;;) {
      const v = fn();
      if (v) return v;
      if (Date.now() > end) return null;
      await pause(250);
    }
  }

  // ----- the page -----
  function find(t, all) {
    if (t == null) return all ? [] : null;
    if (typeof t === 'function') { const e = t(doc); return all ? (e ? [e] : []) : e; }
    if (typeof t === 'string') return all ? Array.from(doc.querySelectorAll(t)) : doc.querySelector(t);
    if (t.text != null) {
      const root = t.within ? doc.querySelector(t.within) : doc.body;
      if (!root) return all ? [] : null;
      const hits = Array.from(root.querySelectorAll(t.tag || '*')).filter((e) => (e.textContent || '').trim() === t.text);
      const leaves = hits.filter((e) => !hits.some((o) => o !== e && e.contains(o)));
      return all ? leaves : (leaves[0] || null);
    }
    return all ? [] : null;
  }
  const shown = (e) => !!e && e.isConnected && !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const flat = (s) => (s || '').replace(/\s+/g, ' ').trim();
  function escape() {
    const t = doc.activeElement || doc.body;
    t.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', keyCode: 27, bubbles: true }));
  }

  async function clickSteps(steps, what) {
    for (let i = 0; i < steps.length; i++) {
      const el = await waitFor(() => find(steps[i]), 3000);
      if (!el) throw new Error(`${what}: step ${i + 1} not found on the page (settings "${what}")`);
      el.click();
      await pause(CONFIG.stepMs);
    }
  }

  // login page: seen three times over 4 s, so a page still drawing itself (the input part can be blank a second or two) does not count
  async function loggedOut() {
    for (let i = 0; i < 3; i++) {
      if (CONFIG.loginMark == null || !shown(find(CONFIG.loginMark))) return false;
      if (i < 2) await pause(2000);
    }
    return true;
  }
  function pageError() {
    if (CONFIG.errorBox == null) return null;
    const e = find(CONFIG.errorBox);
    return shown(e) && (e.innerText || '').trim() ? e.innerText.trim().slice(0, 500) : null;
  }

  // the input box shown on the page (a hidden one with the same selector does not count)
  const inputBox = () => find(CONFIG.input, true).find(shown) || null;
  // the shown send button; with more than one, the one nearest to the input box
  function sendBtn(inp) {
    const all = find(CONFIG.sendButton, true).filter(shown);
    if (all.length < 2 || !inp) return all[0] || null;
    const near = (b) => { let n = 0; for (let a = inp.parentElement; a; a = a.parentElement, n++) if (a.contains(b)) return n; return 1e9; };
    return all.sort((x, y) => near(x) - near(y))[0];
  }

  // opens a new chat; returns its id from the address (null if the address has none). After the click the real page
  // keeps the old box (empty, still on the page) for 0.4-1 s, shows none for a moment, then draws a new one (12-10,
  // claude-win): so the box must be another element than the one before the click, empty, and the same for settleMs.
  // If the old one is still there after readyMs it is taken (a page that keeps it); typeQuestion types again if it goes.
  async function openNewChat() {
    const before = CONFIG.chatId();
    const old = inputBox();
    const t0 = Date.now();
    await clickSteps(CONFIG.newChat, 'newChat');
    let cur = null; let since = 0;
    const fresh = (inp) => {
      if (!inp || CONFIG.inputText(inp).trim() || find(CONFIG.answer, true).length) { cur = null; return null; }
      if (inp !== cur) { cur = inp; since = Date.now(); }
      return Date.now() - since >= CONFIG.settleMs ? inp : null;
    };
    let ready = await waitFor(() => { const i = inputBox(); return fresh(i && i !== old ? i : null); }, CONFIG.readyMs);
    // the old box is a way out only in a tab that can be seen; in a hidden one it is dead (12-10), so nothing is typed into it
    if (!ready && doc.visibilityState === 'visible' && shown(old) && !CONFIG.inputText(old).trim() && !find(CONFIG.answer, true).length) ready = old;
    if (!ready) {
      throw new Error(`no empty new chat within ${CONFIG.readyMs / 1000} s after clicking newChat (the old input box ` +
        `${!old ? 'was not there' : !old.isConnected ? 'went' : shown(old) ? 'is still shown' : 'is not shown'}; answers on the page ` +
        `${find(CONFIG.answer, true).length}; ${typingFacts(inputBox())}; ${framesFact()}` +
        `${doc.visibilityState === 'visible' ? '' : '; the tab is hidden, so the old box was not used'})`);
    }
    job.boxNote = `new chat ready in ${((Date.now() - t0) / 1000).toFixed(1)} s, its input box ${!old ? 'drawn' : old === ready ? 'the same as before' : 'drawn anew'}`;
    const id = await waitFor(() => { const i = CONFIG.chatId(); return i && i !== before ? i : null; }, 3000);
    if (!id) log('the new chat has no new conversation id in the address yet (looked for again when the answer is in)');
    return id;
  }

  // does the choice's text t name the model m? (m is the start of t, and the next character does not go on with the name)
  function names(t, m) {
    const a = flat(t); const b = flat(m);
    return a.startsWith(b) && !/^[A-Za-z0-9.]/.test(a.slice(b.length));
  }
  async function pickModel(m) {
    if (m == null) return;
    const trig = await waitFor(() => find(CONFIG.modelButton), 5000);
    if (!trig) throw new Error('the model button is not on the page (settings "modelButton")');
    const now = CONFIG.modelNow(trig);
    if (names(now, m) || names(m, now)) return;
    trig.click();
    const opts = await waitFor(() => { const o = find(CONFIG.modelOption, true); return o.length ? o : null; }, 3000);
    if (!opts) throw new Error(`the model list did not open (is the model locked because the chat has started?); wanted "${m}"`);
    const hits = opts.filter((o) => names(o.textContent, m));
    if (hits.length !== 1) {
      const all = opts.map((o) => flat(o.innerText).split(' (')[0]).join(', ');
      escape();
      throw fail('bad', `model "${m}" ${hits.length ? 'matches more than one choice' : 'is not in the model list'} (choices: ${all}); not sent`);
    }
    hits[0].click();
    const ok = await waitFor(() => { const b = find(CONFIG.modelButton); return b && names(hits[0].textContent, CONFIG.modelNow(b)); }, 3000);
    if (find(CONFIG.modelOption)) escape();
    if (!ok) throw new Error(`could not switch the model to "${m}" (the page still shows "${CONFIG.modelNow(find(CONFIG.modelButton) || trig)}"); not sent`);
    log(`model set to ${m}`);
  }
  // 0.3.8 (12-15, real page, tab hidden and the same with it shown is not known): a new chat whose model was already the
  // wanted one never showed the thinking-effort button (30 s, four times); after the model was switched in the list it
  // showed within 2 s (three times). So when it is not there soon, the model is chosen again: another choice, then this one.
  async function switchAway(m) {
    const trig = await waitFor(() => find(CONFIG.modelButton), 5000);
    if (!trig) throw new Error('the model button is not on the page (settings "modelButton")');
    trig.click();
    const opts = await waitFor(() => { const o = find(CONFIG.modelOption, true); return o.length ? o : null; }, 3000);
    if (!opts) throw new Error(`the model list did not open; wanted to choose "${m}" again`);
    const other = opts.find((o) => !names(o.textContent, m));
    if (!other) { escape(); throw new Error(`the model list has no choice but "${m}", so it cannot be chosen again; not sent`); }
    other.click();
    const away = () => { const b = find(CONFIG.modelButton); const n = b ? CONFIG.modelNow(b) : ''; return b && !names(n, m) && !names(m, n); };
    const ok = await waitFor(away, 3000);
    if (find(CONFIG.modelOption)) escape();
    if (!ok) throw new Error(`could not switch away from "${m}" to choose it again; not sent`);
    await pause(CONFIG.stepMs);
  }
  async function pickEffort(e, want) {
    if (e == null) return;
    // it may show up late (seen 12-09; 12-15 not within 15 s), so wait for it. Not there by effortMs: notsent (W's 1), as
    // it cannot tell a slow page from a model that does not think; never sent with the page's own effort (webchat rule 5)
    const t0 = Date.now();
    const button = () => { const t = find(CONFIG.effortButton); return shown(t) ? t : null; };
    const modelShown = () => { const b = find(CONFIG.modelButton); return b ? CONFIG.modelNow(b) : '?'; };
    let trig = await waitFor(button, Math.min(3000, CONFIG.effortMs));
    if (!trig && (want != null || modelShown() !== '?')) {
      const m = want != null ? want : modelShown();
      log(`no thinking-effort button after ${((Date.now() - t0) / 1000).toFixed(1)} s (model "${modelShown()}", tab ${doc.visibilityState}); choosing the model again`);
      await within(CONFIG.rechooseMs, async () => { await switchAway(m); await pickModel(m); }, 'notsent',
        `choosing the model "${m}" again took over ${CONFIG.rechooseMs / 1000} s (effort "${e}" not set); not sent`);
    }
    if (!trig) trig = await waitFor(button, Math.max(CONFIG.effortMs - (Date.now() - t0), 3000));
    const s = ((Date.now() - t0) / 1000).toFixed(1);
    if (!trig) {
      const m = modelShown();
      log(`no thinking-effort button after ${s} s (model button "${m}", tab ${doc.visibilityState})`);
      throw fail('notsent', `the thinking-effort button did not show up in ${CONFIG.effortMs / 1000} s; the model ` +
        `"${m}" may not think (effort "${e}" not set); not sent`);
    }
    if (Date.now() - t0 > 2000) log(`the thinking-effort button showed up after ${s} s`);
    if (flat(trig.textContent) === e) return;
    trig.click();
    const opts = await waitFor(() => { const o = find(CONFIG.effortOption, true); return o.length ? o : null; }, 3000);
    if (!opts) throw new Error(`the thinking-effort list did not open; wanted "${e}"`);
    const hit = opts.find((o) => CONFIG.effortLabel(o) === e);
    if (!hit) {
      const all = opts.map((o) => CONFIG.effortLabel(o)).join(', ');
      escape();
      throw fail('bad', `effort "${e}" is not among the choices (${all}); not sent`);
    }
    hit.click();
    const ok = await waitFor(() => { const b = find(CONFIG.effortButton); return b && flat(b.textContent) === e; }, 3000);
    if (find(CONFIG.effortOption)) escape();
    if (!ok) throw new Error(`could not set the thinking effort to "${e}"; not sent`);
    log(`effort set to ${e}`);
  }

  // a 深度研究 tag left on from before would turn the question into deep research (and spend credits): remove it.
  // NOT SEEN how its × is built; tried in turn: a child showing ×, a child svg, the tag itself.
  async function dropResearch() {
    const chip = () => { const c = find(CONFIG.researchChip); return shown(c) ? c : null; };
    if (!CONFIG.researchChip || !chip()) return;
    const hit = (e) => e.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: W }));
    const tries = [
      (c) => Array.from(c.querySelectorAll('*')).find((e) => /^[×✕✖xX]$/.test((e.textContent || '').trim())),
      (c) => c.querySelector('svg'),
      (c) => c,
    ];
    for (const t of tries) {
      const c = chip();
      if (!c) break;
      const e = t(c);
      if (!e) continue;
      hit(e);
      if (await waitFor(() => !chip(), 1500)) break;
    }
    if (chip()) throw new Error('the 深度研究 (deep research) tag is on and could not be removed; not sent');
    log('deep research tag removed before sending');
  }

  // the send button's state, for the checks and the messages
  const btnState = (b) => (!b ? 'missing' : b.disabled ? 'disabled' : b.getAttribute('aria-disabled') === 'true' ? 'aria-disabled' : 'enabled');
  // where the script runs and what the page looks like, for a failure message (no text from the page)
  function typingFacts(inp) {
    const g = typeof GM_info !== 'undefined' ? GM_info : null;   // eslint-disable-line no-undef
    const ins = find(CONFIG.input, true); const bs = find(CONFIG.sendButton, true);
    return `tab ${doc.visibilityState}, window focus ${doc.hasFocus() ? 'yes' : 'no'}; ` +
      `input boxes ${ins.filter(shown).length} shown of ${ins.length}` + (inp && inp.disabled ? ', the box disabled' : '') + (inp && inp.readOnly ? ', the box read-only' : '') +
      `; send buttons ${bs.filter(shown).length} shown of ${bs.length}; ` +
      (g ? `${g.scriptHandler || '?'} ${g.version || '?'}, sandbox ${g.sandboxMode || '?'}, inject into ${g.injectInto || '?'}` : 'no GM_info') +
      `, unsafeWindow ${W === window ? 'is' : 'is not'} this window`;
  }

  // types the question and checks that the page took all of it (nothing cut) and the send button became clickable;
  // returns that button. The box is found again just before each try (the page may have drawn a new one); a way the
  // page does not take is undone (the box emptied and checked empty) before the next; on any doubt nothing is sent.
  async function typeQuestion(text, slow, q) {
    const box = () => waitFor(inputBox, CONFIG.readyMs);
    const first = await box();
    if (!first) throw new Error('the input box is not on the page (settings "input")');
    if (first.maxLength > 0 && text.length > first.maxLength) {
      throw fail('bad', `input too long: ${text.length} chars, the input box's maxlength is ${first.maxLength}; not sent`);
    }
    await quiet((CONFIG.sentMs + slow) / 1000 + 15);
    const tried = [];
    const sofar = () => (tried.length ? tried.join('; ') : 'nothing yet');
    let inp = first;
    for (const way of CONFIG.fillOrder) {
      for (let again = 0; again < 2; again++) {   // once more with the same way if the page drew a new box meanwhile
        inp = await box();
        if (!inp) throw new Error(`the input box went off the page while typing (tried ${sofar()})`);
        const had = CONFIG.inputText(inp) || '';
        if (had !== '') {
          // the page may carry the text over into a new box; anything else is a person's text: left alone
          if (had !== text || !tried.length) throw new Error(`the input box is not empty before typing with ${way}; nothing sent (tried ${sofar()})`);
          await empty(inp);
        }
        try {
          CONFIG.fills[way](inp, text);
        } catch (e) {
          tried.push(`${way}: ${e.message}`);
          await empty(inp);
          break;
        }
        const back = (CONFIG.inputText(inp) || '').length;
        if (back > 0 && back < text.length) {
          await empty(inp);
          throw new Error(`input too long: ${text.length} chars, but the input box kept ${back} (cut by the page); not sent`);
        }
        let btn = null;
        const took = () => inp.isConnected && CONFIG.inputText(inp) === text && btnState(btn = sendBtn(inp)) === 'enabled';
        // taken = the button lit, and still so a moment later (the page did not draw the box anew in between)
        let ok = back === text.length && !!await waitFor(took, 3000 + slow);
        if (ok) { await pause(CONFIG.stepMs); ok = took(); }
        if (ok) {
          log(`job ${q.id}: typed with ${way}` + (job.boxNote ? `; ${job.boxNote}` : '') + (tried.length ? `; tried before: ${sofar()}` : ''));
          return btn;
        }
        tried.push(`${way}: read back ${back} of ${text.length} chars, box ${inp.isConnected ? 'still on the page' : 'replaced by a new one'}, ` +
          `send button ${btnState(sendBtn(inputBox()))}`);
        await empty(inp);
        if (inp.isConnected) break;
        log(`job ${q.id}: the input box was replaced while typing with ${way}; typing again`);
      }
    }
    throw new Error(`the send button stayed disabled after typing: the page did not take the text (tried ${sofar()}; ` +
      `${typingFacts(inp)}` + (job.boxNote ? `; ${job.boxNote}` : '') + '; see CONFIG.fills)');
  }
  // empties the input box (and the shown one, if the page drew a new one); stops the job if text is left in it
  async function empty(inp) {
    for (const el of [inp, inputBox()]) {
      if (!el || !el.isConnected || (CONFIG.inputText(el) || '') === '') continue;
      try { CONFIG.setInput(el, ''); } catch (e) { /* the next way */ }
      if ((CONFIG.inputText(el) || '') !== '') { try { el.focus(); el.select(); doc.execCommand('delete'); } catch (e) { /* checked below */ } }
      if ((CONFIG.inputText(el) || '') !== '') throw new Error('the input box could not be emptied after a try that failed; left as it is, nothing sent');
    }
  }

  // MaiGPT may ask back with a panel of options: its text goes after the answer, and the panel is closed (skipped).
  async function askedBack(q) {
    if (CONFIG.choicePanel == null) return '';
    const p = find(CONFIG.choicePanel);
    if (!shown(p)) return '';
    const t = (CONFIG.readChoice(p) || '').trim();
    try { await clickSteps(CONFIG.choiceSkip, 'choiceSkip'); } catch (e) { log(`job ${q.id}: ask-back panel not closed: ${e.message}`); }
    log(`job ${q.id}: MaiGPT asked back with a panel (${t.length} chars), added to the answer`);
    return '\n\n[MaiGPT asks back]\n' + (t || '(a panel was shown, but no text was read from it: settings "readChoice")');
  }

  // an error that tells W what happened (04a: notsent -> 1, bad -> 2, sent -> 3, gone -> 4, human -> 5; bad: nothing sent
  // and the page cannot do what the job asks: a model or effort it cannot pick, too long); a plain Error counts as sent
  // once the message went out, else notsent
  function fail(code, msg) { const e = new Error(msg); e.code = code; return e; }
  // the chats this script opened (their ids from the address), kept in GM storage: rm deletes only these
  const myChats = () => GM_getValue('aosConvs', []);   // eslint-disable-line no-undef
  function remember(id) {
    const l = myChats();
    if (id && !l.includes(id)) { l.push(id); GM_setValue('aosConvs', l); }   // eslint-disable-line no-undef
  }
  function forgetChat(id) { GM_setValue('aosConvs', myChats().filter((x) => x !== id)); }   // eslint-disable-line no-undef

  // before anything is done to the page: it must be a chat page with an empty input box and no answer being written
  // (a person typing there is not overwritten, nor taken away by opening another chat)
  async function pageFree(q) {
    if (CONFIG.offPage(location)) return;
    // an ask-back panel left from before (shown after the last answer was taken, or a job that failed) hides the input box
    if (CONFIG.choicePanel != null && shown(find(CONFIG.choicePanel))) {
      try { await clickSteps(CONFIG.choiceSkip, 'choiceSkip'); log(`job ${q.id}: an ask-back panel left from before was closed`); } catch (e) { /* the input check below says so */ }
    }
    const inp = await waitFor(() => inputBox() || find(CONFIG.input), CONFIG.readyMs);   // the shown one, else a hidden one
    if (!inp) {
      if (await loggedOut()) throw fail('human', 'login expired: the MaiGPT tab shows the login page (log in again in that tab)');
      throw fail('human', `the input box is not on the page after ${CONFIG.readyMs / 1000} s: a screen the script does not know (settings "input")`);
    }
    if (CONFIG.inputText(inp).trim()) throw fail('notsent', 'the input box already has text in it (someone typing in the aos tab?); left as it is');
    if (shown(find(CONFIG.stopButton))) {
      // the stop button may be the leftover of a stop clicked a moment ago (the real page keeps it until the server is done)
      const t = Date.now();
      if (await waitFor(() => !shown(find(CONFIG.stopButton)), CONFIG.busyWaitMs)) log(`job ${q.id}: the stop button was shown at the start and went after ${((Date.now() - t) / 1000).toFixed(1)} s`);
      else throw fail('notsent', `an answer is still being written in the aos tab (the stop button stayed ${CONFIG.busyWaitMs / 1000} s); job ${q.id} not started`);
    }
  }

  // after the script clicked stop: the real page keeps the stop button for a while (12-11: an rm 0.05 s later was refused),
  // so the job is reported only when it is gone (at most CONFIG.stopGoneMs; then as it was)
  async function stopClicked(q, stop) {
    stop.click();
    const t = Date.now();
    const gone = await waitFor(() => !shown(find(CONFIG.stopButton)), CONFIG.stopGoneMs);
    const s = ((Date.now() - t) / 1000).toFixed(1);
    log(gone ? `job ${q.id}: the stop button went ${s} s after stop was clicked` : `job ${q.id}: the stop button was still shown ${CONFIG.stopGoneMs / 1000} s after stop was clicked`);
  }

  // the tab must show the chat q.conv. If it shows another one, go there by its address: the page reloads and W hands
  // this job back ("resumed"); returns false then. Once there, the address must still name it and its earlier
  // messages must show, else it is gone (deleted, cleared by the platform, cannot be opened).
  async function openChat(q) {
    if (!q.resumed && CONFIG.chatId() !== q.conv) {
      job.phase = 'opening';
      await quiet(60);
      log(`job ${q.id}: opening a chat by its address (the tab reloads)`);
      location.assign(CONFIG.chatUrl(location, q.conv));
      return false;
    }
    const ok = await waitFor(() => CONFIG.chatId() === q.conv && find(CONFIG.question, true).length > 0, CONFIG.openedMs);
    if (ok) return true;
    if (await loggedOut()) throw fail('human', 'login expired: the MaiGPT tab shows the login page (log in again in that tab)');
    throw fail('gone', `the chat did not open: ${CONFIG.chatId() === q.conv ? 'no earlier messages showed up' : 'the address went elsewhere'} within ${CONFIG.openedMs / 1000} s`);
  }

  // CONFIG.newChatBy 'address': the tab loads homeUrl (the page reloads, W hands this job back "resumed"); back here,
  // the new page must show an empty input box and no answers
  async function newChatByAddress(q) {
    if (!q.resumed) {
      job.phase = 'opening';
      await quiet(60);
      log(`job ${q.id}: opening a new chat by the address (the tab reloads)`);
      location.assign(CONFIG.homeUrl(location));
      return false;
    }
    const t0 = Date.now();
    const ready = await waitFor(() => { const i = inputBox(); return i && !CONFIG.inputText(i).trim() && !find(CONFIG.answer, true).length ? i : null; }, CONFIG.readyMs);
    if (!ready) {
      throw new Error(`no empty new chat within ${CONFIG.readyMs / 1000} s after loading the address (answers on the page ` +
        `${find(CONFIG.answer, true).length}; ${typingFacts(inputBox())})`);
    }
    job.boxNote = `new chat by its address, ready in ${((Date.now() - t0) / 1000).toFixed(1)} s`;
    return true;
  }

  async function sendJob(q) {
    const prompt = q.text.replace(/\r\n?/g, '\n');   // a textarea keeps \n only
    if (q.limit != null && prompt.length > q.limit) {
      throw fail('bad', `input too long: ${prompt.length} chars, W's limit is ${q.limit}; not sent`);
    }
    if (q.conv === NOID) {
      throw fail('notsent', 'the page never showed this chat\'s conversation id in the address, so aos cannot open it again ' +
        '(it may still be on the page); not sent');
    }
    if (CONFIG.offPage(location)) log(`job ${q.id}: the tab is on the all-chats page; going on from the side list`);
    if (!q.resumed) await step('page free', () => pageFree(q));   // a reopened chat is checked after it shows (a deleted one may have no input box)
    if (q.conv == null && CONFIG.newChatBy === 'address') {
      if (!await step('new chat by address', () => newChatByAddress(q))) return null;
      await step('model', () => pickModel(q.model));
      await step('effort', () => pickEffort(q.effort, q.model));
    } else if (q.conv == null) {
      await step('new chat', () => openNewChat());
      await step('model', () => pickModel(q.model));
      await step('effort', () => pickEffort(q.effort, q.model));
    } else {
      if (!await step('open chat', () => openChat(q))) return null;
      await step('page free', () => pageFree(q));
    }
    await step('research tag', () => dropResearch());
    job.phase = 'typing';
    const slow = Math.round(prompt.length / 1000 * CONFIG.slowMsPer1000);
    job.typed = prompt;   // if the job fails before sending, handle() takes this text out of the box again
    let btn = await step('type', () => typeQuestion(prompt, slow, q));   // it paused stepMs after the button lit
    const before = find(CONFIG.answer, true).length;
    const asked = find(CONFIG.question, true).length;
    await quiet((CONFIG.sentMs + slow) / 1000 + 15);
    // the quiet call took a moment: the page may have drawn the box anew meanwhile (12-10, claude-win). Before sending the
    // box (found again) must hold the text and the send button must be clickable; if not, type once more, then give up.
    const ready = () => { const i = inputBox(); return !!i && CONFIG.inputText(i) === prompt && btnState(sendBtn(i)) === 'enabled'; };
    if (!ready()) {
      log(`job ${q.id}: after the quiet call the input box does not hold the text or the send button is ${btnState(sendBtn(inputBox()))}; typing again`);
      const had = inputBox();
      if (had && CONFIG.inputText(had)) await empty(had);
      btn = await step('type again', () => typeQuestion(prompt, slow, q));
      if (!ready()) {
        throw fail('notsent', `the input box did not hold the text before sending (${typingFacts(inputBox())}); not sent`);
      }
    }
    await step('send click', async () => { (btn.isConnected ? btn : sendBtn(inputBox()) || btn).click(); });   // the page may have drawn the button anew meanwhile
    job.sent = true;
    job.phase = 'sent';
    log(`job ${q.id}: sent, ${prompt.length} chars`);
    const t0 = Date.now();
    if (!await waitFor(() => find(CONFIG.question, true).length > asked, CONFIG.sentMs + slow)) {
      const err = pageError();
      const inp = inputBox();
      if (inp && CONFIG.inputText(inp)) { try { CONFIG.setInput(inp, ''); } catch (e) { /* leave it */ } }   // not left full for the next one
      throw fail('notsent', `the page did not take the message: no new question showed up within ${Math.round((CONFIG.sentMs + slow) / 1000)} s after sending ` +
        `(${prompt.length} chars; too long for the page?)` + (err ? '; MaiGPT said: ' + err : ''));
    }
    if (job.fresh) remember(newId());
    // counted from when the tab got the job, like W's own timeout
    const giveUpMs = Math.max(1000, (q.timeout || 180) * 1000 + CONFIG.graceMs);
    let endedAt = null;
    for (;;) {
      const why = await pause(500);
      const stop = find(CONFIG.stopButton);
      const stopShown = shown(stop);
      if (why) {
        if (stopShown) { log(`job ${q.id}: stop clicked (${why})`); await stopClicked(q, stop); }
        throw new Error('stopped as W said: ' + why);
      }
      if (Date.now() - job.t0 > giveUpMs) {
        if (stopShown) { log(`job ${q.id}: stop clicked (own timeout)`); await stopClicked(q, stop); }
        throw new Error(`no finished answer in ${Math.round(giveUpMs / 1000)} s (the script's own timeout)`);
      }
      const err = pageError();
      if (err) throw new Error('MaiGPT said: ' + err);
      if (await loggedOut()) throw new Error('login expired after the message was sent: the MaiGPT tab went to the login page (log in again in that tab)');
      const items = find(CONFIG.answer, true);
      if (items.length <= before) {
        if (!stopShown && Date.now() - t0 > CONFIG.startMs + slow) throw new Error(`no answer showed up in ${Math.round((CONFIG.startMs + slow) / 1000)} s after sending`);
        continue;
      }
      const last = items[items.length - 1];
      const body = last.querySelector(CONFIG.answerText);
      const text = body ? (CONFIG.readAnswer(body) || '') : '';
      chars = text.length;
      const doneShown = !!last.querySelector(CONFIG.doneMark);
      if (CONFIG.isDone({ stopShown, doneShown, text })) {
        let said = text.trim();
        if ((CONFIG.errorTexts || []).some((e) => e && said.startsWith(e))) {
          throw new Error('page returned its error message: ' + said.split('\n')[0].slice(0, 200));
        }
        if (CONFIG.codeBlock != null) {      // 0.3.6: code blocks the normal read did not reach
          if (!said) logShape(last, q);
          const codes = readCodes(last, q, said ? body : null, said ? 'outside the answer text' : 'the answer text read empty');
          if (codes) said = (said ? said + '\n\n' : '') + codes;
        }
        // an answer that only asks back (12-09, GPT drawing: no text, only a tool step, and the panel in the input
        // box's place) is still an answer: wait a moment for the panel when there is no text
        if (!said && CONFIG.choicePanel != null) await waitFor(() => (shown(find(CONFIG.choicePanel)) ? true : null), 2000);
        const asked = await askedBack(q);
        if (!said && !asked) throw new Error('the answer finished with no text in it (settings "answerText"?)');
        // a new chat's id: the address may get it only after the first message, or later still (12-11, 'address' on the real page)
        let conv = job.fresh ? newId() : CONFIG.chatId();
        if (job.fresh && !conv) {
          const t1 = Date.now();
          conv = await waitFor(newId, CONFIG.idWaitMs);
          log(conv ? `job ${q.id}: the new chat's id showed in the address ${((Date.now() - t1) / 1000).toFixed(1)} s after the answer`
            : `job ${q.id}: no conversation id showed in the address within ${CONFIG.idWaitMs / 1000} s after the answer: W is told this chat has none, so aos cannot open or delete it (it may stay on the page)`);
        }
        if (job.fresh) remember(conv);
        return { text: (said + asked).trim(), conv: conv || NOID };
      }
      if (stopShown || doneShown) { endedAt = null; continue; }
      if (endedAt == null) endedAt = Date.now();
      else if (Date.now() - endedAt >= CONFIG.endMs) {
        throw new Error(`the answer ended without its finished mark (stopped in the tab, or an error on the page?); ${text.length} chars were written`);
      }
    }
  }

  // ----- code blocks in an answer (0.3.6, 12-15) -----
  // The page draws a ```lang fence as a code box: a title bar (the language, shown capitalized; buttons) above the code.
  // The fence goes back as ```lang, the code, ``` (W reads a ```aos-calls fence as tool calls). The language: a class
  // language-X / lang-X or data-language / data-lang, else a one-word label near the code (lower-cased), else none;
  // none and the code starts with [{"name" = aos-calls. Logged: counts, lengths and where the language came from only.
  const skipped = (e, item) => { for (let x = e; x && x !== item; x = x.parentElement) if (x.matches(CONFIG.answerSkip)) return true; return false; };
  function codeLang(code, item, others) {
    for (const e of [code, code.parentElement, code.querySelector('code')]) {
      if (!e || e === item) continue;
      const m = /(?:^|\s)(?:language|lang)-([\w+.-]+)/.exec(typeof e.className === 'string' ? e.className : '');
      if (m) return [m[1].toLowerCase(), 'class'];
      const d = e.getAttribute('data-language') || e.getAttribute('data-lang');
      if (d && d.trim()) return [d.trim().toLowerCase(), 'data'];
    }
    let box = code;      // up at most 4 levels, not to the answer, not to a box that holds another code block
    for (let i = 0; i < 4 && box.parentElement && box.parentElement !== item; i++) {
      box = box.parentElement;
      if (others.some((o) => o !== code && box.contains(o))) break;
      const w = Array.from(box.querySelectorAll('*'))
        .filter((e) => !e.children.length && !code.contains(e) && !skipped(e, item))
        .map((e) => (e.textContent || '').trim()).find((t) => /^[A-Za-z][\w+.-]{0,29}$/.test(t));
      if (w) return [w.toLowerCase(), 'label'];
    }
    return [null, 'none'];
  }
  function readCodes(item, q, except, why) {
    const all = Array.from(item.querySelectorAll(CONFIG.codeBlock)).filter((e) => !skipped(e, item) && !(except && except.contains(e)));
    const outer = all.filter((e) => !all.some((o) => o !== e && o.contains(e)));
    if (!outer.length) return '';
    const how = [];
    const parts = outer.map((e) => {
      const code = (e.innerText || e.textContent || '').replace(/\s+$/, '');
      let [lang, by] = codeLang(e, item, outer);
      if (!lang && /^\s*\[\s*\{\s*"name"/.test(code)) [lang, by] = ['aos-calls', 'guessed'];
      how.push(`${code.length} chars, language by ${by}${lang === 'aos-calls' ? ' (aos-calls)' : ''}`);
      return code ? '```' + (lang || '') + '\n' + code + '\n```' : '';
    }).filter((p) => p);
    log(`job ${q.id}: ${why}; ${outer.length} code block(s) read: ${how.join('; ')}`);
    return parts.join('\n\n');
  }
  // the shape of the newest answer (tag, first two classes, depth, characters under it), never its text; a few log lines
  function logShape(item, q) {
    const out = [];
    const walk = (e, d) => {
      if (out.length >= 80) return;
      const cls = Array.from(e.classList).slice(0, 2).map((c) => c.slice(0, 24)).join('.');
      out.push(`${d}:${e.tagName.toLowerCase()}${cls ? '.' + cls : ''}:${(e.textContent || '').length}`);
      if (d < 10 && !(d && e.matches(CONFIG.answerSkip))) for (const c of e.children) walk(c, d + 1);
    };
    walk(item, 0);
    const lines = [];
    for (const s of out) {
      if (!lines.length || lines[lines.length - 1].length + s.length > 230) lines.push(s);
      else lines[lines.length - 1] += ' ' + s;
    }
    lines.slice(0, 10).forEach((l, i) => log(`job ${q.id}: answer shape ${i + 1}/${lines.length}: ${l}`));
  }

  // ----- deleting a chat (W's rm; only one this script opened) -----
  const hasId = (e, id) => [e, ...e.querySelectorAll('*')].some((x) => Array.from(x.attributes).some((a) => a.value.includes(id)));
  function chatItem(D, id) {
    const items = find(D.item, true);
    const byId = items.filter((e) => hasId(e, id));
    if (byId.length) return byId.length === 1 ? byId[0] : null;
    if (CONFIG.chatId() !== id) return null;
    const cur = items.filter((e) => e.matches(D.current));
    return cur.length === 1 ? cur[0] : null;
  }
  async function deleteSteps(D, id) {
    if (!id) throw new Error('the address had no conversation id when aos opened the chat');
    if (CONFIG.chatId() !== id) throw new Error('the tab now shows another chat, not the one aos opened');
    const item = await waitFor(() => chatItem(D, id), 5000);
    if (!item) throw new Error('could not tell which side-list item is the chat aos opened');
    const menu = item.querySelector(D.menu);
    if (!menu) throw new Error('no menu button on the chat\'s side-list item (settings "deleteChat.menu")');
    menu.click();
    const del = await waitFor(() => find(D.del), 3000);
    if (!del) throw new Error('the delete choice did not show up in the menu (settings "deleteChat.del")');
    if (CONFIG.chatId() !== id) throw new Error('the tab switched to another chat while the menu was open');
    del.click();
    const ok = await waitFor(() => { const b = find(D.confirm); return shown(b) ? b : null; }, 3000);
    const old = new Set(find(D.notice, true));    // a note from an earlier delete may still be up
    if (ok) ok.click();
    // done = a new "deleted" note, or the page has left this chat and no item carries its id (the user may be adding
    // or deleting chats at the same time, so the number of items says nothing)
    const said = () => find(D.notice, true).some((n) => !old.has(n) && (n.textContent || '').includes(D.noticeText));
    const left = () => CONFIG.chatId() !== id && !find(D.item, true).some((e) => hasId(e, id)) && !item.isConnected;
    const gone = await waitFor(() => said() || left(), D.doneMs || 10000);
    if (!gone) {
      throw new Error((ok ? 'no "deleted" note and still in the side list' : 'no confirm box showed up and the chat is still in the side list') +
        ` ${(D.doneMs || 10000) / 1000} s after`);
    }
    log(ok ? 'chat deleted' : 'chat deleted (no confirm box showed up)');
  }
  // W's rm: only a chat this script opened; it is opened first (by its address) so the side list's item is the open one
  async function rmJob(q) {
    if (q.conv === NOID) {
      throw fail('notsent', 'the page never showed this chat\'s conversation id in the address, so aos cannot open it to delete it: ' +
        'the chat may still be on the page (delete it there by hand, then "webchat forget" it)');
    }
    if (!myChats().includes(q.conv)) throw fail('notsent', 'not a chat this script opened');
    if (!CONFIG.deleteChat) throw fail('notsent', 'the script has no deleteChat settings');
    if (!q.resumed) await step('page free', () => pageFree(q));
    try {
      if (!await step('open chat', () => openChat(q))) return null;
    } catch (e) {
      if (e.code !== 'gone') throw e;
      forgetChat(q.conv);
      log(`job ${q.id}: the chat to delete is not there any more`);
      return { ok: true };
    }
    try {
      await step('delete', () => deleteSteps(CONFIG.deleteChat, q.conv));
    } catch (e) {
      escape();
      throw fail('notsent', 'chat not deleted: ' + e.message);
    }
    forgetChat(q.conv);
    return { ok: true };
  }

  let leaving = false;   // the tab is reloading to open a chat: no answer, no more polling here
  // 0.3.9: the page reloaded by the script itself, with why (kept over the reload, said in the next "up" line)
  function reloadPage(why) {
    leaving = true;
    try { sessionStorage.setItem('aos-maigpt-why', why); } catch (e) { /* the up line then says nothing of it */ }
    location.reload();
  }
  // 0.3.9: resolves when the job j showed no sign of life (a wait, a step) for stuckMs, outside a quiet time
  function stuck(j) {
    return new Promise((resolve) => {
      (async () => {
        while (job === j) {
          await localSleep(5000);
          if (job === j && Date.now() - j.alive > CONFIG.stuckMs && Date.now() > (j.quietUntil || 0)) { resolve(Date.now() - j.alive); return; }
        }
      })();
    });
  }
  async function work(q) {
    if (q.op === 'rm') return rmJob(q);
    if (q.op === 'send') return sendJob(q);
    if (q.op === 'reload') return { ok: true, reload: true };
    throw fail('bad', `this script (${VERSION}) does not know the op "${String(q.op).slice(0, 40)}"; nothing done`);
  }
  async function handle(q) {
    job = { id: q.id, sent: false, phase: q.resumed ? 'opening' : null, t0: Date.now(), conv: q.conv, alive: Date.now(),
      fresh: q.op === 'send' && q.conv == null, before: CONFIG.chatId() };   // before: the chat the address names now (not this job's, if new)
    const j = job;
    chars = 0;
    const t0 = Date.now();
    let res;
    try {
      const r = await Promise.race([work(q), stuck(j).then((ms) => {
        j.reloadAfter = true;
        throw fail(j.sent ? 'sent' : 'notsent', `the script was stuck in "${j.step || 'no step yet'}" for ${Math.round(ms / 1000)} s; the page is reloaded`);
      })]);
      if (r === null) { leaving = true; return; }
      res = Object.assign({ id: q.id }, r);
      delete res.reload;
      if (r.reload) j.reloadAfter = 'asked';
    } catch (e) {
      res = { id: q.id, error: e.message || String(e), code: e.code || (job.sent ? 'sent' : 'notsent') };
      if (job.sent && jobConv()) res.conv = jobConv();
      if (job.fresh && newId()) remember(newId());
      if (!j.sent && j.typed) {   // what this job typed but did not send would stop the next job ("already has text")
        const i = inputBox();
        if (i && CONFIG.inputText(i) === j.typed) { try { await empty(i); log(`job ${q.id}: the text it typed was taken out of the input box`); } catch (e2) { /* the next job says so */ } }
      }
    }
    job = null;
    try { await http('POST', '/script/answer', res, 15000); } catch (e) { /* W times it out */ }
    const what = res.error != null ? `failed (${res.code}): ${res.error}` : res.text != null ? `answered, ${res.text.length} chars` : 'done';
    log(`job ${q.id} (${q.op}): ${what} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
    if (j.reloadAfter) {     // asked by W, or work may be left running on the page: a reload stops it (the tab stays the aos tab)
      await localSleep(300);
      reloadPage(j.reloadAfter === 'asked' ? 'W asked (reload-page)' : `after job ${q.id} (${j.step || 'no step'})`);
    }
  }

  // the page's requestAnimationFrame must be the one this script put in (checked after the page's own code ran): the
  // log says so after DOMContentLoaded and 5 s after load
  function watchFrames() {
    if (!CONFIG.frames) return;
    const later = async () => {
      await localSleep(5000);
      log(`5 s after load: ${framesFact()}`);
    };
    if (doc.readyState === 'complete') later(); else W.addEventListener('load', later, { once: true });
  }
  // 0.3.9: what this load of the page is: why it was reloaded (by the script), and whether the browser had discarded it
  function loadFacts() {
    let why = null;
    try { why = sessionStorage.getItem('aos-maigpt-why'); sessionStorage.removeItem('aos-maigpt-why'); } catch (e) { /* none */ }
    return (why ? `; reloaded by the script: ${why}` : '') + (doc.wasDiscarded ? '; the browser had discarded this tab' : '');
  }
  // 0.3.9 (pushed, not checked): Chrome is said not to freeze a page that holds a Web Lock; one is held for good. The
  // page lifecycle's freeze and resume are logged, so a tab the browser froze shows in W/log once it runs again.
  function lifecycle() {
    try { navigator.locks.request('aos-maigpt-tab', () => new Promise(() => {})); } catch (e) { /* no Web Locks */ }
    let frozen = null;
    doc.addEventListener('freeze', () => { frozen = Date.now(); });
    doc.addEventListener('resume', () => { if (frozen) log(`the browser froze this tab for ${Math.round((Date.now() - frozen) / 1000)} s`); frozen = null; });
    W.addEventListener('unhandledrejection', (ev) => { const r = ev && ev.reason; log(`unhandled: ${(r && r.message) || String(r)}`.slice(0, 300)); });
  }
  // 0.3.9: W gone silent for lostMs after it had answered: reload the page (Tampermonkey may have gone away under the
  // tab, and only a reload brings it back), once in reloadEveryMs at most
  let lastOk = 0;
  function lostW() {
    if (!lastOk || Date.now() - lastOk < CONFIG.lostMs) return false;
    let last = 0;
    try { last = Number(sessionStorage.getItem('aos-maigpt-lost') || 0); } catch (e) { return false; }
    if (Date.now() - last < CONFIG.reloadEveryMs) return false;
    try { sessionStorage.setItem('aos-maigpt-lost', String(Date.now())); } catch (e) { return false; }
    reloadPage(`no word from W for ${Math.round((Date.now() - lastOk) / 1000)} s`);
    return true;
  }
  async function once() {
    if (CONFIG.offPage(location)) {   // the all-chats page has no input box: back to the chat page (a reload; the tab stays the aos tab)
      log('on the all-chats page; going back to the chat page');
      await localSleep(300);
      leaving = true;
      location.assign(CONFIG.homeUrl(location));
      return;
    }
    // a person is needed (the login page): no polling, so W shows offline with the reason it was last told
    if (CONFIG.loginMark != null && shown(find(CONFIG.loginMark))) { await localSleep(5000); return; }
    let r;
    try {
      r = await http('GET', `/script/next?wait=25&v=${VERSION}&ops=${OPS.join(',')}&load=${LOAD}`, null, 40000);
    } catch (e) {
      if (!lostW()) await localSleep(3000);
      return;
    }
    lastOk = Date.now();
    if (r.status === 200 && r.json && r.json.id != null) await handle(r.json);
    else if (r.status !== 204) await localSleep(3000);
  }
  async function loop() {
    const gi = typeof GM_info !== 'undefined' ? GM_info : null;   // eslint-disable-line no-undef
    const hdr = (gi && gi.script && gi.script.version) || '?';
    log(`up in this tab: script ${VERSION} (header ${hdr}, Tampermonkey ${(gi && gi.version) || '?'}; load ${LOAD}${loadFacts()}); ` +
      `timers by ${timers.by}${timers.why ? ' (' + timers.why + ')' : ''}; ${framesFact()}`);
    lifecycle();
    watchFrames();
    while (!leaving) {     // 0.3.9: nothing that goes wrong in one round stops the polling
      try {
        await once();
      } catch (e) {
        job = null;
        log(`poll loop: ${(e && e.message) || String(e)}`.slice(0, 300));
        await localSleep(3000);
      }
    }
  }
  // everything that needs the page's DOM waits until it is there (the script runs at document-start)
  if (doc.readyState !== 'loading') loop();
  else doc.addEventListener('DOMContentLoaded', loop, { once: true });
}());
