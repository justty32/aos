// maigpt.user.js: the Tampermonkey script for the MaiGPT tab -- asks the bridge (127.0.0.1) for questions by long poll, opens a new chat, types the question, waits for the answer to finish, sends it back; everything about how the page looks is in the CONFIG block below.
// ==UserScript==
// @name         aos MaiGPT bridge
// @namespace    aos-maigpt-1209
// @version      0.1.0
// @description  Answers aos questions in the MaiGPT tab whose address ends in #aos (via the bridge on 127.0.0.1).
// @match        https://MAIGPT-HOST-FILL-ME/*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_registerMenuCommand
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-idle
// @noframes
// ==/UserScript==

/* eslint-disable no-await-in-loop */
(function () {
  'use strict';

  // ==CONFIG==
  // Everything that depends on how the MaiGPT page looks. "FILL-ME" = to be filled from the F12 screenshots.
  // A "target" is: a CSS selector string; or {text: 'visible text'} (the smallest element whose text is exactly that,
  // optionally {text, within: 'css'}); or a function (doc) => element.
  const CONFIG = {
    bridge: 'http://127.0.0.1:47319',   // the bridge (WSL); Windows reaches WSL's 127.0.0.1 by localhost forwarding
    token: '1',                         // sent as X-Aos-Bridge; put the token here if the bridge runs with --token-file
    tabMarker: '#aos',                  // only a tab opened with this at the end of its address works for aos
    keepChats: true,                    // keep the chats aos made (the Tampermonkey menu flips it; kept per browser)

    input: 'FILL-ME',                   // the input box (textarea or contenteditable); placeholder 請輸入您想問的問題 on 12-09
    sendButton: 'FILL-ME',              // the send button (on 12-09 the round button at the bottom right)
    stopButton: 'FILL-ME',              // there only while an answer is being written (12-09: the same round button shows a square)
    answer: 'FILL-ME',                  // every answer box; the last one is the newest
    newChat: [{ text: '新對話' }],       // steps clicked in order to open a new chat (12-09 screenshot: 新對話 at the top of the list)
    deleteChat: null,                   // steps to delete the current chat, e.g. [menu, {text: '刪除'}, {text: '確定'}]; null = never delete (logged)
    loginMark: null,                    // a target there only on the login page (null = do not check)
    errorBox: null,                     // a target holding an error message (too fast, too long); null = do not check
    doneMark: null,                     // a target that shows under each finished answer (12-09: the copy / thumbs row); null = quiet rule only
    choicePanel: null,                  // the panel where MaiGPT asks back with options (seen 12-09); null = not looked for
    choiceSkip: [{ text: '略過' }],      // steps that close that panel (12-09 screenshot: 略過)

    quietMs: 2000,                      // done = no stop button and the answer has not changed for this long
    startMs: 30000,                     // the answer box must show up within this after sending
    readyMs: 15000,                     // after opening a new chat, the input box must be there and empty within this
    stepMs: 400,                        // pause between clicks

    // how to put the question into the input box (a React textarea needs the native setter and an input event)
    setInput(el, text) {
      el.focus();
      if (el.isContentEditable) {
        const sel = el.ownerDocument.getSelection();
        sel.selectAllChildren(el);
        if (!el.ownerDocument.execCommand('insertText', false, text)) el.textContent = text;
        el.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: 'insertText', data: text }));
        return;
      }
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    },
    // the text now in the input box (to see whether someone is typing there)
    inputText(el) { return el.isContentEditable ? el.innerText : el.value; },
    // the answer text from an answer box
    readAnswer(el) { return el.innerText; },
    // the answer text from the ask-back panel (its question and options), added after the answer
    readChoice(el) { return el.innerText; },
    // is the answer finished? s = {stopShown, quietMs, text, answers, doneMarks}
    isDone(s, cfg) {
      if (s.stopShown || !s.text.trim()) return false;
      if (cfg.doneMark != null && s.doneMarks >= s.answers) return s.quietMs >= 300;
      return s.quietMs >= cfg.quietMs;
    },
  };
  // ==/CONFIG==

  const W = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window;   // eslint-disable-line no-undef
  const doc = document;

  // ----- this tab or not -----
  // The marker is looked at on load only; the tab then stays the aos tab (sessionStorage is per tab), because opening
  // a new chat may change the address and drop the marker.
  try {
    if (location.hash === CONFIG.tabMarker || location.href.endsWith(CONFIG.tabMarker)) sessionStorage.setItem('aos-maigpt-tab', '1');
  } catch (e) { /* no sessionStorage: then only with the marker */ }
  let mine = location.href.endsWith(CONFIG.tabMarker);
  try { mine = mine || sessionStorage.getItem('aos-maigpt-tab') === '1'; } catch (e) { /* as above */ }

  // ----- keep chats or not (the menu) -----
  const keepChats = () => GM_getValue('keepChats', CONFIG.keepChats);   // eslint-disable-line no-undef
  if (typeof GM_registerMenuCommand === 'function') {   // eslint-disable-line no-undef
    GM_registerMenuCommand('aos: keep / delete the chats aos makes', () => {   // eslint-disable-line no-undef
      GM_setValue('keepChats', !keepChats());   // eslint-disable-line no-undef
      W.alert(`aos: the chats aos makes are now ${keepChats() ? 'KEPT' : 'DELETED after each answer'}`);
    });
  }
  if (!mine) return;

  // ----- talking to the bridge -----
  function http(method, path, body, timeoutMs) {
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({   // eslint-disable-line no-undef
        method,
        url: CONFIG.bridge + path,
        headers: { 'Content-Type': 'application/json', 'X-Aos-Bridge': CONFIG.token },
        data: body == null ? undefined : JSON.stringify(body),
        timeout: timeoutMs,
        onload: (r) => {
          let json = null;
          try { json = r.responseText ? JSON.parse(r.responseText) : null; } catch (e) { json = null; }
          resolve({ status: r.status, json });
        },
        onerror: () => reject(new Error('bridge not reachable')),
        ontimeout: () => reject(new Error('bridge timed out')),
      });
    });
  }
  const localSleep = (ms) => new Promise((r) => setTimeout(r, ms));
  function log(line) {
    console.log('[aos-maigpt] ' + line);   // never the question or the answer, only lengths
    http('POST', '/script/log', { line }, 5000).catch(() => {});
  }
  // A pause driven by the bridge (it holds the request ms milliseconds): a background tab's timers are slowed down by
  // Chrome, network replies are not. With a question it is also the heartbeat; the reply says whether to stop.
  let job = null;
  let chars = 0;
  async function pause(ms) {
    try {
      const r = await http('POST', '/script/beat?ms=' + ms, job ? { id: job.id, chars } : {}, ms + 10000);
      return (r.json && r.json.cancel) ? (r.json.why || 'cancelled') : null;
    } catch (e) {
      await localSleep(ms);
      return null;
    }
  }

  // ----- the page -----
  function find(t, all) {
    if (t == null || t === 'FILL-ME') return all ? [] : null;
    if (typeof t === 'function') { const e = t(doc); return all ? (e ? [e] : []) : e; }
    if (typeof t === 'string') return all ? Array.from(doc.querySelectorAll(t)) : doc.querySelector(t);
    if (t.text != null) {
      const root = t.within ? doc.querySelector(t.within) : doc.body;
      if (!root) return all ? [] : null;
      const hits = Array.from(root.querySelectorAll('*')).filter((e) => (e.textContent || '').trim() === t.text);
      const leaves = hits.filter((e) => !hits.some((o) => o !== e && e.contains(o)));
      return all ? leaves : (leaves[0] || null);
    }
    return all ? [] : null;
  }
  const shown = (e) => !!e && e.isConnected && !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const notSet = (k) => CONFIG[k] === 'FILL-ME' || (Array.isArray(CONFIG[k]) && CONFIG[k].some((s) => s === 'FILL-ME'));

  async function clickSteps(steps, what) {
    for (let i = 0; i < steps.length; i++) {
      let el = null;
      for (let t = 0; t < 10 && !el; t++) { el = find(steps[i]); if (!el) await pause(300); }
      if (!el) throw new Error(`${what}: step ${i + 1} not found on the page (settings "${what}")`);
      el.click();
      await pause(CONFIG.stepMs);
    }
  }

  async function openNewChat() {
    await clickSteps(CONFIG.newChat, 'newChat');
    const end = Date.now() + CONFIG.readyMs;
    for (;;) {
      const inp = find(CONFIG.input);
      if (inp && !CONFIG.inputText(inp).trim() && find(CONFIG.answer, true).length === 0) return inp;
      if (Date.now() > end) throw new Error(`no empty new chat within ${CONFIG.readyMs / 1000} s after clicking newChat`);
      await pause(300);
    }
  }

  async function deleteChat() {
    if (!CONFIG.deleteChat || !CONFIG.deleteChat.length) {
      log('chat kept although "keep chats" is off: no deleteChat steps in the settings yet');
      return;
    }
    try {
      await clickSteps(CONFIG.deleteChat, 'deleteChat');
      log('chat deleted');
    } catch (e) {
      log('chat not deleted: ' + e.message);
    }
  }

  async function sendButton() {
    for (let t = 0; t < 20; t++) {
      const b = find(CONFIG.sendButton);
      if (b && !b.disabled && b.getAttribute('aria-disabled') !== 'true') return b;
      await pause(250);
    }
    throw new Error('the send button is not there or stays disabled (settings "sendButton")');
  }

  function loggedOut() { return CONFIG.loginMark != null && shown(find(CONFIG.loginMark)); }
  function pageError() {
    if (CONFIG.errorBox == null) return null;
    const e = find(CONFIG.errorBox);
    return shown(e) && (e.innerText || '').trim() ? e.innerText.trim().slice(0, 500) : null;
  }

  // MaiGPT may ask back with a panel of options: its text goes after the answer, and the panel is closed (skipped).
  async function askedBack(q) {
    if (CONFIG.choicePanel == null) return '';
    const p = find(CONFIG.choicePanel);
    if (!shown(p)) return '';
    const t = (CONFIG.readChoice(p) || '').trim();
    try { await clickSteps(CONFIG.choiceSkip, 'choiceSkip'); } catch (e) { log(`question ${q.id}: ask-back panel not closed: ${e.message}`); }
    log(`question ${q.id}: MaiGPT asked back with a panel (${t.length} chars), added to the answer`);
    return t ? '\n\n[MaiGPT asks back]\n' + t : '';
  }

  async function work(q) {
    for (const k of ['input', 'sendButton', 'stopButton', 'answer', 'newChat']) {
      if (notSet(k)) throw new Error(`the script's settings are not filled in yet ("${k}" is FILL-ME)`);
    }
    if (loggedOut()) throw new Error('login expired: the MaiGPT tab shows the login page (log in again in that tab)');
    const now = find(CONFIG.input);
    if (!now) throw new Error('the input box is not on the page (settings "input"); is the tab on the chat page?');
    if (CONFIG.inputText(now).trim()) throw new Error('the input box already has text in it (someone typing in the aos tab?); left as it is');
    if (shown(find(CONFIG.stopButton))) throw new Error('an answer is still being written in the aos tab; not started');
    const inp = await openNewChat();
    CONFIG.setInput(inp, q.prompt);
    await pause(CONFIG.stepMs);
    (await sendButton()).click();
    log(`question ${q.id}: sent, ${q.prompt.length} chars`);
    const t0 = Date.now();
    let last = null;
    let changed = Date.now();
    for (;;) {
      const why = await pause(500);
      const stop = find(CONFIG.stopButton);
      if (why) {
        if (shown(stop)) { stop.click(); log(`question ${q.id}: stop clicked (${why})`); }
        throw new Error('cancelled by the bridge: ' + why);
      }
      const err = pageError();
      if (err) throw new Error('MaiGPT said: ' + err);
      if (loggedOut()) throw new Error('login expired: the MaiGPT tab went to the login page (log in again in that tab)');
      const boxes = find(CONFIG.answer, true);
      if (!boxes.length) {
        if (Date.now() - t0 > CONFIG.startMs) throw new Error(`no answer showed up in ${CONFIG.startMs / 1000} s after sending`);
        continue;
      }
      const text = CONFIG.readAnswer(boxes[boxes.length - 1]) || '';
      if (text !== last) { last = text; changed = Date.now(); chars = text.length; }
      const s = { stopShown: shown(stop), quietMs: Date.now() - changed, text, answers: boxes.length,
        doneMarks: CONFIG.doneMark == null ? 0 : find(CONFIG.doneMark, true).length };
      if (CONFIG.isDone(s, CONFIG)) return text.trim() + await askedBack(q);
    }
  }

  async function handle(q) {
    job = q;
    chars = 0;
    const t0 = Date.now();
    let res;
    let made = false;
    try {
      res = { id: q.id, text: await work(q) };
      made = true;
    } catch (e) {
      res = { id: q.id, error: e.message || String(e) };
      made = /cancelled|MaiGPT said|no answer showed/.test(res.error);
    }
    job = null;
    try { await http('POST', '/script/answer', res, 15000); } catch (e) { /* the bridge times it out */ }
    log(`question ${q.id}: ${res.text != null ? 'answered, ' + res.text.length + ' chars' : 'failed: ' + res.error} (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
    if (made && !keepChats()) await deleteChat();
  }

  async function loop() {
    log(`up in this tab; keep chats: ${keepChats() ? 'yes' : 'no'}`);
    for (;;) {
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
