Argon's stage 3 reply on me-hu-1223: responses to Fable and Astra, positions A-K, and three rulings.

# reply-argon

## On Fable

- **Seat vs queue (`:11-16`):** Agree. Welding the desk into `attention` breaks quote 125's one-line human/AI swap; strong case against (a).
- **`lib/llm/humandesk.py` first (`:33-39,49`):** Changed my mind on the first seam. A plain module beside `human-llm` fixes findings 3-5, 7-8 without adding user verbs to core `agent`; defer `aos req` to `spec/user/`.
- **Re-parked round vanishes (`:44`, `agentctl.py:99`, `AT/attention_fwd.py:201,274-275`):** Agree (verified). Bare retry leaves `parked`, sweep marks `answered`, re-park hits `:201`, hiding it from `me ls`.
- **Delivery exit code (`:36,61`):** Addition. Checked `AT/attention_user.py:125-130,178,189-193`: it saves `answered`/`dropped` before `deliver()` and always exits `0`, fooling `meweb:279` too.
- **Routing only by `attention` carried (`:29`):** Disagree for unbridged rounds (pre-`ext add`, `:201`), which have `m*` ids only; also check `u*`/`m*` and import on `attention_open`.
- **`hu` forwarder (`:53`):** Changed my mind from "delete at once". His `.zshrc` aliases `hu` (`pack.md:11`) and 12-17 kept both (`09-舊路怎麼搬.md:27`); one cycle is safer.
- **Windows (`:48`):** Agree (`09-舊路怎麼搬.md:33` plans web), though fixing `AT/me:121,56,145` (`startswith('/')`, `spawnv`/`execv`) is cheap while editing `me`.

## On Astra

- **`parked` fired before parking (`:49`):** Agree, big catch (verified). Line fix: `fire('parked', ...)` is `proto9/lib/agent/agentround.py:177` (not `:176`), before `finish(..., park=True)` at `:178`. Move fire after parking.
- **`answered` saved before delivery (`:49`):** Agree (verified). Line fix: `AT/attention_user.py:125-130` (and `drop` `:189-191`), not `:118` (`deliver()`).
- **`agent desk` on core `agent` (`:45`):** Disagree. Only `human-llm` has a desk; any llm may exit 3 (`proto9/spec/agent/park.md:19-23`). Coupling `desk` to core `agent` drives Astra's 550-950 lines; use `humandesk.py` now, `user` ext later.
- **`me wait` (`:27,29`):** Disagree. New user word risking screening bypass (`:29`); fixing `attention_open`+`:201` + a count line in `me ls` suffices.
- **Keep `hu` forever (`:61,67`):** Disagree. Two permanent commands and `X=` defeat merging; a one-version forwarder protects habits.
- **`drop_group` (`:51`):** Agree in substance; note `drop_group` (`proto9/lib/agent/agentctl.py:35`) is internal while `ctl cancel <id>` calls `drop_one` (`:101-105`), so cancel every id in the group.
- **`userstate.py` temp file (`:53`):** Agree (verified `lib/llm/userstate.py:34` uses fixed `.tmp`).
- **No retry-correction on ended `talk` (`:47`):** Agree.

## Positions

- **A.** **(b)** (one front `aos-me`, two backends, repairs first). Main case against: two backend/id shapes and `mode` when zero rounds park today.
- **B.** Plain `lib/llm/humandesk.py` now (keeps `agent` generic); move `user-state` and desk into a small `user` ext for `spec/user/`.
- **C.** No `attention`: `me ls` shows parked rounds + all unread mail (replaces `AT/me:54-56`). With `attention`: import parked rounds on `attention_open`, show count if any stay unqueued; no `me wait`.
- **D.** No collision: `u<n>` (`AT/attention_store.py:67`) vs `m<n>` (`lib/agent/agenttalk.py:40`). Route by `attention` carried; check `u*`/`m*` for clear errors or unqueued rescue.
- **E.** One-version forwarder to `me`, then delete `lib/llm/hu`.
- **F.** Recommend `me mode ack|park` (reuses `hu`'s word, keeps `--desk`, fixes `hu:48`) if approved; else `me llm set`.
- **G.** Both `AT/attention_user.py:125-130,178,189-193` and `AT/me:72-75,130-132` (and `meweb:279`). Commit only after delivery succeeds (else exit 1) and show the failure reason.
- **H.** Keep unwrapped. `human-llm` fills the generic llm slot (quote 125); confirm text is for mailbox authorization (`main-user.md:49`).
- **I.** Poll a second parked node via `-x`/`me2` until one exists, then forward into `user`'s `attention` (quote 585). Keep `afk` per node.
- **J.** Repairs first (~150-200 lines, no ruling): `agentround.py:177-178`, `attention_user.py`+`AT/me` delivery, `humandesk.py` (multi-id cancel, atomic claim, sweep/re-park, `--desk`, `hu:19`), `userstate.py:34` tmp, `me` `--by`/Windows. Merge second (~130-180): `me` fallback, `mode`, `hu` forwarder, docs/tests. Argon/Fable (~320-350) use a module; Astra (550-950) adds core `agent desk`, `me wait`, `park.md`.
- **K.** Do repairs now (fixes live silent-failure bugs in `attention`, `agent`, `me`, `meweb`). Do the small merge now if he wants `hu` retired; else defer until rounds park.

## Only he can rule

1. **Merge now, repairs only, or require `attention`?**
   - (a) Repairs + merge into `aos-me` (two backends, Q2b). **Rec:** one command (~150 lines past repairs); bare `park` still works.
   - (b) Repairs only; defer merge until rounds park. Least churn; two commands remain.
   - (c) Repairs + require `attention` for `park` (Q2a). Simplest; bare `src/human` loses `park`.
2. **If merged, fate of `hu` (revises 12-17 "both work")?**
   - (a) One-version forwarder to `me`, then delete. **Rec:** protects `.zshrc`/habits without permanent dual commands.
   - (b) Delete `lib/llm/hu` now. Cleanest; abrupt for habits.
   - (c) Keep `hu` permanently as adapter. No breakage; two surfaces forever.
3. **If merged, add `mode ack|park` to `me`?**
   - (a) Add `me mode ack|park` (keeps `--desk`). **Rec:** avoids typing full `human-llm` paths.
   - (b) No new word; use `me llm set ...`. Zero added syntax; clunkier toggle.
   - (c) Add `me mode` and `me wait` (raw view). Full `hu` parity; risks bypassing screening.
