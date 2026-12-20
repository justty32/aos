Part 1 of 3 of facts-rules: This file collects, read-only, every rule/doc passage that tells an agent how to do bookkeeping (progress, day/month index, line README, commit message, HANDOFF, next-reinstall, closing a line), with path:line and quotes, for line book-simple-1220.

(Facts only; no proposals. Paths relative to ~/repo/aos.)

## 1. Hits by topic

### Progress entries (wf/progress.json + wf/progress/*.json)
- AGENTS.md:57 — 「進度：只列還沒完成的，完成即移除；條目只能用 commit-request 的 `--op progress_upsert`／`progress_delete` 改，新鍵給 `category`。要他親自做、驗、裁的也記在這，status 寫「等使用者」；他在畫面上就當場問。」→ progress_upsert/delete via --op; done = delete; waiting-for-user = status 等使用者.
- wf/progress.json `_description` (line 2-8): 「只放『還沒完成』的活狀態，一條一個鍵，完成就刪那一鍵（每日日誌 11-17 起停寫；哪天做了什麼看 thinking 的日索引）」; 「等使用者…status 寫『等使用者』」; 「條目只能走 commit-request 的 progress_upsert／progress_delete 改（新鍵要給 category）」. Fields doc `_fields` follows (title, status `open｜等使用者｜暫停｜凍結`, …).
- wf/tools/commit_queue.py header (lines ~14-27): progress_upsert needs `key` (lowercase alnum and -), `title`,`status`,`what` required; `flow`,`next`,`see`,`since` optional; new key MUST give `category` (doing-eca, user-decide, chores, paused, later, frozen…; missing → FAILED listing all); old key may omit category, a different one = move; upsert replaces the whole entry; `what`/`next` may be string, string array, or `{"$ref": "x.md"}`; progress_delete finds file by skeleton `$ref` (missing key = warning only); `progress_desc_set` replaces `_description`; category files and skeleton accept ops only (adding a new category = whole files via --files, narrow gate).
- wf/workflows/dispatch/aos-teams/07-預設流程與agent-fsm/03-commit.md:8 — 「日索引、月索引、`wf/progress.json` 不手改，用 `--op`：`day_upsert`、`month_bump`、`progress_upsert`（新鍵要給 `"category"`）、`progress_delete`…；`progress_desc_set`…；`month_set`（份數＝日索引的列數）」.
- wf/workflows/dispatch/aos-teams/09-五件常做的事.md:20 — 「不在就記 `wf/progress.json`『等使用者』…**只有兩個窗口 main/main、alt/main 問他**：被派出去的 agent 不問，把題目回報給派你的窗口。」

### Day index / month index
- commit_queue.py header: `day_upsert {date,name,link,summary}` — 日索引表以連結 link 認列，有就換、沒有加表尾；那天沒日索引就用範本開一份. `month_bump {date,segment}` — 份數加一、摘要尾加「；segment」（沒有完全相同的這段才加；沒那天的列就照日期插入）. `month_set {date,count}` sets 份數. hand-in `--day "一句話"` builds the day_upsert (hand-in:198-212); no `--day` for a new thinking folder → blocked (10-交件檔.md:58,78-79); `.ops.json` = optional JSON array for `--ops-file` (10:39).
- AGENTS.md:59 — 「哪天做了什麼：`thinking/<月>/<日>/README.md` 的日索引。」
- wf/workflows/common/user.md:74 (交件) — 「日索引與 `wf/progress.json` 用 `--op`。」
- thinking/README.md:25 — see section 3.

### Commit message (依據)
- wf/workflows/common/user.md:74 — 「訊息繁中：改了什麼、怎麼驗，結尾『依據：他的原話；線 <線名>』。」
- aos-teams/10-交件檔.md:27-35 — `.msg`: 「繁中一段：做了什麼、怎麼驗、誰做（opus／fable／sonnet）。最後一段結尾寫『依據：…；線 <線名>』：使用者原話（日期、哪台），接在段尾就好。空一行，最後一行是共同作者。」 Example: 「…opus 做。依據：使用者 12-17（公司）「樹自己跑雜事這塊就隨意做」；線 chores-1217」 + blank + `Co-Authored-By: …`. 「整份沒有『依據：』會被擋。」 Also blocked: no `Co-Authored-By:` line (or `--co` adds one).
- AGENTS.md:40 (鐵律 3) — 「新檔第一行（腳本跳過 shebang）寫一句話；交件走 `wf/tools/commit-request`，各線不 `git add`」; user.md:75 same + 「一個程式檔最多三百行、8 KB」.

### Claim / submit
- user.md:71-73, 03-commit.md:7, 09:7-9, 06/02-任務書必貼的硬規則.md:15 (item 7): `claim --line <線> 檔…` at start; `submit --line <線> --files 檔… --msg-file 訊息檔 [--op …]` at end; deleted files go in `--rm`; no own git add/commit, no push; result = last stdout JSON line (exit 0 DONE, 2 BLOCKED by another line's claim).
- 10-交件檔.md:7 — alternative: put `<名>.files`, `<名>.msg`, optional `<名>.ops.json` in `~/aos/scratch/`, run `~/repo/aos/wf/tools/hand-in <名>`; it checks, then calls `commit-request submit`. 10-交件檔.md:95: 「交完 `~/aos/scratch` 裡的交件檔就沒用了…`scratch-sweep` 會列出來。」
- 10-交件檔.md checks: new `.md` under `wf/`/`thinking/` >8192 B blocked (`--big-ok`); touching `proto9/spec/` or `spec-zh/` with unequal trees blocked (edit English only, run `wf/tools/spec-zh gen`); warn-only: first line of new .md empty or starts with `#`.

### Reporting / closing (收工, 交件, 回報)
- user.md:45-56 「被派出去的 agent」 (8 items). Bookkeeping-relevant: 4 「開工前與收尾各跑一次 `pgrep -u "$USER" -af "$HOME/aos/"`…自己起的一台不剩；對不上停手回報」; 3 「收用 `scratch down <env> --rm`」; 7 「交件前跑 `wf/tools/end-check`，只印不過的」; 8 「回報給派你的窗口：標題寫判斷、結論詞開頭：`DONE: …`／`BLOCKED: …`／`NEEDS-USER: …`；卡住先寫排除項；要他裁的題目交給窗口問。」
- user.md:71-75 「交件」 (3 bullets: commit-request flow; message with 依據 + `--op` for indexes; first line of new file).

### HANDOFF / compact

### next-reinstall / 換版 (rules)
- AGENTS.md:53 — 「換版＝停 → 刪 home → 同路徑重裝 → 起，由窗口做。被派出去的 agent 不碰活樹與安裝，要跑 aos 就用 `wf/tools/scratch up`。」
- wf/HANDOFF.md:20 (換版 gives "正規那一行"), :23, :26, :32 — 「下次換版帶的東西列在進度 next-reinstall」.
- No rule file defines the key `next-reinstall` or how a line should append to it; it is a progress entry (section 5). Pattern seen in other entries: 「等換版」 / 「（next-reinstall 帶 …）」 in `next` fields.

