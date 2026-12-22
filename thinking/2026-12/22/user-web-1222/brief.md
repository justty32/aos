Design brief for line user-web-1222: a web page proc under the human node `user` that does what `aos-me` does.

# Brief (moderator: opus lead of user-web-1222)

The user chose (12-22, W1): keep the user line (user, butler, translator, attention) in WSL; add a page served from WSL
and used from the Windows browser. It does what `aos-me` does and writes the same state. Cut-over = the day he uses the
page; going back = stopping the page proc. Background: thinking/2026-12/22/user-to-win-1222/README.md.

## Facts (gathered, read-only)

- `aos-me` = proto9/lib/agent/attention/me (153 lines). Root U = $AOS_AGENT_SELF or `-x <root>`.
  - `ls [--more]` -> `aos req U attention next --via terminal -j [--more]` (marks the batch shown), rendered by attention_show.
  - `ls <id>` -> `attention get -j <id>` (no change).
  - `answer <id> <words>` | `answer --recommended <id>...` | `answer --all` -> `attention answer --via terminal ...`.
  - `later <id>` -> `attention later <id>`; `drop <id> [why]` -> `attention drop`.
  - `afk|back [note]` -> lib/llm/userstate.py write(U, state, note) -> U/user-state.json (no aos req).
  - `leave [HH:MM|clear]` -> lib/agent/butler/leave_set with AOS_AGENT_SELF=<butler> (butler from U/attention/conf.json).
- attention (spec/agent/attention/main-user.md, lib/agent/attention/attention_user.py): items are U/attention/items/<id>.json,
  state queued|shown|proxied|answered|dropped|expired. `next --via <way>` is required to mark shown ("terminal", "window",
  or any word). `ls -j` / `get -j` only look. `answer` delivers the reply mail itself (attention_user.deliver).
  `-j` of next: {waiting:{asks,notes,high}, items:[view...], low:[ids], missed:n, seen:[ids]}; doc has title, text,
  options[{key,text,then}], recommend, why, steps, figures, detail.
- Procs under U: `aos req U kernel exec --name N S` (S = source folder with .exec); the proc gets AOS_PROC_SELF and
  AOS_KERNEL=U. Generic non-agent proc base: proto9/lib/proc/proclib.py (Proc: X/.sock, ctl stop/state/log, SIGTERM).
- Web pattern to copy (not reuse): proto9/lib/webchat/wcpage.py: ThreadingHTTPServer on 127.0.0.1, port from conf
  (0 = free, written to W/webchat/port), Host header check, X-Aos-Bridge token, 32-connection cap, daemon threads.
- Python request API: aos_lib.req_capture(root, argv, data=b'', timeout=None) -> (rc, text).
- This machine's WSL is networkingMode=mirrored: a 127.0.0.1 bind in WSL is reachable from the Windows browser as
  http://127.0.0.1:<port>. Ports already in use on loopback: 1883, 4000, a few ephemeral.
- Not in scope: Telegram (W2), login autostart (W3, comp-wsl's).

## Moderator's starting frame (attack it)

1. Code in proto9 (generic: any human node with attention can have it), not aos-private. Source folder
   proto9/src/me-web/ (.exec -> lib program, me-web/conf.json with port), program in proto9/lib/agent/attention/
   (beside `me`, importing userstate, attention_std). One proc, proclib.Proc, DOMAIN "meweb" (own calls: ctl stop,
   state, log, plus `meweb status` = url).
2. Bind 127.0.0.1 only, fixed default port (e.g. 7311) so the bookmark stays the same; port 0 allowed in conf.
3. Auth: none beyond loopback. Guard against other web pages in the same browser: Host must be 127.0.0.1:<port> or
   localhost:<port>; every POST must carry a custom header (X-Aos-Me: 1) so a cross-site form cannot post; no CORS.
4. Same state as aos-me by calling the same verbs, not by touching files: list with `attention ls -j` (states
   queued/shown, no side effect), a "take next batch" action = `attention next --via web -j`; answer/later/drop =
   `attention answer --via web` etc.; afk/back via userstate.write (same as aos-me); leave HH:MM via leave_set.
5. The page: one self-contained HTML (no external assets), polls every ~10 s; when the server is gone, a clear
   "not connected" banner (the README warns the page can look alive while the tree is dead).
6. Tests: one harness, scratch tree with a human node + attention, start the proc, drive with curl.

## Questions for you

Q1 Where and what name (proc/src name, domain word). Q2 Show via `ls` (no mark) or `next` (marks shown and counts
in the attention budget, like aos-me ls). Q3 Is (3) enough, or a token is needed? Q4 Include leave HH:MM and
answer --recommended / --all? Q5 Anything in (1)-(6) wrong or missing (failure cases: tree down, U restarted,
two pages open, answer to an item already answered by aos-me).

Write your draft (English, under 3 KB) to thinking/2026-12/22/user-web-1222/draft-<yourname>.md.
