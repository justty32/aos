Part 1 of 3 of facts-commit: This file is a read-only fact map of how `wf/tools/commit-request` (→ commit_queue*.py) handles bookkeeping ops (day/month index, wf/progress.json), with file:line, for redesign planning. Paths are relative to ~/repo/aos/wf/tools unless noted. Abbrev: cq.py=commit_queue.py, base/core/gate/ops/progress/submit = commit_queue_<x>.py.

## 1. CLI surface
- `commit-request` = 3-line sh shell: `exec python3 …/commit_queue.py "$@"` (commit-request:3).
- Usage (cq.py:4-9, docstring):
  - `commit-request submit --line L [--files F…] [--rm F…] --msg-file M [--op JSON]… [--ops-file J] [--dry-run] [--keep-claim] [--wait S] [--repo R] [--cache C]`
  - `commit-request claim --line L F…` (declare "I'm editing these"; fails if another line claims)
  - `commit-request release --line L (F…|--all)`; `--force F…` any owner
  - `commit-request claims` (list); `commit-request doctor [--repair]`
- argparse (cq.py:46-79): global `--repo` (default = parent of parent of tools dir), `--cache`, `--wait` (float, default 120); subparsers submit/claim/release/claims/doctor (required). submit: `--line` required, `--files` nargs*, `--rm` nargs*, `--msg-file` required, `--op` append, `--ops-file`, `--dry-run`, `--keep-claim`. claim: `--line` req, paths+. release: `--line`, `--all`, `--force`, paths*. doctor: `--repair`. `--repo/--cache/--wait` re-accepted after subcommand (cq.py:72-75; not on `claims`).
- `--op` is parsed with json.loads per occurrence; `--ops-file` JSON array (or single object→wrapped), appended after --op ones (cq.py:85-91). Non-JSON → `FAILED OpBad` exit 3 (cq.py:108-110).
- Output: stderr human lines; stdout last line JSON `{status: DONE|BLOCKED|FAILED, code, commit, files, warnings, hint}` (cq.py:30, 115). Exit: 0 DONE,1 internal,2 BLOCKED,3 invalid,5 busy,6 repo state (base.py:32; 4 retired).
- Path rule: --files/--rm relative to repo root (core.py:41-50 `norm`); --msg-file/--ops-file relative to cwd.
- Default cache dir: `$XDG_CACHE_HOME|~/.cache` + `/aos-commit-queue/<sha1(repo)[:10]>` (base.py:113-115); must be outside repo (core.py:20).

## 2. Ops (all idempotent; validated in ops.py:19-47 `check_op`, applied in ops.py:125-181 `apply_op`)
Allowed `op` kinds (ops.py:21-25): day_upsert, month_bump, month_set, progress_upsert, progress_delete, progress_desc_set. Unknown → `FAILED OpBad` exit 3.
Required keys (ops.py:21-22): day_upsert: date,name,link,summary; month_bump: date,segment; month_set: date (+count int≥0, not bool, ops.py:26); progress_upsert: key (+entry, ops.py:45-46); progress_delete: key; progress_desc_set: text. Each required key must be non-empty string (ops.py:34-35); exceptions: progress_desc_set text may be string-array (ops.py:29-33). `date` must match `\d{4}-\d\d-\d\d` (ops.py:36). name/link/summary/segment must not contain `|` or newline (ops.py:38-40). key must match `[a-z0-9][a-z0-9-]*` (ops.py:41; base.py:18). `category` allowed only on progress_upsert/progress_delete and must be string (ops.py:43-44).
Errors: `Stop FAILED OpBad exit 3` (check) ; apply-time ValueError → `BLOCKED OpFailed exit 2 "<path>: <msg>"` (submit.py:180-183); progress routing errors: `bad()`=FAILED OpBad (progress.py:8-9), `blocked()`=BLOCKED OpFailed (progress.py:12-13).

**progress_upsert** {"op","key","category"?,"entry":{…}} 
- entry fields allowed exactly PROGRESS_FIELDS = title,status,flow,what,next,see,since (base.py:16; ops.py:67-69; extras → OpBad).
- title/status/what required (ops.py:71-77); title one line (81); status ∈ open｜等使用者｜暫停｜凍結 (base.py:17; ops.py:83); what may be string, `{"$ref": "x.md"}` (is_ref ops.py:50-53: only key $ref, non-empty one-line str) or non-empty array of non-empty one-line strings (is_lines ops.py:56-59); next same three forms, optional (ops.py:78-80); flow, since strings, since must be YYYY-MM-DD (ops.py:85); see = list of non-empty strings (87-88). $ref target file existence NOT checked.
- Apply (ops.py:97-122 `apply_progress`): load category-file JSON, requires `open` dict (109-110); entry written as FULL REPLACE of `open[key]` with exactly the 7 fields in fixed order; missing fields → "" (see → []) (119); `since` = entry.since or old since or today (118). Unchanged content → original text kept (120-121); else `json.dumps(indent=2, ensure_ascii=False)+"\n"` (122) — whole file reformatted, other keys/order kept.
- Routing (progress.py:33-80 `route`, reads HEAD, not working tree): skeleton wf/progress.json `categories` → `{"$ref":"progress/<cat>.json"}` resolved via normpath(dirname(PROGRESS)/ref) (progress.py:16-30; `#`, abs path, non-dict → BLOCKED). Reads every category file at HEAD, builds key→category owner map (keys unique across files else BLOCKED, progress.py:52-55). New key requires `category` (bad: "needs a \"category\" (one of: …)" progress.py:74-75); unknown category → bad listing all (66-67). Existing key: edited in its current file; `category` differing = move: synthesized progress_delete on old file + upsert on new (76-79). Same batch ops see each other's effects (owner map mutated). Missing skeleton/category file at HEAD → BLOCKED (progress.py:39-46).
**progress_delete** {"op","key","category"?}: finds owner file, deletes `open[key]`; absent key → warning "progress_delete: no key" only (progress.py:68-71; ops.py:112-113). `category` validated if given but otherwise ignored.
**progress_desc_set** {"op","text"}: replaces top-level `_description` of skeleton wf/progress.json; string or string-array (ops.py:107-108); routed to skeleton (progress.py:63-65).
**day_upsert** / **month_bump** / **month_set**: see §5.
- op_target (ops.py:91-94): progress_* → PROGRESS (rerouted in submit.py:106-113); day_upsert → thinking/YYYY-MM/DD/README.md; month_* → thinking/YYYY-MM/README.md.
- Non-op way to touch progress: only new-category narrow gate (§4). Header line cq.py:25: category files and skeleton "not accepted as whole file" except that; wf/progress/*.md go via --files.

