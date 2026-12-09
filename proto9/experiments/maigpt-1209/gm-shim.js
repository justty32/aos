// gm-shim.js: test-only stand-ins for the Tampermonkey functions maigpt.user.js uses (GM_xmlhttpRequest by fetch, GM_getValue/GM_setValue by localStorage), so the fake chat page can run the script in a throwaway headless browser started with --disable-web-security.
(function () {
  'use strict';
  window.GM_xmlhttpRequest = function (o) {
    const ctl = new AbortController();
    let timer = null;
    if (o.timeout) timer = setTimeout(() => { ctl.abort(); if (o.ontimeout) o.ontimeout(); }, o.timeout);
    fetch(o.url, { method: o.method, headers: o.headers, body: o.data, signal: ctl.signal })
      .then((r) => r.text().then((t) => { clearTimeout(timer); if (o.onload) o.onload({ status: r.status, responseText: t }); }))
      .catch(() => { clearTimeout(timer); if (!ctl.signal.aborted && o.onerror) o.onerror({}); });
  };
  window.GM_getValue = function (k, d) {
    const v = localStorage.getItem('gm:' + k);
    return v == null ? d : JSON.parse(v);
  };
  window.GM_setValue = function (k, v) { localStorage.setItem('gm:' + k, JSON.stringify(v)); };
  window.GM_registerMenuCommand = function () {};
  // ?keep=0 / ?keep=1 sets the "keep chats" value the way the Tampermonkey menu would
  const keep = new URLSearchParams(location.search).get('keep');
  if (keep != null) window.GM_setValue('keepChats', keep === '1');
}());
