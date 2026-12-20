Part 2 of 3 of facts-rules: This file collects, read-only, every rule/doc passage that tells an agent how to do bookkeeping (progress, day/month index, line README, commit message, HANDOFF, next-reinstall, closing a line), with path:line and quotes, for line book-simple-1220.
## 2. Closing a line today (as the docs say)

Ordered list for a dispatched line (non-window), with source. Count: **9 mandatory-by-rule steps + 2 conditional**.

1. `claim --line <線> 檔…` at start of editing (user.md:71, 03-commit.md:7).
2. Before work and again at the end: `pgrep -u "$USER" -af "$HOME/aos/"`, nothing of own left (user.md:50); if scratch used, `scratch down <env> --rm` (user.md:49).
3. Run `wf/tools/end-check` before handing in (user.md:53).
4. Write the line's folder `thinking/<月>/<日>/<名>/README.md` (or `<名>.md`); first line = one sentence on what the file is (AGENTS.md:40; thinking/README.md:29-30). Content of README itself is not prescribed (see §3).
5. Day-index row for that new folder: `--day "一句話"` with hand-in, or `--op day_upsert` with commit-request (10-交件檔.md:58,78; 03-commit.md:8). Hand-in blocks without it.
6. Month-index: `--op month_bump` (and `month_set` if count needs fixing); "那天的第一份順便在月份表加一列" (thinking/README.md:25; 03-commit.md:8; 10-交件檔.md:39-45). Not enforced by hand-in.
7. Progress: `--op progress_upsert` for entries that are still open / 等使用者 (new key needs `category`), `progress_delete` for finished ones (AGENTS.md:57; 03-commit.md:8).
8. Commit message (繁中: what, how verified, who did; ends 「依據：他的原話；線 <線名>」; Co-Authored-By last line) (user.md:74; 10-交件檔.md:27). Then `submit` / `hand-in` (files via `--files`/`--rm`, `--op`s), no push; check last stdout JSON; `git diff -- 檔` first (09:15).
9. Report to the dispatcher (not the user): title with judgment, starts `DONE:`／`BLOCKED:`／`NEEDS-USER:`, include commit hash, exclusions first when stuck; questions for the user go to the dispatching window (user.md:54; 03-commit.md § 回報; 09:20).
- (cond.) New spec pages: only edit `proto9/spec/`, run `wf/tools/spec-zh gen` (10-交件檔.md table).
- (cond.) Leaves `~/aos/scratch/<名>.*` hand-in files; `scratch-sweep` lists them (10-交件檔.md:95).

Not stated for dispatched lines: no rule to write HANDOFF, quotes summary, or next-reinstall; those are window-only (§4) except that line-specific facts appear inside next-reinstall written by the window.

## 3. Conventions: thinking/README.md, day index, line folders, HANDOFF

**thinking/README.md (6640 B)**
- :25 — 「按月份分層：本檔只留月份索引，各月一份表放在該月資料夾的 `README.md`，一天一列、連到該日資料夾的 `README.md`，那天的每份一列放在日 README。新增一份討論＝在那天的 README 加一列；那天的第一份順便在月份表加一列。」
- :27-31 path layout: `<月>/<日>/<子項>/` with `README.md` entry and `NN-段名.md` pieces (「日期資料夾只寫日」); single file: `<月>/<日>/<子項>.md`; data files beside it; long single file → `<子項>/README.md` + pieces.
- :19-21 root table row: `| [2026-12](2026-12/README.md) | <份數> | <一句話> |`.
- :23 quotes: user's verbatim in `quotes/aos-原話/`, per-stage summaries in `quotes/aos-濃縮版原話/README.md`.
- Nothing in thinking/README.md says what a line README must contain.

**Month index (thinking/2026-12/README.md)** — header `# proto8 討論紀錄：2026-12`, `← [thinking](../README.md)`, 「規矩見 [thinking/README](../README.md)。這個月的每天一列，一句：定了什麼、還有什麼未決。」 Table `| 日期 | 份數 | 一句話 |`; row `| [2026-12-19](19/README.md) | 3 | <semicolon-separated segments> |`. Rows exist only to 12-06 and 12-16…12-19 (no 12-20 row seen in last lines; 12-07…12-15 absent).

**Day index (thinking/2026-12/20/README.md)** — header `# proto8 討論紀錄：2026-12-20`, `← [2026-12](../README.md)｜[thinking](../../README.md)`, 「規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。」 Table `| 份 | 一句話 |`; row `| [verify-1220](verify-1220/README.md) | <one long sentence, 繁中, may state result, 「等換版」, commit hashes> |`. Link = `[name](name/README.md)` (folder) or `[name](name.md)`; one row can link elsewhere (`doc-tails-1220` → `../../../proto9/spec/agent/ext.md`). Day dir currently has 23 line folders.

**Line folder README (example thinking/2026-12/20/decl-cmd-1220/README.md)** — line 1 one sentence "這夾是線 <名>（…）的紀錄：…" (new-file-first-line rule), then `# <名>：<title>`, `← [12-20](../README.md)｜任務書 …｜計畫 …`, sections 「他的原話與裁決」「做了什麼」「驗了什麼」. This is an example, not a stated rule.

**wf/HANDOFF.md (3818 B)** — 
- Title `# HANDOFF — compact 交接`, back-link to AGENTS.md and to user.md rule; purpose: before compact the top-level window writes it; SessionStart hook `wf/tools/compact_reload.sh` (`.claude/settings.json`) re-reads the **first level-2 heading's entry** plus user.md after compact.
- 「**寫法**：本檔**只留一條**…寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。」 Each entry: (1) session-internal authorizations (push, home/away, sub-agent model split, others), (2) design under discussion (decided / undecided, with thinking/NORMS locations), (3) newly decided norm numbers and running sub-agents.
- Current entry `## 2026-12-20 上午（家機）——main（窗口）整理`: author/style line, `### 授權與狀況`, `### 今天做完的`, `### 等著的` (entries are bullets with commit hashes; 「下次換版帶的東西列在進度 next-reinstall」 at :32).
- HANDOFF is a window artifact; dispatched lines have no stated duty to touch it.

## 4. Window's own bookkeeping
- Before reporting progress to the user: check against `git log` and the install (`$AOS_HOME` time/contents), not the progress file's possibly stale words (user.md:13).
- Context ~30%: window writes HANDOFF (single entry) then asks user to compact; remind at a break (user.md:79).
- Closing (user says it; no reminder): run `wf/tools/repo-check` (read-only page: ahead/behind, today's commits with 依據, missing day-index rows, big md, claims, progress counts; one `git fetch`, never pulls — repo-check:2), `scratch-sweep` ("窗口收工用", AGENTS.md:32), write HANDOFF, append to `thinking/quotes/aos-濃縮版原話/README.md` a ≤100-char stage summary (user.md:80; decisions.json:11).
- Reinstall (換版): window only: stop → delete home → reinstall same path → start (AGENTS.md:53); give user the "正規那一行" typed in a normal terminal (HANDOFF.md:20; progress `switch-holes` in chores.json). Entries to carry in are collected in progress `next-reinstall`; after reinstall the window checks the `next` list (§5) and updates/removes entries (progress_delete when done, per 「完成即移除」).

