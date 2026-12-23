Facts on where aos already compares or judges without first making a number, by kind (2026-12-23, read-only).

Paths: `P/` = `proto9/`, `T/` = `thinking/2026-12/23/`.

## 1. A stated condition is satisfied (spec fit)

- `P/spec/base/decl.md:15` "X fits Y when every required require and every executable check … passes … and no file or entry is bad." `:135` "0 passes, anything else fails."
- No per-check third answer. 126/127 only adds the reason "(126/127: could not run or reach; is X running?)" and counts as fail (`P/test/decl/checker/decl-check`). Summary: `fits` / `does not fit`; exit 0 / 1 / 2 = usage.
- Recorded: one tab line per check (ok/fail/optional, place, exit, ms) plus summary, on stdout; `decl-detail.md:99` "The report is the runner's own matter." `decl.md:149` "Aos ships no command that runs decl files".
- A check is any command or executable. `writing-decl.md` allows one that "makes X call its model" (as optional). Nothing about asking a person. `:11` "A rule that cannot be checked from outside by exit code stays prose only".
- Three answers exist in the spec-folder checker: `P/spec/spec/structure-run.md:24` exit 0 `ok`, 1 reasons, 2 "it cannot tell" (wrong argument, missing folder).

## 2. Same / not same

- `aos-blueprint build`, source folders: `P/tool/blueprint/aos_blueprint_src.py:266,283` writes what it would make to a temp folder; compares per path type, link target, file bytes + owner-exec bit (`a == b`). Reports missing, extra, type, link target, `content differs`.
- Procs: `aos_blueprint_run.py:344` `_differs`: added-by-`kernel add`; `target` and `cwd` (normpath equality); sorted env **names** (not values). Wrong kind/target = "not the proc the blueprint describes": no ext calls, nothing built under it. llm line, mail, goal not compared.
- `read` (`aos_blueprint_read.py:27`) returns blueprint text plus a list of parts "not read"; incl. `kernel add` procs, changed llm line.
- `T/aos-c2-1223/shape.py:7,60` FIELDS = target, cwd, env, ext_add, ext_rm; `+ / - / ~` lines; `back.py` prints `same shape` or `not the same: N differences; M gaps`.
- `P/spec/proc/updatable/main.md:37` three-way rule on base/source/own: none, `keep`, `take`, `conflict`; `:53` `src diff`. No ordering.
- `spec/spec/specsame.py`: same folders, .md files, heading levels.
- Hashes: record format `name#hash` (8 hex of sha256); `lib/agent/eca/claude/ecaclaudellm.py:41` system text; `wca/wcllmrecord.py:10`, `llm/oaimedia.py` (file names by content).
- attention: same sender, title and text while waiting → the first id.

## 3. Order without magnitude / dominance, no merging

- `P/spec/cost/concept/comparable/readme.md:3` "partial order"; `incomparable` is "an answer for the caller to handle". `spec/cost/type/main.md:80` field by field: all agree `equal`; some smaller none bigger `smaller`; both `incomparable`; missing value = `missing` (exit 1); `:105` "`incomparable` is an answer, not a failure." No merge.
- `T/aos-c1-1223/deciders/shipped` `winner`: readings compared pairwise (lower better); `new` only if something better and nothing known worse; both → `ask` "better on X but worse on Y"; unknown (null) skipped; neither → `old`. Gates come first (comparable, outside files, correctness rate).
- `T/csv-decider-1223/deciders/shipped`: seen passes up and unseen not down → new; else any per-case difference → old; else 10% fewer tokens. Ordered rules, no `ask` when mixed (mixed → `old`). `cheapest`: threshold `need`, then fewer tokens. `first-wrong`: no wrong row. `never-ask`: shipped, but drops instead of asking.
- Luck sentence: `question.py:42` " The difference may be luck." `:68` 「試的次數少，這個差別可能只是運氣。」; also `judge.py:118` "the ranges overlap: this may be luck; more --runs tells more" (`csv-trial-1223/table.py:164`: ranges overlap).
- `T/aos-c-1223/interfaces.md` §4 states the same rule as the c1 decider.
- Guard severity order: `lib/agent/eca/guard/ecaguard.py:24` allow 0, note 1, unsure 2, deny 3.

## 4. Queue ordering (attention)

- `spec/agent/attention/standard.md:69-78`: level high/normal/low; unflagged before noted; with `--by` first, nearer first; fewer `chars`; with figure; first come; then same `--topic` moved together. `:71` "a default … Not settable yet". "This order asks no model and does not depend on who sent the item."
- Code `attention_queue.py:44` (tuple key; `RANK` :8; final tie-break item number).
- Limit queue: `spec/impl/std/limit/main.md` FIFO, "asks no model"; `:67` any `refuse` over, else `wait`; `warn` logs.
- LLM choice: `spec/llm/kernel/impl/main.md:76` preset lists models in order, "Use the first model not blocked by a limit."

## 5. A fixed set of words

- Deciders (`T/csv-decider-1223/contract.md`): `go_on` go/wait/stop; `result` yes/no; `winner` new/old/ask; or shared pass/wait/refuse/warn. Words are sent with meanings; a word not offered = failure (`decide.py:79`), held, which is never an answer.
- Attention answers are free text: `main-user.md:32` "The words are the user's own." `--recommended` sends that key; code does not check words against `options` keys (`attention_user.py`, answer path). `decide` requires 2–4 options and a `recommend`.
- Butler marks (`standard.json` `note_marks`): decide, urgent, note, suspect, unsure.
- Call `outcome`: done/refused/failed/stopped. Guard: allow/note/unsure/deny; `guard.md:42` "When a rule cannot tell, the step passes".
- Risk: `undo`/`redo`/`never` (`claim/risk.md`).

## 6. Judge preference, consent, who judged

- Pairwise preference by a model or person: the decider contract allows it ("may ask a model or a person", 10 s); all shipped deciders are rules. The user picks by ticking a pasted `grant` line.
- Consent: `claim/risk.md:28` "The never level is a gate"; strictest setting wins. Blocking hooks: non-zero/crash/timeout blocks (`agent/hook-tool.md:15`), but `agent/hook.md:79` uncallable hook lets pass. Butler may answer a listed fact (`butler.md:38`), never authorizes.
- attention "does not check who calls them" (`main-user.md:9`).

## Call records and who judged

- `T/aos-c1-1223/record-format.md` keys: `id, parent, by, at, input, output, outcome, assumed, refused, touched, spent, origins, gaps`; extras `job, model, exam, readings, outside, at_least, estimated`. No judge/verdict key. `by` = who was called; a user review is a row `by: "user"` (`rows.py:110`, carries an extra `tick`). Failed exam "does not change `outcome`; it stands in the key `exam`".
- Who judged is in **`decisions.jsonl`**, not calls.jsonl: `csv-decider-1223/decide.py:123` `question, answer, meaning, why, why_user, seconds, failure, by` (`by` = decider name, `shipped`, or `hold`); c1 `batch.py:135` adds `run, readings, old`. The review page names it (`review.py:49` 判的是 decider).

## Not found / not read

- No model-judged comparison found in `P/spec` or `P/lib`; no tree-vs-tree diff tool in `P/`; no codemap byte comparison in `wf/tools`.
- Not read: `spec/claim/write.md` fit rules, `cost/type/main-detail.md`, `ecallmclaude.py` fallback, `limit/ways.md`, unfix drafts; most of `P/lib` only grep'd.
