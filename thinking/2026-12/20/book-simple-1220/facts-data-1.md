Part 1 of 4 of facts-data: This file is a facts-only snapshot (taken 2026-12-20) of the data shape of wf/progress*.json and of the day-index / line-README files in ~/repo/aos, for line book-simple-1220.

# Part A — progress

## Hub
`wf/progress.json` has only three top-level keys: `_description` (a list of 6 strings, 30–207 chars each), `_fields` (dict documenting the entry fields), `categories` (dict name → `{"$ref": "progress/<name>.json"}`, 11 categories). `_fields` text: title「一句標題」; status「open｜等使用者｜暫停｜凍結」; flow「哪個工作流（空＝不屬任何工作流）」; what「一句現況與剩什麼」; next「下一步（空＝寫在 what 裡）」; see「細節連結（markdown 連結，一律從 wf/ 算起，分類檔裡也一樣）」; since「YYYY-MM-DD；11-18 從 SESSION-LOG.md 搬來的條目取的是那一行最後改寫的日子（git blame）…」; `_title(分類檔)`; "what／next 的 $ref".

## Category files (all have only `_title` + `open`; no other top-level keys)
| file | _title | entries | bytes |
|---|---|---|---|
| doing-eca | 進行中：eca | 3 | 5272 |
| doing-llm | 進行中：llm | 2 | 3007 |
| doing-spec | 進行中：規範 | 5 | 9906 |
| doing-code | 進行中：程式尾巴與工具 | 9 | 17110 |
| user-decide | 等使用者：要他裁 | 3 | 3739 |
| user-do | 等使用者：要他做（或他在座才能做） | 1 | 1986 |
| user-talk | 等使用者：要他談（他想談再談，不催） | 2 | 4152 |
| chores | 小事雜物 | 2 | 2573 |
| paused | 暫停 | 5 | 7997 |
| later | 遠期 | 3 | 4480 |
| frozen | 凍結 | 3 | 3764 |
Total: 38 entries, ~64 KB.

## Entry fields (38 entries)
- Every entry has exactly the same 7 keys: title, status, flow, what, next, see, since (38/38 each). No other keys.
- title: str ×38. status: str ×38. flow: str ×38, ALL are `""` (empty) — no entry names a workflow. since: str ×38 (YYYY-MM-DD; range 2026-11-17 … 2026-12-20).
- what: list ×35, str ×3. List length 0–13 (4 items ×10 entries, 3 ×8, 5 ×4, 7 ×3, 11 ×3, 0 ×3, 8 ×2, 2 ×2, 9/10/13 ×1 each). All list items are str.
- next: str ×33, list ×5.
- see: list ×38; all items str, markdown links like `[decl-all-1220](../thinking/2026-12/20/decl-all-1220/README.md)` (paths start `../thinking/` or `workflows/…`, i.e. relative to wf/).
- `{"$ref": …}` values in what/next: 0. No `$ref` strings anywhere in entries (so nothing to resolve).
- Status values: open 25, 等使用者 5, 暫停 5, 凍結 3.

## Category × status
| category | open | 等使用者 | 暫停 | 凍結 |
|---|---|---|---|---|
| doing-eca | 3 | | | |
| doing-llm | 2 | | | |
| doing-spec | 5 | | | |
| doing-code | 9 | | | |
| user-decide | | 3 | | |
| user-do | 1 | | | |
| user-talk | | 2 | | |
| chores | 2 | | | |
| paused | | | 5 | |
| later | 3 | | | |
| frozen | | | | 3 |
So paused/frozen/user-decide/user-talk files are 100% one status; `user-do` (status open) and `later` (open) break the "等使用者"/own-name correlation; every open entry is in doing-*, user-do, chores or later.

## Entry size (bytes of json.dumps(entry, ensure_ascii=False))
min 320 (frozen/arknights-kb), median 1320–1383 (median entry user-decide/aos-public 1383), max 4026 (doing-code/next-reinstall). Five largest: next-reinstall 4026; decl-all 3405 (doing-spec); p9-talk-later 2691 (user-talk); eca-kernel 2685 (doing-eca); tg-line 2497 (doing-code).

