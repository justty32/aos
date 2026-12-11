// gm-shim.js: test-only stand-ins for the Tampermonkey functions maigpt.user.js uses (GM_xmlhttpRequest by fetch, GM_getValue/GM_setValue by localStorage), so the fake chat page can run the script in a throwaway headless browser started with --disable-web-security.
(function () {
  'use strict';
  // ?quietdelay=ms (kept in this tab): the script's quiet notices (beat with "quiet") are held back that long, so a test can have the page change the box meanwhile
  const qq = new URLSearchParams(location.search).get('quietdelay');
  if (qq) sessionStorage.setItem('fake-quietdelay', qq);
  const qd = +sessionStorage.getItem('fake-quietdelay') || 0;
  window.GM_xmlhttpRequest = function (o) {
    if (qd && /"quiet"/.test(o.data || '')) { setTimeout(() => go(o), qd); return; }
    go(o);
  };
  function go(o) {
    const ctl = new AbortController();
    let timer = null;
    if (o.timeout) timer = setTimeout(() => { ctl.abort(); if (o.ontimeout) o.ontimeout(); }, o.timeout);
    fetch(o.url, { method: o.method, headers: o.headers, body: o.data, signal: ctl.signal })
      .then((r) => r.text().then((t) => { clearTimeout(timer); if (o.onload) o.onload({ status: r.status, responseText: t }); }))
      .catch(() => { clearTimeout(timer); if (!ctl.signal.aborted && o.onerror) o.onerror({}); });
  }
  window.GM_getValue = function (k, d) {
    const v = localStorage.getItem('gm:' + k);
    return v == null ? d : JSON.parse(v);
  };
  window.GM_setValue = function (k, v) { localStorage.setItem('gm:' + k, JSON.stringify(v)); };
}());
