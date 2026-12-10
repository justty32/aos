  // fake-config.js: what test.sh lays over maigpt.user.js's CONFIG for fake-chat.html (put right after the CONFIG block) -- the page selectors and chatUrl stay the real ones, since the fake page copies the real page's structure; only the webchat proc's port, quicker timings, and the two boxes not seen on the real page yet (error line, ask-back panel). TEST-OVERRIDES is filled per test browser.
  Object.assign(CONFIG, {
    webchat: 'http://127.0.0.1:WEBCHAT-PORT',
    startMs: 6000,
    endMs: 3000,
    readyMs: 5000,
    openedMs: 4000,
    stepMs: 100,
    offPage(loc) { return new URLSearchParams(loc.search).get('view') === 'chats'; },   // the fake's all-chats view
    homeUrl(loc) { return loc.origin + loc.pathname; },
    errorBox: '#msgs .fake-error',
    choicePanel: '#ask',
    readChoice(el) { return el.querySelector('.q').innerText + '\n' + Array.from(el.querySelectorAll('.opt')).map((o) => '- ' + o.innerText).join('\n'); },
  }, TEST-OVERRIDES);
