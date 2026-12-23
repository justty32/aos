Fact pack for me-hu-1223, stage 1: what `me` and `hu` do today, what the user said about them, earlier threads and present use, for the three designers; facts only, no design.

# Pack

← [README](README.md)

Paths are under `proto9/` unless they start with `thinking/`. AT = `lib/agent/attention`. All from reading code and files on 12-23; nothing was run. "Inferred" is marked.

## a. The two commands

`me` = `AT/me` (python, installed as `bin/aos-me`). `hu` = `lib/llm/hu` (sh, not in `bin/`). Both act on ONE node: `me` on `$AOS_AGENT_SELF` or `-x <root>`; `hu` on `$X` or `-x <root>`. His `~/.zshrc` makes both short: a function `me`, and an alias `hu` that sets `X=$AOS_AGENT_SELF`, so in his shell both already point at the same node, `kernel/procs/user`, with no X typed.

| Word | Does | Exit, output | In the other? |
|---|---|---|---|
| `me ls [--more]`, `me ls <id>` | `attention next --via terminal` (marks shown), `attention get` | call's; words from the node's standard (may be Chinese) | partly: `hu wait` |
| `me ls`, node without attention | says so, lists only the butler's notes | mail's | parked rounds not shown |
| `me answer <id> <words or stdin>`, `--recommended`, `--all` | `attention answer`; id = queue item (`u2`) | call's | **yes**: `hu answer`, by message id (`m1`) |
| `me drop <id> [why]` | `attention drop` | call's | **yes**, parked rounds only: `hu cancel` |
| `me later <id>` | `attention later` | call's | no |
| `me afk/back/bak [note]` | writes `<node>/user-state.json` | 0; standard's words | **yes, same file and module** (`lib/llm/userstate.py`) |
| `me mail send` | `agent mail send` with the confirm text around his words | send's | no |
| `me leave` | the butler's `leave_set` | 1 without a butler | no |
| `me <anything else>` | `aos req <node> agent ...` | agent's | covers `ctl retry`, `ctl cancel`, `llm set` |
| `hu wait` | parked rounds as raw JSON, then new mail; takes stale desk entries off | mail's; English | partly: `me ls` |
| `hu answer <id> <text>` | writes `human-desk/answer/<key>`, `agent ctl retry` | 1 not on desk; else retry's | **yes** |
| `hu cancel <id>` | `agent ctl cancel`, desk entry to `done/` | cancel's | **yes**: `me drop` |
| `hu mode ack\|park` | `agent llm set .../human-llm --mode` | set's | only through `me llm set <path> --mode` |
| `hu afk/back/bak` | same as `me`, takes `--by`, checks the folder | 0/1/2; English | **yes** |

**A parked round** (`lib/llm/human-llm`, `spec/llm/impl.md:59-65`): somebody asks a node whose llm is `human-llm --mode park`; it writes `human-desk/pending/<ids>.json`, exits 3, the agent parks the round. An answer file plus `ctl retry` runs it again and the asker's `listen` gets the words. Mode `ack` (what the shipped `src/human` uses) answers a fixed line at once: no desk, nothing parked.

**The bridge** (`AT/attention_fwd.py`): with attention on the node, letters and parked rounds are both turned into queue items (`mail` :164, `talk` :193). `me answer` on a round writes the same desk file and calls the same retry (`AT/attention_host.py:66-73`). A round answered by `hu` closes its item at the next sweep, `via: hu` (:274-277). So with attention carried, `me` already covers everything `hu` does except `mode` and seeing raw rounds; without attention, only `hu` can show or answer a round.

**Found while reading** (code read; how often the timing ones happen is unknown):
1. `me answer` and `me drop` report success when a round's delivery failed: attention's line says `(not done: why)`, `me` replaces it and exits 0 (`AT/me:72-75`, `drop` in `main`).
2. A round dropped with `hu cancel` is recorded in the queue as `answered`.
3. `me drop` cancels only the first message of a round of several, and leaves the desk entry until the next `hu wait`.
4. `hu cancel` on one message of several takes the whole desk entry away.
5. `hu answer`/`cancel` on a node with no `human-desk/pending` exit 1 with no message.
6. A round being retried is no longer `parked`, so `hu wait` at that moment files it as cancelled.
7. Both answering the same round: last file written before the rerun wins; the later one's retry fails (`me` hides that).
8. `human-llm --desk <dir>` is invisible to both.
9. Rounds parked before attention was added never enter the queue (inferred).
10. An answer to a letter gets the confirm text around it; an answer to a round does not (`AT/attention_user.py:101-110`).

**AI-facing calls underneath**: `attention next|get|ls|answer|drop|later|status|listen`, `agent status`, `agent ctl retry|cancel`, `agent llm set`. Without attention there is no call to list parked rounds with their text or to answer one with words: only the desk files.

Tests: `test/misc/p-human.sh` (hu mode, answer), `p-attention.sh`, `p-meweb.sh`; none runs `me`.

## b. What he said

Numbers: `thinking/quotes/aos-原話/` (125 is in `thinking/quotes/user-advice/`). **Nothing on merging `me` and `hu` before today; `hu` is in no numbered quote.**

- 125 「使用者專區那個我覺得好，就是把人類當llm，這樣之後有需要，可以無縫銜接讓AI做使用者這套。後續有空再來做相關接口」; 303 a thing with the agent interface, run inside by a human; 305 「就說這是使用者信箱」; 307 「人也是agent！」
- 585 making him choose costs his attention; 748 most agents go through a kernel first; 755 attention described under `spec/user/`; 770 the user as a special function.
- 724 (12-19) 「目前我們就是讓user僞裝成agent，等以後真的有需求了，再來做真正的user界面」.
- Names, 12-17: 「hu也是，直接alias就好。…或許應該換成我執行某個東西…也就是我自己本身就是agent...其實這就做個包裝就好」 (`thinking/2026-12/17/newcomer-user-1217/11-小實驗結果.md`). Offered `me`, `my`, or changing `hu` with no new name, he chose `me` (same file, line 75).
- 「我可以用me afk, me bak來設定」, and here/away became afk/back (`17/user-attention-1217/18-裁決.md`); 「3.me ls。」 (`17/user-butler-1217/11-裁決.md`). `me answer` was a recommendation, not his word.
- 12-18: things in `bin/` 「最好都加上aos-開頭」 (commit 38abfa712).
- 「我在user中看的東西必須是中文」 (`17/user-attention-1217/19`): ruled that `me` is his layer, while `hu wait` and `aos req` print what AI also sees, in English.
- `wf/workflows/common/user.md`: 「新的函數介面先為 AI 設計」, a person's layer goes on top.

## c. Earlier threads

- `hu` is from 12-09 (the person as an agent, 303-307), before attention existed. `me` began 12-17 as a one-line shell function, then became attention's front.
- `17/user-attention-1217/09-舊路怎麼搬.md:27,55-59` (planner's text, passed with 「剩下都按照推薦」): `hu wait`/`hu answer` keep working, 「你習慣哪個用哪個」.
- `22/user-web-1222`: meweb does what `aos-me` does. `23/direction-1223`: a user as a function, attention as a cost; no command discussed.
- Open for him: his Chinese standard file is not installed; meweb's read-only-first and name; does the user line move to Windows.

## d. Use today (live tree read only; this machine)

- His node: llm `human-llm --mode park`, attention with shipped defaults (English), no `human-desk/`: nothing was ever parked there (inferred). Three queue items in all, none answered. Most questions reach him on a window's screen instead.
- zsh history: `me` 35 lines (ls 10, drop 3, afk 2, back 2, answer 1...); `hu` 8 (7 bare, one `hu ls`, which does not exist). In a 12-17 trial he did type `hu wait` and `hu answer`.
- Two other nodes run `human-llm`, both in `ack` mode, no desk.
- meweb runs, actions off (view only); it uses attention calls and `userstate`, never `me` or `hu`. Telegram (`aos-private/tg`) goes through the mailbox and the butler, uses neither, not running now. The butler runs neither, but its texts teach `me mail` and `me leave`.
- Docs teaching `hu`: `spec/llm/impl.md`, `lib/llm/README.md`, its own header. `me`: `spec/agent/attention/impl.md:41-54`, the standard files, the butler's words.
