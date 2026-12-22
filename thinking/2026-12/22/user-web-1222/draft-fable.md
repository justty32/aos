fable's round-1 draft for user-web-1222: answers to Q1-Q5 on the web page proc under `user`, and where the frame is wrong.

# draft-fable

## Where the frame is wrong

- **(4) shows queued items through `ls`.** He would read items attention still records as not shown, so the budget, `seen` and the butler's view of what he saw go wrong. See Q2.
- **Item text is written by agents, and the page can answer.** Every item field goes into the page as text, never as HTML. `detail` is shown as a path; the proc serves no files.
- **An answered ask may be answered again, as a correction.** A double click or a stale page would send one unmeant. See Q5.
- **Missing: the README's "read-only first".** Add conf `"actions": false`: only `ls` and `get`, no `next`, no POST, until he has compared with `aos-me`.
- **Missing: who starts it.** It must come up with U, not by a hand command. I did not check how U lists its procs.

## Q1 Name and place

Agree with proto9 and `lib/agent/attention/`. One word, `meweb`, for source folder, proc name and domain. `meweb status` prints the url.

## Q2 `ls` or `next`

Both, split by who acts:
- The 10 s poll calls only `ls -j`: asks already `shown` or `proxied` in full, queued items as counts only.
- A button "next batch" calls `next --via web -j`. Nothing is marked by a timer or a hidden tab.
- A note ends when shown, so a reload would lose it. The proc keeps the last batch in memory and serves it until the next is taken.

## Q3 Token

No token. A Windows process under his login can run `wsl.exe` and reach U anyway (my reasoning, not tested), so a token would only stop other accounts on the PC. (3) is enough if: no GET changes anything; the Host match is exact; a POST with a foreign `Origin` is refused.

## Q4 `leave`, `--recommended`, `--all`

- `leave HH:MM | clear`, with the current value shown: yes. No butler: no control.
- `--recommended`: yes, one button per ask.
- `--all`: not the server-side word. The page lists the asks it would answer, he confirms, and it sends `--recommended` with those ids, so what he saw is what is answered.
- `mail send` and pass-through to `agent`: out.
- afk and back are buttons only. The page never infers presence from being open.

## Q5 Failure cases

- **Tree down.** The proc is gone too, so the browser must notice: a failed fetch shows the banner and disables the buttons.
- **Proc up, U not answering.** `req_capture` with a 5 s timeout; reply 502 with aos's own text; a different banner.
- **Port taken.** Exit with a clear line. No fall-back to a free port: the bookmark would point elsewhere.
- **Two pages, or page and terminal.** The page holds no state; each poll rebuilds it.
- **Already answered.** The POST carries the state the page saw. The proc does `get` first; if the ask is answered or ended, it replies 409 with the earlier answer, and the page asks "send as a correction?". Not atomic.
- **Tests to add:** wrong Host, 409, port taken, `actions: false`.
