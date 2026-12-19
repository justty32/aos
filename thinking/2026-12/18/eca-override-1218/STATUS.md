Progress note of the eca-override-1218 build (commander: a fable subagent of the window `alt`), written 12-18 ~16:10 before the company machine is shut down; a new commander resumes from here.

# The task

The user's principle (12-18): 「子類的實現會覆蓋掉父類」 — a request is an interface; an eca on a given CLI makes it take effect its own way. He chose items 1, 2+5, 3+4+7, 6 and then narrowed 3+4+7: 「等等，只要管claude code就好，別管其他的」「啊，agy可以管一下」「codex, pi先別動。那個以後有空再說」. So: Claude Code and agy only; codex and pi untouched (no compact, no usage mapping, no real runs).

Rules every worker got: `RULES.md` here. Briefs: `BRIEF-B.md`, `BRIEF-C.md`, `BRIEF-D.md`. Facts measured on the real CLIs: `real-facts/facts.md` (Claude Code 2.1.352, agy 1.6.0), docs-only pass `research-c/facts.md`.

# State per stage

| Stage | Item | State | Commit material |
|---|---|---|---|
| A | 1: claude extension on by default on Claude Code ecas + review fixes of 92821ca4f | DONE, independently reviewed (PASS after one fix round) | `~/aos/scratch/eca-ov-A.msg/.files` (37 files) |
| D | 6: guard off screen + spec page | DONE, independently reviewed (one should-fix and one spec nit, both fixed by the commander, suite rerun 275 PASS) | `~/aos/scratch/eca-ov-D.msg/.files` (19 files) |
| C | 4 (agy): system text on resume; cwd for a Windows agy under WSL | DONE, independently reviewed (one low-severity fix applied by the commander, reviewer's reproduction rerun) | `~/aos/scratch/eca-ov-C.msg/.files` (1 file) |
| B | 2+5: history and cancel aligned with the CLI | NOT finished: work in progress in a private copy, reviewed FIX-NEEDED | none; see "Stage B" below |
| — | agy compact, agy history/cancel alignment | not started (needs stage B's mechanism: one more row in `ecamatch.CLIS`) | — |
| — | codex / pi (compact, usage) | dropped by the user | — |

# Where the uncommitted edits are

The working tree of `~/repo/aos` (checked at 15:50 on HEAD 25acec573 and again at 16:05 on HEAD 237165f02; no commit since the build started touched any of these paths) holds exactly stages A ∪ D ∪ C: 50 paths, 5 of them new files (`git status --short` showed these 50 and nothing else). The lists are `stage/A.files` (37), `stage/D.files` (19), `stage/C.files` (1). Nothing of stage B is in the repo tree. Any other modified file that shows up in `git status` belongs to another line.

Stages A and D share seven files (eca-llm, agenteca.py, ecaclaudellm.py, ecaa2a.py, spec as-eca.md en+zh, handbook eca.md), so each stage has a frozen snapshot: `stage/<X>/` (the files as they are at the end of that stage), `stage/<X>.diff`. To commit them one by one:

```
~/aos/scratch/eca-override-1218/apply-stage A   # copies stage/A/ over the repo tree (shared files go back to their A state)
wf/tools/hand-in eca-ov-A
~/aos/scratch/eca-override-1218/apply-stage D
wf/tools/hand-in eca-ov-D
~/aos/scratch/eca-override-1218/apply-stage C
wf/tools/hand-in eca-ov-C
```

Checked on a scratch clone (`clone/`, at 25acec573): the three hand-ins in this order say CHECKED with no warning, spec `--same-as` ok both ways, and the result equals the working tree for all our files. If A, D and C are committed as ONE commit instead, the working tree as it is now is already right (file list = the three lists together).

Until they are committed: `apply-stage C` after `apply-stage D` after `apply-stage A` restores the tree if something overwrote it.

# Stage A (done)

Design and decisions: in `~/aos/scratch/eca-ov-A.msg` and the final report. Tests: `a/run-all.sh` (fake CLIs, 236 PASS), `a/t6-real.sh` (real Claude Code, haiku, 17 PASS), reviewer's scripts in `a-review/`.
One known nit left open: `aos blueprint build` stops (exit 1) when a non-Claude eca holds an old claude-level register (X/eca/claude/meta.json) with changes; not reachable on the live tree today (only translator has that register, with no changes).

# Stage D (done)

`proto9/lib/agent/eca/guard/ecaguardstart.py` + spec `agent/eca/guard.md`. Tests: `d/run-all.sh` (stage A's suite + `d/t9-guard.sh`, 275 PASS; last run `d/run-all.commander.out` after the review fix). Reviewer's scripts in `d-review/`. Review nits left as they are: `--settings` as the value of another flag is taken as an own --settings (fails safe); with claude carried, mode log and an own --settings, X/log gets two warning lines per start; `eca open` refused by the guard may already have written lost/recap/session notes (CL.screen_session runs before the refusal).

# Stage C (agy)

Only `proto9/lib/agent/eca/ecaagy.py`: the system text (`_meta.antigravity.systemPrompt.append`) goes with every `session/resume` too; `agy_cwd()` translates the cwd with `wslpath -w` for a Windows agy under WSL. Tests: `c/t_direct.sh`, `c/t_ecallm.sh` (fake agy), `c/t_real_nomodel.sh`, `c/t_real_e2e.sh` (real agy 1.6.0, 2 model calls: "Hi! ZEBRA" → "Hi! OCELOT"); reviewer's cases in `c-review/`, rerun on the fixed file in `c-fix/` (t_direct 12, t_ecallm 5, t_mine 26 PASS, 0 FAIL; t_badcwd no exception).

Open (not verified, each needs one real agy call or more):
- an empty system after the first round: nothing is sent, so agy keeps the last text it was given (does `append: ""` clear it? if yes: `if system or sid:` where the `_meta` is built);
- whether sending the same `_meta` on every resume resets agy's prompt cache (at most ~800 cached tokens a round);
- the real agy with the translated UNC cwd AND the aos MCP server (the real run stubbed `mcp_servers` to `[]`); whether agy's own tools work in a `\\wsl.localhost\...` workspace.

Not started for agy: compact (agy's own "/compact" compacts but returns no summary text — `real-facts/facts.md` Part 2; the plan in `BRIEF-C.md` is the generic compact + a new session seeded with the summary) and history/cancel alignment (stage B's `ecamatch.CLIS` gets an agy row; agy can take the system text on resume, so `'system': True`).

# Stage B (not finished)

Nothing of stage B is in the repo tree. It lives in worker b's private copy and as patches:

- `b/base2/` = `git archive 25acec573` + stage A + stage D + stage C (stage C before the commander's two-line fix in `ecaagy.py`; the patch does not touch that file).
- `stage/B-wip2.patch` (+ `stage/B-wip2.files`, 36 paths; notes `stage/B-wip2-NOTES.md`): the state the second review read. Apply: on a tree equal to base2 (= the repo once A, D, C are committed), `patch -p1 < stage/B-wip2.patch` from the repo root. Checked: applied to a copy of base2 it equals `b/work/`.
- **`stage/B-wip3.patch`** (+ `stage/B-wip3.files`, 37 paths; notes `stage/B-wip3-NOTES.md` = `b/WIP-NOTES.md`): the LAST state (16:04), with the fixes for both reviews. Same base, same way to apply. Checked by the commander: applied to a copy of base2 (`stage/B-check/`) it equals `b/work/`; spec `--same-as` ok both ways there; no code file over 300 lines, no doc over 8 KB. Start from this one.
- The brief: `BRIEF-B.md`. The worker's notes (design, done / not done, decisions, open review findings by number): `b/WIP-NOTES.md`.
- Reviews: `stage/B-wip1-REVIEW.md` (first patch: FIX-NEEDED, findings 1–14), `stage/B-wip2-REVIEW.md` (second patch: FIX-NEEDED; the rebase onto stage D is intact; findings 3, 4, 6, 7 closed, 1 and 2 closed-but; new findings A–D). The third patch (fixes for 5, 8, A, 14) has NOT been reviewed by anyone but its author.

What it builds: `proto9/lib/agent/eca/ecamatch.py` (record `X/eca/given.json` of what the CLI conversation was given, as fingerprints; mismatch → new conversation with the whole history pasted, capped at 200,000 characters; owed while the screen is open; Claude Code only, one table `CLIS`), `eca-a2a/ecaa2aesc.py` + `agentscreen.py` (one Escape into the pane on `ctl cancel` / time limit, only while our turn runs), the `Interrupt` hook handled in `eca-a2a-hook`, spec pages `eca/match.md`, `eca-a2a/interrupt.md` (en+zh).

Tests so far (fake CLIs unless said): the worker's suite `b/run-all.sh` 91 PASS / 0 FAIL on the final code (`b/run-all.out`), a copy of stage D's suite against the work copy 277 PASS / 0 FAIL (`b/dcopy/run-all.out`), real Claude Code haiku off screen 4 PASS on the SECOND patch, not rerun on the third (`b/r1-haiku.out`: three plain rounds keep the session id; after `history rm` the word is gone, the session id changed, the log line is there).

Left to do before it can be handed in:
1. Open review findings (numbers of `stage/B-wip1-REVIEW.md`): fixed with a test each, by the worker's account: 1, 2, 3, 4, 5, 6, 7, 8, 14 and A of the second review. Still open: B (nit: a switch round killed between writing the record and the session id forgets the mismatch), C (decision: after an Escape in the screen the round's words are sent again), D (nit), 9 (part decision: `eca_stop` on Interrupt), nits 10–13.
2. Not run on the real CLI: the screen + Escape path end to end (the real facts are in `real-facts/facts.md` Part 1 §c); the off-screen real pass on the third patch. Confirmed by the commander from the raw real log `real-facts/logs/t6/hooks.jsonl` (Claude Code 2.1.352): `UserPromptSubmit`, `PreToolUse` and `Interrupt` of one turn carry the same `prompt_id`, and in the race (a queued message's `UserPromptSubmit` 1 ms before the `Interrupt`) the `Interrupt` carries the interrupted turn's id, not the new turn's — what the busy-mark fix and the fix of A rely on.
3. Tests not written: agent stop + start end to end, a picture round end to end, `--fresh` end to end, a multi-sentence screen round cancelled by Escape (the remaining queued envelopes start a new turn after the Escape — not addressed).
4. A full re-read of the patch, an independent review of the final state, then the commit message (`eca-ov-B.msg/.files`).

Decisions in it that are the user's (not asked yet): the switch is owed while the screen is open (alternatives: type /clear into the pane, refuse the round, switch at `eca open`); a failed / timed-out call re-sent identically is no mismatch; hand-appended user entries go along with the round instead of switching; a person's Esc on our turn counts as a failed call (its words go again with the next round) vs dropped like `ctl cancel`; a person's /clear in the screen drops an owed switch; `eca_stop` emitted on `Interrupt` (mail held for the agent then goes into the pane right after a person's Esc); the 200,000-character cap; names `given.json`, `match.md`, `interrupt.md`, the `interrupt` event line, the handbook section "history follows".

# Things outside the scratch that this build wrote

- `~/.claude/.claude.json` (193 KB, 12-18 15:00): created by Claude Code when a test script set `CLAUDE_CONFIG_DIR=~/.claude` explicitly (a mistake; the rule now says leave it unset). It is not the user's real config (that is `~/.claude.json`). Deleting it is the user's call.
- `~/.claude/projects/-home-guanyu-aos-scratch-eca-override-1218-*` (four folders: a-cwd-real, b-rcwd, real-facts-cwd, real-facts-logs-t5-w): transcripts of the tiny real haiku runs. A trust entry for the real-facts cwd in `~/.claude.json`.
- agy's own session records for the test sessions under `C:\Users\WG-Guanyu\.gemini\antigravity-cli\`.
- Gemini weekly quota: 11% → 8% by the facts pass, then 2 more calls (stage C).

# Processes

At the end (16:06, checked by the commander): no scratch root, tmux server or fake CLI of this build is running; the live tree's kernels, agents, timerprocs and p9ft are as at the start. Scratch roots were under `a/`, `a-review/`, `b/`, `c/`, `d/`, `d-review/`, `b-review/`, `c-review/`, `real-facts/`; each can be removed when nobody needs the scripts (keep `stage/`, `b/`, the briefs, `real-facts/facts.md`).

## astra #251（12-18 16:20，A/D/C 的必改，下週修）
1. compact/agentcompact.py:81、eca/eca-llm:99、agenttools.py:76：有歷史、已存 Claude 對話的預設 eca 被 `agent ext rm llm-self`（或 compact 的 before_llm 拿掉）時，仍走 CLI 壓、keep=0，env 沒 AOS_AGENT_SELF，adapter 當新對話只送摘要要求，回非空就把全部歷史換成沒看過歷史的答案。eca/eca-llm:141 同樣讓 guard=block（含自帶 --settings）照跑沒護欄。建議：--cli-compact 沒 root 直接失敗；要 guard 的 eca 缺 llm-self 先拒啟。
2. eca/agenteca.py:74、184、195：帶 eca-a2a、原 llm 是自帶 --settings 的 claude，長輪中 `eca open --wait`，等待時 `agent llm set` 換成無 --settings 並設 guard block；醒來 flags 舊、eca_a2a 讀新，加第二份 --settings，跳過 G.unattached 拒啟。建議：claim 後同一次取 kind、flags、a2a、cl，有 --settings 的拒啟先於所有副作用。
（astra 其餘續審，回信會再來。）

## astra #252（12-18 16:30，A/D/C 審完，再補的必改）
3. eca/claude/ecaclaudellm.py:47：活樹原本不帶 claude、已用 system A 建對話的 eca，升級後第一次續接前 `agent system set` 成 B：沒有 system.json 就把 B 當已錄下的，不傳 `--system-prompt-snapshot off`，CLI 續用 A，B 一直不生效。已有對話但不知原文時應強制 off。
4. eca/agenteca.py:188、eca/claude/ecaclaudellm.py:148：已答過、transcript 過期、guard block、自帶 --settings 時，open 先 screen_session 換掉 session.json、清 said、記 lost/recap，才拒啟；之後接不回。拒啟檢查要先於動 session。
5. tool/blueprint/aos_blueprint_read.py:99：來源是 codex eca、曾暫時 llm set claude 並 `eca claude ext add memory` 再切回 codex；read 只看沒 rm claude 就往下讀，build 時對沒 claude 的 codex 送 `eca claude ext add memory`，退 2、整次 build 中斷。要確認實際帶著才讀，或建時檢查。
- (B) eca/ecaagy.py:149：system set 空 stdin 後 resume 不帶 _meta，沒送清除，真 agy 空 append 是否清除未驗，補 A→空的真測；:51 strip 會吃 cwd 末尾空白，改只去結尾單一換行。
（以上 astra 靜態審，未跑測試。重裝照做：3 只在升級後改 system 才碰到，不毀資料。）

## 使用者初裁 B 段（12-18 晚，家機；明天開工前再審一次）
- 歷史對不上：走乙——eca 的歷史在 CLI，aos 不改它。`agent history rm|set|summarize` 打在 eca 上**直接拒絕、噴 error**。所以 match 整套（`ecamatch.py`、`given.json`、`match.md`）拿掉；壓縮照舊請 CLI 自己壓、aos 換成 CLI 的摘要。
- 畫面裡人按 Esc 打斷我們那輪：當失敗，話下輪再送。
- Interrupt 時發 `eca_stop`：要。
- 人在畫面 `/clear`：欠著的作廢（match 拿掉後大概用不到，開工時再看）。
- 其餘照 worker 推薦（失敗／逾時原樣重送不算對不上、20 萬字上限等，多半隨 match 一起消失）。
- B 段縮成：eca 上拒絕改歷史 ＋ 取消與 Esc（patch 裡 `ecaa2aesc.py`、Interrupt hook 那塊留用）。

## 使用者複審 B 段（12-19 上午，家機）
- 拒絕改歷史套用到**所有 eca**（Claude Code、agy、codex、pi 都拒；codex、pi 只多一行拒絕，不實測）。
- 畫面裡人按 Esc 打斷我們那輪：**改成跟 `ctl cancel` 一樣丟掉**（推翻 12-18 晚的「當失敗、下輪重送」）。
- 其餘照 12-18 晚初裁：Interrupt 發 `eca_stop`；match 整套拿掉，`/clear` 那條隨之不用。

## 線 eca-override-1219 做完的（12-19 下午，家機；fable 指揮、opus 動手與審）
- **必改，`c2d845b4f`**：astra #251 的 1、2，#252 的 3、4、5 與 agy 那項小的都修了，各有改前失敗、改後通過的檢查；獨立審 PASS。
  - 1：llm 是 eca-llm 而這次呼叫沒有 `AOS_AGENT_SELF` 時，compact（CLI 壓與一般摘要兩條路）直接失敗、歷史照舊；Claude Code 的一輪照護欄 mode（block 不起、log 記一行）。
  - 2、4：`eca open` 等完重讀一次 llm 那行，全部出自同一次讀；拒啟移到動 session 與各記號之前。
  - 3：沒記下 system 的舊對話記成 `unknown`，每次起 CLI 都帶 `--system-prompt-snapshot off`（真 haiku 證實：off 不會讓 CLI 重記，所以要每次帶；system 沒變時只有第一次多寫約五千 token 快取）。
  - 5：`blueprint read` 看**原始碼夾**的 llm 那行決定讀不讀 claude 那一級（重建的那隻跑的是原始碼夾的 llm）。
  - agy：`wslpath` 只去結尾一個換行。真 agy 1.6.1 實測：resume 送空的 `append` **不會**清掉先前的 system，所以沒改程式；`agent system set` 成空之後 agy 仍照最後給的那份，這點還開著。
- **B 段縮小版，`579be6514`**：eca 上 `history rm|set|summarize` 退 2、一行 error（四種 CLI 同一條，看有沒有宣告 eca）；`ctl cancel`／時限時往畫面送一個 Escape；人按 Esc 停掉我們那輪＝跟 `ctl cancel` 一樣丟掉（eca-llm 留 `X/eca/a2a/stopped`，agent 讀到就走取消的收尾）；Interrupt 發 `eca_stop`。match 整套沒做。獨立審第一次 FIX-NEEDED（一項必改已修），複審 PASS。真 Claude Code 2.1.353 haiku 兩趟都過（畫面外拒改歷史與 CLI 壓縮；真畫面的取消與 Esc）。
- 合起來的樹五套假 CLI 檢查 505 PASS、0 FAIL。檢查腳本只在暫存夾（`/tmp/claude-1000/s/671661597345/scratchpad/eca-override-1219/`，各 worker 一夾，`int2/run.sh` 一次跑完），repo 不放測試。

還開著的（都不是必改）：
- 重裝後才生效；活樹上沒有 `eca/claude/system.json` 的 eca（例如 main）重裝後每次起 CLI 會帶 off，到下一次壓縮為止。
- 一輪投了好幾句、第一句那輪被停：剩下排著的幾句 CLI 仍可能答（規範有寫，沒做）。人按 Esc 與 `ctl cancel` 同一瞬間可能送出第二個 Escape（審查列為可接受）。
- 真畫面那趟看到：一輪被打斷後，haiku 連三次把投進去的話當成「別的 session 來的」而不答，`/clear` 後才正常。只看到這一次，沒查原因。
- b1 早先三次看到 `agent compact` 卡在 paused／compacting、CLI 沒被叫（原樣的樹也會），之後重跑五次與審查都沒再出現，原因沒找到。
- 小點：`compact_auto` 遇到沒帶 llm-self 又不帶 claude 的 eca 會每輪觸發一次失敗的 compact（以前是把歷史洗掉）；`agenteca.py` 300 行、`ecaa2a.py` 298 行，下次動要先拆；`lib/llm/oaimedia.py` 的提示仍叫人 `history rm`（只有宣告 eca 卻換成 oai llm 才碰到）。
- 這條線在暫存夾以外寫到的：`~/.claude/projects/` 下四個暫存 cwd 的對話夾（b1-real-cwd、p1b-real-cwd、b2-rcwd、cmd-realcwd）、`~/.claude.json` 裡 b2/rcwd 的信任紀錄、`~/.claude/history.jsonl` 一行 `/clear`；`~/.gemini/antigravity-cli/` 兩段測試對話與 log。要不要刪由他定。
