  // fake-config.js: the CONFIG block of maigpt.user.js filled in for fake-chat.html (test.sh puts it in place of the block between the CONFIG markers); also an example of a filled-in block.
  const CONFIG = {
    bridge: 'http://127.0.0.1:BRIDGE-PORT',
    token: '1',
    tabMarker: '#aos',
    keepChats: true,

    input: '#q',
    sendButton: '#go[data-state="send"]',
    stopButton: '#go[data-state="stop"]',
    answer: '#msgs .msg.bot .body',
    newChat: [{ text: '新對話' }],
    deleteChat: DELETE-STEPS,
    loginMark: '#login',
    errorBox: '#msgs .err',
    doneMark: '#msgs .msg.bot .tools',
    choicePanel: '#ask',
    choiceSkip: [{ text: '略過' }],

    quietMs: 1500,
    startMs: 10000,
    readyMs: 5000,
    stepMs: 100,

    setInput(el, text) {
      el.focus();
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, text);
      el.dispatchEvent(new Event('input', { bubbles: true }));
    },
    inputText(el) { return el.value; },
    readAnswer(el) { return el.innerText; },
    readChoice(el) { return el.querySelector('.q').innerText + '\n' + Array.from(el.querySelectorAll('.opt')).map((o) => '- ' + o.innerText).join('\n'); },
    isDone(s, cfg) {
      if (s.stopShown || !s.text.trim()) return false;
      if (cfg.doneMark != null && s.doneMarks >= s.answers) return s.quietMs >= 300;
      return s.quietMs >= cfg.quietMs;
    },
  };
