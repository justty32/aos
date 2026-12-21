寄給 comp-wsl 的信（n=283）中「The change (0.3.13)」那段的原文：要改的 CONFIG、helper、sendJob 與回答迴圈。

← [02-letter.md](02-letter.md)

## The change (0.3.13)

1. `@version 0.3.13`.

2. CONFIG, next to `errorBox`:
```js
    // 0.3.13 (12-21: the real page showed 「請求出錯，請稍後重試。」 after a send and no question came; the script said
    // "too long?"): the page's own notices (antd toasts; how long they stay is not measured). A new one after the send
    // click is the page's word on the send; noticeOk are notices about other things (DOM 12-09: rm, pin, rename)
    notice: '.ant-message-notice, .ant-notification-notice',
    noticeOk: ['刪除成功', '已釘選', '已取消釘選', '儲存成功'],
    noticeErr: '.ant-message-error, .ant-notification-notice-icon-error, .anticon-close-circle',
    refusedMs: 2000,                    // after an error notice, wait this long (plus the slow time) for the question anyway
```

3. Helpers near `pageError()`. A notice counts as new if its element was not there at the send click, or its text changed since (antd may update a keyed notice in place):
```js
  let noticesBefore = new Map();        // element -> its text at the send click
  const noticeLogged = new Map();       // element -> the text last logged
  const noticeText = (n) => (n.innerText || '').trim();
  function markNotices() { noticesBefore = new Map(find(CONFIG.notice, true).map((n) => [n, noticeText(n)])); }
  // the new notices since markNotices(), each logged once per text with its classes (the error toast's shape is not known
  // yet); returns one not in noticeOk, an error one first: { text, err } (err: an error class or an error word); else null
  function newNotice() {
    let plain = null;
    for (const n of find(CONFIG.notice, true)) {
      const text = noticeText(n);
      if (!shown(n) || noticesBefore.get(n) === text) continue;
      if (noticeLogged.get(n) !== text) {
        noticeLogged.set(n, text);
        const cls = [n, ...n.querySelectorAll('[class]')].slice(0, 6).map((e) => e.getAttribute('class') || '').join(' | ');
        log(`page notice: ${JSON.stringify(text.slice(0, 200))} classes: ${cls.slice(0, 300)}`);
      }
      if (!text || (CONFIG.noticeOk || []).some((ok) => text.includes(ok))) continue;
      const err = !!(CONFIG.noticeErr && n.querySelector(CONFIG.noticeErr)) || /錯|失敗|重試|無法|頻繁|稍後/.test(text);
      if (err) return { text: text.slice(0, 500), err };
      plain = plain || { text: text.slice(0, 500), err };
    }
    return plain;
  }
```
(`getAttribute('class')`, not `className`: an SVG icon's className is an object.)

4. sendJob, around the send click and the "did not take" wait (lines ~825-834) — replace the wait and the throw:
```js
    markNotices();
    await step('send click', ...);                       // as now
    job.sent = true; job.phase = 'sent'; log(...);       // as now
    const t0 = Date.now();
    let said = null, saidAt = 0;
    const took = await waitFor(() => {
      if (find(CONFIG.question, true).length > asked) return 'asked';
      if (!said || !said.err) { const n = newNotice(); if (n && (!said || n.err)) { said = n; saidAt = Date.now(); } }
      // only an error notice ends the wait early, and only after refusedMs plus the slow time (a big message freezes the
      // page; it may still show the question late); a plain notice never does
      return said && said.err && Date.now() - saidAt >= CONFIG.refusedMs + slow ? 'refused' : null;
    }, CONFIG.sentMs + slow);
    if (took !== 'asked') {
      const pe = pageError();
      const inp = inputBox();
      if (inp && CONFIG.inputText(inp)) { try { CONFIG.setInput(inp, ''); } catch (e) { /* leave it */ } }
      if (said && said.err) throw fail('notsent', `the page refused the message: MaiGPT said: ${said.text} ` +
        `(no new question showed up after sending ${prompt.length} chars; not sent)`);
      throw fail('notsent', `the page did not take the message: no new question showed up within ` +
        `${Math.round((CONFIG.sentMs + slow) / 1000)} s after sending (${prompt.length} chars; ` +
        (said ? `the page showed: ${said.text}` : 'the page showed no notice') + ')' + (pe ? '; MaiGPT said: ' + pe : ''));
    }
```
The words "too long for the page?" go away (no length limit below 300000 is known). If the error notice comes and the question still shows within that time, the send goes on as taken (the answer loop below decides).

5. The answer loop (line ~851): a notice there is only logged and remembered, never a failure by itself (a wide error word could fail a good answer, and the answer would keep running with the stop button shown). Keep the last error notice's text and add it to the failures that happen anyway (no answer in startMs, ended without its finished mark, the script's own timeout):
```js
      const n = newNotice();                 // logs it
      if (n && n.err) lastNotice = n.text;   // let lastNotice = null; before the loop
      const err = pageError();               // as now (errorBox, still null)
      if (err) throw new Error('MaiGPT said: ' + err);
```
and in those three `throw new Error(...)` messages append `+ (lastNotice ? '; MaiGPT said: ' + lastNotice : '')`.

6. README: the `errorBox` line (README:81) and the unverified list (README:149, P7): the page's notices are now watched after the send; 「請求出錯，請稍後重試。」 seen 12-21 on the real page (classes not known; the script logs them to W's log as `page notice:`).

No pacing in the script: whether W should slow down or retry after such a refusal is for the user to decide (aos side).

