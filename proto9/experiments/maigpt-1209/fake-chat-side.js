// fake-chat-side.js: the side list, 新對話, the all-chats view and the delete menu of fake-chat.html (see its first comment); loaded before fake-chat.js, which has the state and the rest.
'use strict';
function paintSide() {
  // the side list: only chats that have started; redrawn every time (items are new elements after each paint)
  const r = $('#maigpt-recent-section');
  r.innerHTML = '';
  for (const c of DB.convs) {
    const d = el('<div class="conversation-item group"><span class="truncate"></span><span class="w-0 pointer-events-none group-hover:w-auto"><button type="button" aria-label="更多操作" class="ant-dropdown-trigger">⋯</button></span></div>');
    if (c === S.cur && !c.unmarked) d.classList.add('bg-gray-200/60');
    d.querySelector('.truncate').textContent = c.title;
    if (!c.unmarked) d.dataset.id = c.id;      // UNMARKED: nothing in the item says which chat it is
    d.onclick = (ev) => { if (!ev.target.closest('button')) selectConv(c); };
    d.querySelector('button').onclick = () => openMenu(c);
    r.appendChild(d);
  }
}

document.querySelector('#side > button').addEventListener('click', () => {   // 新對話 (the side list's)
  if (S.busy) return;
  leaveChats();
  S.cur = { id: newId(), title: null, msgs: [] };      // in the side list only from its first message
  const id = S.cur.id;                  // the address: at once (0.4 s with staybox, as measured 12-10); the #aos is gone
  newAddress(id, LIM.staybox || LIM.raf ? 400 : 0);
  S.draft = '';
  if (LIM.raf) {                        // hidden=1 or raf=1: the old box (dead at once) and the messages go, then the new box comes, each a frame later
    const o = $('#box'); if (o) o.dead = true;
    frame(() => {
      msgs.innerHTML = ''; const a = $('.ask-tray'); if (a) a.remove(); closePanels(); paint();
      dropBox(); frame(() => drawBox(600));
    });
    return;
  }
  if (!LIM.staybox) dropBox();
  setTimeout(() => {                    // the page itself clears a moment later
    msgs.innerHTML = '';
    const a = $('.ask-tray'); if (a) a.remove();
    closePanels(); paint();
  }, 300);
  drawBox(LIM.staybox ? LIM.staybox + 600 : 800);
});
// 所有對話: another view with its own 新對話 button (first in the page; on the fake it does nothing) and no input box
function showChats(onLoad) {
  if (S.busy) return;
  if (onLoad !== true) history.pushState(null, '', location.pathname + '?view=chats');
  $('#chats-view').classList.remove('hidden'); $('main').classList.add('hidden'); dropBox();
}
function leaveChats() {
  if ($('#chats-view').classList.contains('hidden')) return;
  $('#chats-view').classList.add('hidden'); $('main').classList.remove('hidden');
}
document.querySelectorAll('#side > button')[1].addEventListener('click', showChats);
function selectConv(c) {
  if (S.busy) return;
  S.cur = c; setAddress(c.id); show(c);
  paint();
}

// the side-list menu: each opening makes a new dropdown and hides the old ones (they stay in the page, hidden)
function openMenu(c) {
  for (const d of document.querySelectorAll('.ant-dropdown')) d.classList.add('ant-dropdown-hidden');
  const d = el('<div class="ant-dropdown"><ul class="ant-dropdown-menu" role="menu">' +
    '<li class="ant-dropdown-menu-item ant-dropdown-menu-item-only-child" data-menu-id="pin" role="menuitem">釘選</li>' +
    '<li class="ant-dropdown-menu-item ant-dropdown-menu-item-only-child" data-menu-id="rename" role="menuitem">重新命名</li>' +
    '<li class="ant-dropdown-menu-item ant-dropdown-menu-item-only-child" data-menu-id="delete" role="menuitem">刪除對話</li></ul></div>');
  d.querySelector('[data-menu-id="delete"]').onclick = () => { d.classList.add('ant-dropdown-hidden'); confirmDelete(c); };
  document.body.appendChild(d);
}
function confirmDelete(c) {
  const m = el('<div class="ant-modal-root"><div class="ant-modal-wrap" role="dialog"><div class="ant-modal ant-modal-confirm ant-modal-confirm-confirm" role="document"><div class="ant-modal-content"><div class="ant-modal-body">' +
    '<div class="ant-modal-confirm-body"><span class="ant-modal-confirm-title">刪除對話</span><div class="ant-modal-confirm-content">確定要刪除此對話嗎？</div></div>' +
    '<div class="ant-modal-confirm-btns"><button type="button" class="ant-btn ant-btn-default">取消</button><button type="button" class="ant-btn ant-btn-primary ant-btn-dangerous">確認</button></div>' +
    '</div></div></div></div></div>');
  m.querySelector('.ant-btn-dangerous').onclick = () => {
    m.remove();
    setTimeout(() => {                  // the real page takes 2-3 s (1.5 s here), then the side list changes and a note shows up
      if (!DB.convs.includes(c)) return;
      DB.convs = DB.convs.filter((x) => x !== c); save();
      if (S.cur === c) { S.cur = null; msgs.innerHTML = ''; setAddress(null); }
      paint();
      const n = el('<div class="ant-message"><div class="ant-message-notice"><div class="ant-message-notice-content">刪除成功</div></div></div>');
      document.body.appendChild(n); setTimeout(() => n.remove(), 3000);
    }, 1500);
  };
  m.querySelector('.ant-btn-default').onclick = () => m.remove();
  document.body.appendChild(m);
}

// a new chat's address: after ms, or idlate (fake-chat.js) later; idlate -1: never (12-11: a chat opened by the address on the
// real page had no id in its address when the answer was in)
function newAddress(id, ms) {
  if (LIM.idlate < 0) return;
  const late = (ms || 0) + LIM.idlate;
  if (!late) { setAddress(id); return; }
  NET.timeout(() => { if (S.cur && S.cur.id === id) setAddress(id); }, late);
}
