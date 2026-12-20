Plan of line book-simple-1220 (written by opus; the fable step was dropped on his word 「看起來也不需要fable簡化了」): free-form progress entries, progress-view, non-clobbering progress ops, day index generated from line READMEs.

# book-simple-1220 plan

Facts: [facts-commit-1](facts-commit-1.md)…3, [facts-rules-1](facts-rules-1.md)…3, [facts-data-1](facts-data-1.md)…4.

## His words (12-20)

「可以讓fable去簡化，原則就是只精簡到留下最必要的，剩下的全部都可選，並且json內想寫啥就寫啥。進度檔這塊我覺得就是說你要寫啥都可以，json obj/array/string啥，全都可以，格式也全都可以，就連日期都可以不寫(就說是上次)。progress.json這塊必須是這種結構，不然一整份大json很吃context，建議可以做個小程式progress-view，你可以用progress-view看一下當前正在進行着的東西的一些摘要，或是progress-view freeze看凍結那部分的摘要，但fable也可以給一些建議。」
Proposal 7 「好」: the line folder's README is the single record of a line; day index and progress are extracted from it by a tool.
Later: 「看起來也不需要fable簡化了」.

## 1. Format (only what is necessary is required)

- Hub `wf/progress.json` stays (split into files). New shape:
  `{"_description": [...], "categories": {name: {"$ref": "progress/<name>.json"}}, "freeze": {name: {"$ref": ...}}}`.
  `categories` = what is in progress; `freeze` = the frozen part (moved there: `paused`, `later`, `frozen`). Category names unique across both groups.
- Category file `wf/progress/<name>.json`: a JSON object. Keys matching `[a-z0-9][a-z0-9-]*` are entries; keys starting with `_` are notes (`_title` optional). The `open` wrapper is gone.
- Entry value: **any JSON value** (object, array, string, number…). No required fields. Date optional; absent means "last time". Old fields (title, status, what, next, see, since) are just conventions now.
- Migration (lossless): unwrap `open`; drop fields whose value is `""` or `[]` (flow is `""` in all 38); everything else kept byte-for-byte as JSON. `_fields` of the hub folded into one `_description` line.

## 2. Ops in commit-request (applied to HEAD under the lock, as today)

- `{"op":"progress_set","key":K,"value":V,"category"?:C,"field"?:F}` — no field: entry = V. With field: entry must be an object (absent → `{}`), entry[F] = V. New key needs `category`.
- `{"op":"progress_append","key":K,"value":V,"category"?:C,"field"?:F}` — append V to the array at entry (or entry[F]); absent → `[V]`; an existing non-array value X → `[X, V]`.
- `{"op":"progress_delete","key":K,"field"?:F}` — delete the entry, or one field of it.
- `progress_upsert` (old, full entry) keeps working = `progress_set` with value=entry, plus a warning pointing to progress_set. No field validation any more. `progress_desc_set`, `day_upsert`, `month_bump`, `month_set` unchanged. Unknown ops still FAILED OpBad.
- `category` on an existing key that differs = move (kept). Routing reads both `categories` and `freeze`.
- Narrow gate for a new category file: object whose keys are `_*` or slugs; hub may add one `{"$ref"}` under `categories` or `freeze`.
- Names: `progress_set` follows `progress_desc_set`/`month_set`; `progress_append` is the plain append (Python list.append, `>>`); `field` / `value` are plain words.

## 3. Day index from the line README (proposal 7)

- When a submit's `--files` contains `thinking/YYYY-MM/DD/<name>/README.md` or `thinking/YYYY-MM/DD/<name>.md`, commit-request itself adds `day_upsert {date, name, link, summary}` with summary = that file's first line (a leading 「這夾是…紀錄：」 or "This folder is …:" stripped; `|` → `｜`), and the month row: `month_bump` with segment = name, then count = number of rows in the day table. Explicit `day_upsert`/`month_*` ops in the same request win (applied after).
- First line empty or starting with `#` → no row, a warning.
- Rule text: a line README's first line is one sentence: what was decided/done and what is still open. Keep it current; the day row follows it.

## 4. Auto-migration (atomic switch)

- New code detects old format at HEAD (any category file with an `open` object, or hub without `freeze`) and, inside the same build, rewrites hub + all category files to the new format before applying the request's ops. So the first commit made by the new code migrates on the fresh HEAD under the lock; nothing another line committed is lost. The switch commit (this line's) carries the code + docs; the migration happens in it.

## 5. progress-view (`wf/tools/progress-view`)

- `progress-view`: one line per entry of `categories`: grouped by category (`_title` if any), `key  summary`.
- `progress-view freeze`: same for `freeze`.
- `progress-view <category|key>…`: a category's summaries, or one entry in full (pretty JSON). No new words.
- Summary of a value: string → first line (if the string is a repo path to an existing file → that file's first line); array → summary of first element + ` (+N)`; object → `[status] ` if status is a string, then `title` if string, else first string-ish field; ` (since/date)` if present. Truncated ~160 chars.
- So a line's progress entry can just be its README path: the README stays the single record and progress-view shows its first line.

## 6. Readers to update

compact_reload.sh (print via progress-view), repo-check / repo_check_parts.py (counts by category; list user-* categories), waiting-reinstall (entries containing 等換版 + next-reinstall summary), scratch_sweep_scan.py (text, unaffected). hand-in: `--day` optional (claimed by size-rule-1220 → second commit). end-check: unchanged (size-rule-1220 owns it; nothing bookkeeping there).

## 7. Docs

Commit 1 (with code): commit_queue.py header, hub `_description`, thinking/README.md, aos-teams/07-…/03-commit.md, data-files.md / inbox.json / dispatch README lines that say "full entry".
Commit 2 (after size-rule-1220 releases its claims): AGENTS.md (開場 step 3, 工具, 活狀態), user.md 交件, aos-teams/10-交件檔.md, hand-in.

## 8. Closing a line, after

1. README first line = the verdict sentence. 2. `submit --files … README … --msg-file M` (day/month rows automatic). 3. Progress: done → `progress_delete`; still open → `progress_set` (value may be just the README path); carry into reinstall → `progress_set key=next-reinstall field=<line>`. 4. Report.

## Build

Developed in a clone (scratchpad), tested with its own `--cache`. S1 (sonnet): commit_queue changes + migration + day rows + tests. S2 (sonnet): progress-view + readers + tests. Then copy into the repo and submit once.
