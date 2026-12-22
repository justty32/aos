Round-1 draft plan by fable for rf-plan-1222: ten small steps from the rf-talk rulings, doc-only first, with precedents and three direction questions.

# Plan draft (fable, round 1)

Paths are under `proto9/`. Steps are P1-P10, apart from resource-framework steps 1-5 ("step N"). That plan's ground rules hold: sizes, Contents rows, speccheck, `test/run`, install copy.

## Steps

**P1, doc only. `spec/base/form.md`** (branch; one row in `base/index.md`).
- Open object: a reader ignores keys it does not know, a relay passes them on unchanged, a merge keeps only what its rule names (email `X-`, protobuf unknown fields).
- Owner: the table's spec owns bare key names; anyone else writes `<its domain>.<key>` (as `llm.tokens`; D-Bus names).
- Short and long form: where a spec allows it, value V may be written `{".": V, ...}`. Main key is `"."` (as `.aosm` `"meta"`). Collapse keeps `"."` and loses the rest. An object with no `"."` has no short form.
- Strict: a spec makes a table strict by saying so, and should when a skipped key would silently permit more or change a rule (sshd_config, sudoers). Base names no later table; `limits.json`, ns and `type.json` already say it themselves, so nothing is edited there.
- No decl yet: the first X to check arrives in P4.
- Depends: nothing.

**P2, doc only. `spec/base/ref.md`.** A reference is a stored path. It is relative to the file that holds it (`$ref`, `#include "x"`). `FILE#/POINTER` goes into JSON, as today. It points to a place (default), a copy (path plus content hash) or a name (the reader is handed the map; no registry). It may dangle; a walker remembers where it has been. Depends: nothing.

**P3, doc and decl. `spec/cost/concept/`**: `comparable/`, `addable/`, `scalar/`, `be_money/`, `be_time/`, each with `readme.md` (promise, laws, which algorithms need it) and `decl/check-<name>`, `AOS_OBJ` = a type folder.
- Fit is shown by running the check (Go interfaces). Nothing is listed in `type.json`. A concept that needs another uses a sub-check.
- `cost/type` is unchanged and stays the grammar and wire. Concepts are new addresses over it, so no new version (C++ concepts over existing operators).
- `comparable`: compare answers, and sample pairs are antisymmetric. `addable`: a counter or gauge exists and the add samples hold. `be_money`: the type is money, or a sample converting to money exits 0; "needs `inputs.price`" is reported, not a failure.
- Also `cost/type/decl/check-stat`: a stat file fits a type folder (lib only today).
- Tests: `test/fit` over money, time, tokens. Depends: step 3 for time's wording and the eca types.

**P4, behaviour (the lib accepts more; every reply to flat input stays byte-identical). Expandable values.**
- `cost/type/stat.md`: a non-label field is a number, `null`, or `{".": number|null, ...}`. Every operation and diff reads `"."` only and replies in short form. An object without `"."` reads as `null`. Labels stay strings.
- Dot programs get collapsed operands, so shipped programs do not change.
- Lib: new `aos_stat_form.py` (`collapse`). `aos_stat.py` is 24152 bytes of 24 KB: first move `merge_by` or `diff` out (sub-step, no behaviour change), then collapse on entry.
- No `/v2`: old stats and types stay valid (input only widens). A producer emits long form only after the lib is installed.
- Tests in `p-aosstat.sh`: each op on long form equals the op on short form; no `"."`; an object as a label is `invalid`; base against new on flat input.
- Depends: P1, and step 3 landed. Steps 3 and 4 need nothing: they ship flat. Step 3's undeclared `from`, `cli`, `how` already fit P1.

**P5, new spec and lib, no existing behaviour. `spec/cost/judgment/`.**
- A judgment is an assessment (`subject` with `rev`; `source` with `by`, `method`, `at` and the judge's `rev`) plus `question` (the op, the spec address or type, operands by copy), `seen` (references by copy), `answer`, optional `until`.
- Kept by whoever made it, under a key that is the hash of the question and operand contents (ccache, Nix). A changed subject misses by itself. Judge version and `until` are the reader's policy.
- Word `judge`, like `measure`: question on stdin, judgment on stdout, exit 3 = accepted, read the store later.
- Decl: an executable check reads the store the caller names in env (handed, never discovered) and passes on a valid record. It never asks, so it fits 2 s.
- Escalation has no new signal. The layers are the caller's list, as in nsswitch.conf: go on at `incomparable`, exit 1 or exit 3; return on an order. The top layer's `incomparable` is final. The human layer uses the existing ask path.
- Deadlock: a kernel never waits for a judgment while judging a call. It uses stored judgments or the lower layer, and a new answer applies from the next judged call (no sleeping in the scheduler; `GFP_NOFS`). The judge's own llm call queues like any call.
- Lib `aos_judgment.py`: `key`, `lookup`, `valid`. Depends: P2.

**P6, doc only. `impl/std/limit/main.md` "Judging".** Direction: "Use only limits, readings, call words, time and recorded judgments, and no randomness: identical inputs give identical outcomes. An algorithm may ask an agent or a person. It records the answer as a judgment before using it, bears the cost, wait and error, and does not wait for it while judging a call." No code. Depends: P5.

**P7, doc only. Claim grows pages** (`claim/readme.md` is 3491 bytes of 4 KB).
- `claim/function.md`: optional `takes`, `returns`, each `{"fits": [spec address or type name]}` or `{"schema": <JSON Schema>}` (tooldef `inputSchema`), for stdin and stdout only. `touches`: `{"read": [...], "write": [...]}`, open words or paths (pledge, unveil). No `holds` key: what is held is `cost.start` in gauge types. Composition: money and time sum; effects are any-of; rerun is unknown unless stated.
- `claim/risk.md`: `risks` maps an event name to `{level, p, cost, detect, bearer}`; `level` is `undo`, `redo` or `never`. Unknown is not 0. `never` is a gate, never priced. A caller carries its callees' risks unless it states a wrap. Derived and measured are kept apart.
- `claim/relation.md`: `relations` is a list of `{rel, to, ...}`; `rel` is an open word (`waits_for`, `shares`, `delegates`, `refers`), `to` a real path. Claimed ones are in `cost.json`; measured ones are assessments with method `run`, kept by the measurer.
- One sentence: `cost.json` is open (P1).
- Test: `aos_stat_claim.part` ignores the new keys. Depends: P1, P2.

**P8, behaviour. Caller-side compare chain** (formula, stored judgment, ask). Waits: P5, step 5 (a measurer in use), the errors topic.

**P9, behaviour. Risk gates**: a strict table of accepted levels, read before exec. Waits: Q2, the errors and cleanup topics.

**P10, later.** One walker through folders and JSON keys without `#`; a kernel producing measured relations. Waits: the flow and concurrency topics. The walker must follow RFC 6901 inside JSON, where `"."` is an ordinary key, not "self".

## Order

P1 and P2 now, in either order. P3 after step 3. P4 after P1 and step 3, before step 4 only if attention wants ranges. P5, then P6. P7 after P1 and P2. Nothing in P1-P7 waits on next.md.

## Direction questions

**Q1. Home of judgments, when "readable" is not a cost.**
- `cost/judgment/` (recommended): reuses assessment and `measure`; the folder name says cost.
- A new top spec after cost: clean name, one more spec in the order.
- Base: every spec may use it, but base then carries sources and trust.

**Q2. Several risk settings at once.**
- Strictest wins; a setter loosens only its own setting (recommended; cgroup, rlimit).
- The bearer has the last word on its own loss: it can lift a kernel gate.
- The kernel has the last word.

**Q3. Does a formal concept need a decl before it has something to check?**
- Page now, decl with P4 (recommended).
- Decl now, over the two base examples (`.aosm` `"meta"`, decl entries).
