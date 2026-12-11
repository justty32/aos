// fake-env.js: the first script in fake-chat.html's <head> (a plain parser-blocking <script src>), so it runs before the page's own code and before the userscript. Order on the fake page: 1) this file plays the browser (hidden=1: a tab nobody can see), 2) with ?inject=1 it writes in gm-shim.js and maigpt.test.user.js, which then run as at @run-at document-start, 3) the page's own code (fake-chat-side.js, fake-chat.js). ?late=1 (kept in this tab) puts the userscript in at the end of <body> instead (fake-chat.js does that), for a script that comes after the page.
'use strict';
(function () {
  const P = new URLSearchParams(location.search);
  // hidden=1 (kept in this tab over reloads): a tab nobody can see (in the background, its window minimised), as Chrome
  // has it: visibilityState hidden, no focus, and requestAnimationFrame callbacks never run (the page's frame() looks
  // requestAnimationFrame up each time, so a script may put its own in front); 新對話's swap waits for frames there
  if (P.get('hidden')) sessionStorage.setItem('fake-hidden', '1');
  const hidden = sessionStorage.getItem('fake-hidden') === '1';
  if (hidden) {
    Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true });
    Object.defineProperty(document, 'hidden', { get: () => true, configurable: true });
    document.hasFocus = () => false;
    let n = 0;
    window.requestAnimationFrame = () => ++n;   // asked for, never run
    window.cancelAnimationFrame = () => {};
  }
  window.__fakeHidden = hidden;
  // net=1 (kept in this tab): the answer is written as network events would time it (by a Worker), not by the page's own
  // timers, which Chrome slows to once a minute in a tab hidden over 5 minutes (for a long hidden test in a real tab)
  if (P.get('net')) sessionStorage.setItem('fake-net', '1');
  window.__fakeNet = null;
  if (sessionStorage.getItem('fake-net') === '1') {
    const w = new Worker(URL.createObjectURL(new Blob(['const t = {}; onmessage = (e) => { const d = e.data; if (d.stop) { clearInterval(t[d.id]); delete t[d.id]; } else t[d.id] = (d.every ? setInterval : setTimeout)(() => postMessage(d.id), d.ms); };'])));
    const cbs = new Map(); let n = 0;
    w.onmessage = (e) => { const c = cbs.get(e.data); if (c) { if (!c.every) cbs.delete(e.data); c.f(); } };
    const add = (f, ms, every) => { const id = ++n; cbs.set(id, { f, every }); w.postMessage({ id, ms, every }); return id; };
    window.__fakeNet = { timeout: (f, ms) => add(f, ms, false), interval: (f, ms) => add(f, ms, true), clear(id) { cbs.delete(id); w.postMessage({ id, stop: true }); } };
  }
  // stoplinger=ms (kept in this tab): after a stop the stop button stays that long before the send button is back (the real page, 12-11)
  if (P.get('stoplinger')) sessionStorage.setItem('fake-stoplinger', P.get('stoplinger'));
  window.__fakeLinger = +sessionStorage.getItem('fake-stoplinger') || 0;
  // late=1 (kept in this tab): the userscript comes after the page's own code, not before it
  if (P.get('late')) sessionStorage.setItem('fake-late', '1');
  window.__fakeLate = sessionStorage.getItem('fake-late') === '1';
  // inject=1 (kept in this tab): load gm-shim.js and maigpt.test.user.js
  if (P.get('inject') === '1') sessionStorage.setItem('fake-inject', '1');
  window.__fakeInject = sessionStorage.getItem('fake-inject') === '1';
  if (window.__fakeInject && !window.__fakeLate) {
    document.write('<script src="gm-shim.js"><\/script><script src="maigpt.test.user.js"><\/script>');
  }
}());
