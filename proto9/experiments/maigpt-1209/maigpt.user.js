// maigpt.user.js: the Tampermonkey script for the MaiGPT tab, the page half of a webchat proc W (04a "跟分頁的協定", line p9-wca-1210) -- asks W (127.0.0.1) for jobs by long poll; a send opens a new chat (the model and thinking effort the job names) or opens the chat it names by its address (the tab reloads and takes the same job again), types the message, waits for the answer's finished mark and sends the text back with the chat's id; an rm deletes a chat, only one this script opened (kept in GM storage); errors go back with a code (notsent, sent, gone, human); everything about how the page looks is in the CONFIG block below (filled from the real page on 12-09, see 真頁面DOM-1209.md).
// ==UserScript==
// @name         aos webchat MaiGPT
// @namespace    aos-maigpt-1209
// @version      0.3.2
// @description  The MaiGPT tab first opened with #aos at the end of its address works for aos's webchat proc (on 127.0.0.1): sends messages, reads answers, deletes the chats it opened.
// @match        https://MAIGPT-HOST-FILL-ME/maigpt*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-idle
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
    // the model and thinking effort come with each job (webchat new / send --model, --effort): a model is picked by the
    // start of the choice's text; an effort is one of '預設' | '關閉' | '低' | '中' | '高' (models tagged 思考 only)
    maxChars: 300000,                   // the most characters sent in one message (as textarea.value.length counts them); longer =
                                        // not sent, failed. 300000 set by the user on 12-09 (300000 went through fine there,
                                        // more was not tried); null = no limit. The box's maxlength and a read-back are checked anyway.

    input: 'textarea[name="text"]',                     // a plain textarea (Vue); may take a second or two to show up
    sendButton: 'button.ant-btn-circle.ant-btn-primary', // disabled while the box is empty
    stopButton: 'button.stop-response-btn',             // replaces the send button while an answer is being written
    question: '.message-item.message-client',           // one per message sent; a new one = the page took the message
    answer: '.message-item.message-agent',              // one per answer, oldest first; the last one is the newest
    answerText: '.message-content-with-citations',      // the answer's text inside it (not the 已思考 part)
    doneMark: '[data-testid="message-feedback-actions"]', // the copy / like / dislike / fork row, inside a finished answer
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
    graceMs: 15000,                     // the script gives up this long after W's limit (if W cannot say stop)
    readyMs: 15000,                     // the input box must be there (and, after clicking newChat, empty) within this
    openedMs: 20000,                    // a chat opened by its address must show its earlier messages within this, else it is gone
    stepMs: 400,                        // pause between clicks

    // put the question into the input box: Vue listens for input events, so the native setter plus an input event
    // (the script then checks that the send button became clickable)
    setInput(el, text) {
      el.focus();
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    },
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
  function http(method, path, body, timeoutMs) {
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
  const localSleep = (ms) => new Promise((r) => setTimeout(r, ms));
  function log(line) {
    console.log('[aos-maigpt] ' + line);   // never the question or the answer, only lengths
    http('POST', '/script/log', { line }, 5000).catch(() => {});
  }
  // A pause driven by W (it holds the request ms milliseconds): a background tab's timers are slowed down by Chrome,
  // network replies are not. With a job it is also the heartbeat (its phase: opening, typing, sent; the chat's id once
  // known); the reply says whether to stop.
  let job = null;
  let chars = 0;
  const beatBody = (extra) => (job ? Object.assign({ id: job.id, phase: job.phase, chars }, CONFIG.chatId() ? { conv: CONFIG.chatId() } : {}, extra) : {});
  async function pause(ms) {
    try {
      const r = await http('POST', '/script/beat?ms=' + ms, beatBody(), ms + 10000);
      return (r.json && r.json.cancel) ? (r.json.why || 'cancelled') : null;
    } catch (e) {
      await localSleep(ms);
      return null;
    }
  }
  // tell W the page may freeze for up to s seconds (typing or sending a long message); also says the phase now
  async function quiet(s) {
    try { await http('POST', '/script/beat?ms=0', beatBody({ quiet: Math.ceil(s) }), 10000); } catch (e) { /* W's own rule then */ }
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

  // opens a new chat; returns its id from the address (null if the address has none)
  async function openNewChat() {
    const before = CONFIG.chatId();
    await clickSteps(CONFIG.newChat, 'newChat');
    const ready = await waitFor(() => {
      const inp = find(CONFIG.input);
      return inp && !CONFIG.inputText(inp).trim() && find(CONFIG.answer, true).length === 0;
    }, CONFIG.readyMs);
    if (!ready) throw new Error(`no empty new chat within ${CONFIG.readyMs / 1000} s after clicking newChat`);
    const id = await waitFor(() => { const i = CONFIG.chatId(); return i && i !== before ? i : null; }, 3000);
    if (!id) log('the new chat has no new conversation id in the address (W cannot open it again or delete it)');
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
      throw new Error(`model "${m}" ${hits.length ? 'matches more than one choice' : 'is not in the model list'} (choices: ${all}); not sent`);
    }
    hits[0].click();
    const ok = await waitFor(() => { const b = find(CONFIG.modelButton); return b && names(hits[0].textContent, CONFIG.modelNow(b)); }, 3000);
    if (find(CONFIG.modelOption)) escape();
    if (!ok) throw new Error(`could not switch the model to "${m}" (the page still shows "${CONFIG.modelNow(find(CONFIG.modelButton) || trig)}"); not sent`);
    log(`model set to ${m}`);
  }
  async function pickEffort(e) {
    if (e == null) return;
    // it may show up late (seen 12-09), so wait for it
    const trig = await waitFor(() => { const t = find(CONFIG.effortButton); return shown(t) ? t : null; }, CONFIG.readyMs);
    if (!trig) {
      const b = find(CONFIG.modelButton);
      throw new Error(`effort "${e}" is set but no thinking-effort button showed up in ${CONFIG.readyMs / 1000} s ` +
        `(model "${b ? CONFIG.modelNow(b) : '?'}" may not think); not sent`);
    }
    if (flat(trig.textContent) === e) return;
    trig.click();
    const opts = await waitFor(() => { const o = find(CONFIG.effortOption, true); return o.length ? o : null; }, 3000);
    if (!opts) throw new Error(`the thinking-effort list did not open; wanted "${e}"`);
    const hit = opts.find((o) => CONFIG.effortLabel(o) === e);
    if (!hit) {
      const all = opts.map((o) => CONFIG.effortLabel(o)).join(', ');
      escape();
      throw new Error(`effort "${e}" is not among the choices (${all}); not sent`);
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

  // types the question and checks that the page took all of it (nothing cut) and the send button became clickable;
  // on any doubt the box is emptied and nothing is sent
  async function typeQuestion(text, slow) {
    const inp = await waitFor(() => find(CONFIG.input), CONFIG.readyMs);
    if (!inp) throw new Error('the input box is not on the page (settings "input")');
    const clear = () => { try { CONFIG.setInput(inp, ''); } catch (e) { /* leave it */ } };
    if (inp.maxLength > 0 && text.length > inp.maxLength) {
      throw new Error(`input too long: ${text.length} chars, limit ${inp.maxLength} (the input box's maxlength); not sent`);
    }
    await quiet((CONFIG.sentMs + slow) / 1000 + 15);
    CONFIG.setInput(inp, text);
    const back = CONFIG.inputText(inp) || '';
    if (back.length !== text.length) {
      clear();
      throw new Error(`input too long: ${text.length} chars, but the input box kept ${back.length} (cut by the page); not sent`);
    }
    const btn = await waitFor(() => {
      const b = find(CONFIG.sendButton);
      return b && !b.disabled && b.getAttribute('aria-disabled') !== 'true' ? b : null;
    }, 3000 + slow);
    if (btn) return btn;
    const had = !!find(CONFIG.sendButton);
    clear();
    throw new Error(had
      ? 'the send button stayed disabled after typing: the page did not take the text (see CONFIG.setInput)'
      : 'the send button is not on the page (settings "sendButton")');
  }

  // MaiGPT may ask back with a panel of options: its text goes after the answer, and the panel is closed (skipped).
  async function askedBack(q) {
    if (CONFIG.choicePanel == null) return '';
    const p = find(CONFIG.choicePanel);
    if (!shown(p)) return '';
    const t = (CONFIG.readChoice(p) || '').trim();
    try { await clickSteps(CONFIG.choiceSkip, 'choiceSkip'); } catch (e) { log(`job ${q.id}: ask-back panel not closed: ${e.message}`); }
    log(`job ${q.id}: MaiGPT asked back with a panel (${t.length} chars), added to the answer`);
    return t ? '\n\n[MaiGPT asks back]\n' + t : '';
  }

  // an error that tells W what happened (04a: notsent -> 1, sent -> 3, gone -> 4, human -> 5); a plain Error counts as
  // sent once the message went out, else notsent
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
    const inp = await waitFor(() => find(CONFIG.input), CONFIG.readyMs);
    if (!inp) {
      if (await loggedOut()) throw fail('human', 'login expired: the MaiGPT tab shows the login page (log in again in that tab)');
      throw fail('human', `the input box is not on the page after ${CONFIG.readyMs / 1000} s: a screen the script does not know (settings "input")`);
    }
    if (CONFIG.inputText(inp).trim()) throw fail('notsent', 'the input box already has text in it (someone typing in the aos tab?); left as it is');
    if (shown(find(CONFIG.stopButton))) throw fail('notsent', `an answer is still being written in the aos tab; job ${q.id} not started`);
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

  async function sendJob(q) {
    const prompt = q.text.replace(/\r\n?/g, '\n');   // a textarea keeps \n only
    if (CONFIG.maxChars != null && prompt.length > CONFIG.maxChars) {
      throw fail('notsent', `input too long: ${prompt.length} chars, limit ${CONFIG.maxChars} (CONFIG.maxChars); not sent`);
    }
    if (CONFIG.offPage(location)) log(`job ${q.id}: the tab is on the all-chats page; going on from the side list`);
    if (!q.resumed) await pageFree(q);   // a reopened chat is checked after it shows (a deleted one may have no input box)
    if (q.conv == null) {
      await openNewChat();
      await pickModel(q.model);
      await pickEffort(q.effort);
    } else {
      if (!await openChat(q)) return null;
      await pageFree(q);
    }
    await dropResearch();
    job.phase = 'typing';
    const slow = Math.round(prompt.length / 1000 * CONFIG.slowMsPer1000);
    const btn = await typeQuestion(prompt, slow);
    await pause(CONFIG.stepMs);
    const before = find(CONFIG.answer, true).length;
    const asked = find(CONFIG.question, true).length;
    await quiet((CONFIG.sentMs + slow) / 1000 + 15);
    btn.click();
    job.sent = true;
    job.phase = 'sent';
    log(`job ${q.id}: sent, ${prompt.length} chars`);
    const t0 = Date.now();
    if (!await waitFor(() => find(CONFIG.question, true).length > asked, CONFIG.sentMs + slow)) {
      const err = pageError();
      const inp = find(CONFIG.input);
      if (inp && CONFIG.inputText(inp)) { try { CONFIG.setInput(inp, ''); } catch (e) { /* leave it */ } }   // not left full for the next one
      throw fail('notsent', `the page did not take the message: no new question showed up within ${Math.round((CONFIG.sentMs + slow) / 1000)} s after sending ` +
        `(${prompt.length} chars; too long for the page?)` + (err ? '; MaiGPT said: ' + err : ''));
    }
    if (q.conv == null) remember(CONFIG.chatId());
    // counted from when the tab got the job, like W's own limit
    const limit = Math.max(1000, (q.timeout || 180) * 1000 + CONFIG.graceMs);
    let endedAt = null;
    for (;;) {
      const why = await pause(500);
      const stop = find(CONFIG.stopButton);
      const stopShown = shown(stop);
      if (why) {
        if (stopShown) { stop.click(); log(`job ${q.id}: stop clicked (${why})`); }
        throw new Error('stopped as W said: ' + why);
      }
      if (Date.now() - job.t0 > limit) {
        if (stopShown) { stop.click(); log(`job ${q.id}: stop clicked (own limit)`); }
        throw new Error(`no finished answer in ${Math.round(limit / 1000)} s (the script's own limit)`);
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
        const said = text.trim();
        if ((CONFIG.errorTexts || []).some((e) => e && said.startsWith(e))) {
          throw new Error('page returned its error message: ' + said.split('\n')[0].slice(0, 200));
        }
        // an answer that only asks back (12-09, GPT drawing: no text, only a tool step, and the panel in the input
        // box's place) is still an answer: wait a moment for the panel when there is no text
        if (!said && CONFIG.choicePanel != null) await waitFor(() => (shown(find(CONFIG.choicePanel)) ? true : null), 2000);
        const asked = await askedBack(q);
        if (!said && !asked) throw new Error('the answer finished with no text in it (settings "answerText"?)');
        return { text: (said + asked).trim(), conv: CONFIG.chatId() };
      }
      if (stopShown || doneShown) { endedAt = null; continue; }
      if (endedAt == null) endedAt = Date.now();
      else if (Date.now() - endedAt >= CONFIG.endMs) {
        throw new Error(`the answer ended without its finished mark (stopped in the tab, or an error on the page?); ${text.length} chars were written`);
      }
    }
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
    if (!myChats().includes(q.conv)) throw fail('notsent', 'not a chat this script opened');
    if (!CONFIG.deleteChat) throw fail('notsent', 'the script has no deleteChat settings');
    if (!q.resumed) await pageFree(q);
    try {
      if (!await openChat(q)) return null;
    } catch (e) {
      if (e.code !== 'gone') throw e;
      forgetChat(q.conv);
      log(`job ${q.id}: the chat to delete is not there any more`);
      return { ok: true };
    }
    try {
      await deleteSteps(CONFIG.deleteChat, q.conv);
    } catch (e) {
      escape();
      throw fail('notsent', 'chat not deleted: ' + e.message);
    }
    forgetChat(q.conv);
    return { ok: true };
  }

  let leaving = false;   // the tab is reloading to open a chat: no answer, no more polling here
  async function handle(q) {
    job = { id: q.id, sent: false, phase: q.resumed ? 'opening' : null, t0: Date.now() };
    chars = 0;
    const t0 = Date.now();
    let res;
    try {
      const r = q.op === 'rm' ? await rmJob(q) : await sendJob(q);
      if (r === null) { leaving = true; return; }
      res = Object.assign({ id: q.id }, r);
    } catch (e) {
      res = { id: q.id, error: e.message || String(e), code: e.code || (job.sent ? 'sent' : 'notsent') };
      if (job.sent && CONFIG.chatId()) res.conv = CONFIG.chatId();
    }
    job = null;
    try { await http('POST', '/script/answer', res, 15000); } catch (e) { /* W times it out */ }
    const what = res.error != null ? `failed (${res.code}): ${res.error}` : res.text != null ? `answered, ${res.text.length} chars` : 'done';
    log(`job ${q.id} (${q.op}): ${what} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
  }

  async function loop() {
    log('up in this tab');
    while (!leaving) {
      if (CONFIG.offPage(location)) {   // the all-chats page has no input box: back to the chat page (a reload; the tab stays the aos tab)
        log('on the all-chats page; going back to the chat page');
        await localSleep(300);
        location.assign(CONFIG.homeUrl(location));
        return;
      }
      // a person is needed (the login page): no polling, so W shows offline with the reason it was last told
      if (CONFIG.loginMark != null && shown(find(CONFIG.loginMark))) { await localSleep(5000); continue; }
      let r;
      try {
        r = await http('GET', '/script/next?wait=25', null, 40000);
      } catch (e) {
        await localSleep(3000);
        continue;
      }
      if (r.status === 200 && r.json && r.json.id != null) await handle(r.json);
      else if (r.status !== 204) await localSleep(3000);
    }
  }
  loop();
}());
