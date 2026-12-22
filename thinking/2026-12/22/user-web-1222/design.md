Build spec of line user-web-1222: the meweb proc (a page for what aos-me does) and attention answer --once, as converged by fable, astra and the lead.

# meweb: design (converged 12-22)

Sources: brief.md (frame), draft-fable.md, astra's draft (scratch, quoted in the README). argon not asked (fable and
astra agreed). Everything here is English for agents; the user-facing summary is README.md.

## 1. attention answer --once (attention change, small)

- `U attention answer --once [--via W] <id> <words>` and `answer --once --recommended <id>...`: when any named ask is
  `answered` or `proxied`, exit 1, write `attention answer --once: <ids> already answered (attention get <id> shows
  the answer); nothing answered`, change nothing. Checked under attention's lock (all calls run under it), so it is
  atomic. Without --once, nothing changes (a second answer is still a correction, main-user.md "answer").
- `--once` with `--all` is allowed and changes nothing (--all takes only shown asks).
- Files: lib/agent/attention/attention_user.py (answer), attention_help.py (the answer row), spec/agent/attention/
  main-user.md ("answer" section: one bullet), install/handbook/attention.md (one line).

## 2. The meweb proc

- Name: `meweb` for the source folder (proto9/src/meweb/), the program (proto9/lib/agent/attention/meweb), the
  proc name given at exec and the domain word.
- Started under the human node U: `aos req U kernel exec --name meweb $AOS_HOME/src/meweb`. U = $AOS_KERNEL (the
  kernel over the proc). The kernel wakes it again when U's kernel restarts; stopping it = `aos req U kernel kill meweb`
  (or `ctl stop`). Going back to aos-me only = stop it; nothing else to undo.
- Base: proclib.Proc, DOMAIN = 'meweb' (own calls ctl stop, state, status, log, help come from proclib).
- Domain calls: `meweb status` -> lines `url http://127.0.0.1:<port>/`, `node <U>`, `actions on|off`.
  `meweb actions on|off` -> writes W/meweb/actions ("on"/"off"); missing = on. Read on every POST (no restart).
- Port: S/meweb/conf.json {"port": 7311}; env AOS_MEWEB_PORT overrides (tests give 0 = any free one). The port
  in use is written to W/meweb/port. Port taken: exit 1 with one line `meweb: port <p> is taken`; never fall back.
- Bind 127.0.0.1 only (WSL mirrored networking: the Windows browser opens http://127.0.0.1:7311/).
  ThreadingHTTPServer, daemon threads, at most 16 connections (pattern of lib/webchat/wcpage.py, not its code).

### HTTP

Every request: Host must be exactly `127.0.0.1:<port>` or `localhost:<port>`, else 403. Every reply:
`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'self';
frame-ancestors 'none'` (so no inline script or style: they are served as files). No CORS headers ever.

- `GET /` the page (text/html), `GET /app.js`, `GET /app.css`. Unknown path: 404.
- `GET /api/view` -> JSON, changes nothing:
  `{"node": U, "actions": bool, "user_state": {state, since, note}, "leave": "<leave_set's line>" | null,
  "butler": bool, "open": [items], "queued": {"asks": n, "notes": n}, "batch": <last next reply> | null}`.
  `open` = items of `attention ls -j` whose type is ask and state shown or proxied, in full. Queued items only as
  counts. `batch` = the reply of the last POST /api/next, kept in memory until the next one (a shown note ends at
  once, so a reload must not lose it). `leave`: leave_set with no word, run as aos-me runs it (butler_of), or null.
- POST (all of them): header `X-Aos-Me: 1` required; `Origin`, when sent, must be `http://<the Host>`; body JSON,
  at most 64 KB; actions off -> 403 {"error": "read-only"}. Reply JSON `{"ok": true, "out": "<aos text>"}` or
  `{"ok": false, "error": "...", "out": "..."}`.
  - `/api/next` {"more": bool} -> `attention next --via web -j [--more]`; reply also has "batch".
  - `/api/answer` {"id", "text", "correct": bool} -> `attention answer --via web [--once unless correct] <id>`, text
    on stdin. rc 1 and `get -j <id>` says answered or proxied -> 409 {"error": "answered", "item": <the item>}.
  - `/api/recommended` {"ids": [...]} -> `attention answer --via web --once --recommended <ids>`. Never --all.
  - `/api/later` {"id"} -> `attention later <id>`; `/api/drop` {"id", "why"} -> `attention drop <id> [why]`.
  - `/api/state` {"state": "afk"|"back", "note"} -> userstate.write(U, state, note) (by "user", as aos-me).
  - `/api/leave` {"time": "HH:MM"|"clear"} -> leave_set as aos-me; no butler -> 400.
- aos calls: aos_lib.req_capture(U, argv, data, timeout=10). U not answering (timeout, no socket) -> 502
  {"error": "node not answering", "out": ...}. Other nonzero rc -> 400 with aos's text.

### The page

- One page, no outside assets. Every item field is put in with textContent, never as HTML. `detail` shown as text.
- Polls /api/view every 10 s. Fetch fails -> red banner "meweb is not running (the aos tree may be down)", buttons
  disabled. 502 -> another banner "the node is not answering". Shows the time of the last good refresh.
- Top: afk/back buttons with a note field and the current state; leave time field (hidden when no butler).
- Open asks: title, text, options as buttons (send the key), a free answer box, recommend shown with a
  "use recommended" button, later, drop (asks why). 409 -> show the earlier answer and ask "send as a correction?";
  yes resends with correct=true. Typed text is kept when a send fails; nothing is retried by itself.
- "Next batch" button (POST /api/next) with the counts of what waits; the last batch shown until the next.
- "Accept recommended" lists the asks it would answer (shown, with recommend, no marks) and sends their ids.
- Read-only (actions off): no buttons, a line saying so.

## 3. Tests (necessary only)

proto9/test/misc/p-meweb.sh (runs inside audit-misc): boot a scratch root R, fsm-text agent on the fake llm with
`ext add kernel` and `ext add attention` (as test/fit/tree-agentext-attention.sh), queue one ask with a recommend
and one note, exec meweb under it with AOS_MEWEB_PORT=0, then curl: wrong Host 403; POST without X-Aos-Me 403;
GET / 200; /api/view counts; /api/next shows the ask; /api/answer 200 then again 409; correct=true 200;
/api/state afk -> user-state.json afk; actions off -> POST 403; port taken -> exit 1 line. And one case for
`attention answer --once` itself. Shut the root down at exit.
