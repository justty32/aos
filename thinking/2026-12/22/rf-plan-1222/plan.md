Plan for rf-plan-1222: ten ordered small steps (S1-S10) turning the rf-talk-1222 rulings into specs, decls and lib; English, for builders.

# Plan: concepts, forms, claims, judgments

← [README](README.md)｜facts [work/facts.md](work/facts.md)｜review [work/adoption.md](work/adoption.md)

Paths under `proto9/`. RF3-5 = steps 3-5 of `resource-framework-1222/plan.md`, whose ground rules hold. `aos_stat.py` is full: new modules.

## S1. Formal concepts page (doc only)

- New branch `spec/base/form.md` (row in `base/index.md`); mentions no later spec.
- Open object: readers ignore unknown keys, relays pass them on, merges keep only what their rule names (email `X-`, protobuf). Owner: a table's spec owns bare names; others write `<domain>.<key>`.
- Short and long form: where a spec allows it, a non-object V may be written `{".": V, ...}` (as `.aosm` `"meta"`). No `"."`, or an object as `"."`, is invalid. Collapse keeps `"."`; an object with no main value has no short form.
- Changeable: shape grows (a known key's new meaning or kind = new address, `base/main.md:36`); values change over time.
- Strict tables: a spec says so when a skipped key would silently permit more; limit, ns, `type.json` stay strict, each with one sentence of why.
- Tests: speccheck. Shape decls: S5.

## S2. References and paths page (doc only)

- New branch `spec/base/ref.md` (row in `base/index.md`). A variable is an object at a path; walking `pos/N/M` replaces address arithmetic; a local belongs to one run (`kernel/procs/<id>/var1`).
- Paths follow his 11-13 rule (`tool/lib/aos_tool/refpath.py:1-8`): left of `#` the file system, right of it JSON (`#/a`, `#./b`, `#../c`, `#/` = whole document); objects are not walked as folders, so `f.json#/v` becoming `f/v` breaks references, like moving a file.
- A reference is a stored path, relative to the file holding it (`$ref`, `#include "x"`). It points to a place (default), a copy (contents kept or immutable) or a name (caller-handed map; no registry). It may dangle; a walker remembers where it has been. Store real paths (`base/real.md:29`).
- Tests: speccheck. Lifetimes wait for the cleanup talk.

## S3. Small cost concepts (decl; new files only)

- `spec/cost/concept/{comparable,addable,subtractable,scalar,be_money,be_time}/`: `readme.md` (promise, laws, algorithms that need it) and `decl/check-<name>`, X = a type folder. Fit = running the check (Go, C++ concepts); nothing listed in `type.json`; concepts sub-check concepts. `cost/type` keeps its meaning.
- `be_money` (`be_time`): the type is money (time), or a sample converting to it exits 0. A missing price is a call-time `missing`. A quantity need not reach a hub (his sentence 6).
- `spec/cost/type/value/`: one check that a stat file X fits the type folder handed in env `AOS_COST_TYPE` (handed, not discovered), using `aos_stat.check`.
- Lib `lib/base/aos_stat_fit.py`; test `test/misc/p-concept.sh` over money, time, tokens with negative fixtures, each check under 2 s; eca types after RF3. The `addable` page must not call merged `sec` wall time.

## S4. New top spec `claim/`; pages function, relation, risk (doc, one test)

- First commit, a pure move: `spec/cost/claim/` becomes `spec/claim/` (his ruling), after `cost/` in spec order (it uses cost types, not the reverse). Links and Contents rows only. No shim or old-path link: shipped today, nothing names `aos-spec/cost/claim` (grep), and the 11-13 path rule change kept no compat (`refpath.py:5`). Unchanged: `cost.json`, `.F.cost.json`, `measure`, lib `aos_stat_claim.py`. `p-cost.sh` passes. Not before RF3 is in.
- `claim/function.md`: optional `takes`, `returns`: `{"fits": [spec address]}` or `{"schema": <JSON Schema>}` (tooldef `inputSchema`); a type name needs a caller-handed map. Optional `touches`: `{"read": [...], "write": [...]}` naming things; `traits.effects` stays the short list of kinds. Held = gauge and peak fields under `cost.start`/`cost.run`; no `holds` key.
- `claim/relation.md`: `relations` = list of `{rel, to, ...}`, `rel` open (`waits_for`, `shares`, `delegates`, `refers`), `to` a real path. Claimed in `cost.json`; measured = `run` assessments kept by the measurer. Never summed into costs.
- `claim/risk.md`: `risks` maps an event to `{level, p, loss, detect, bearer, on?}` (FMEA row); `level` `undo`, `redo` or `never`; `p` may be `null`; `loss` maps type names to values; `on` points at a cost or `touches` entry. `never` is a gate, not a price; only the authority the gate names passes it (push, delete, send: the user's own words, AGENTS rule 2). Several settings: strictest wins; a setter loosens only its own (cgroup).
- `claim/readme.md`: `cost.json` is open; which positions may take long form (S5); Contents rows replace "No separate files". Test `test/misc/p-claim.sh`: `aos_stat_claim.part` ignores the new keys. Depends: S1, S2.

## S5. Expanded values (new module and address only)

- `spec/cost/expanded/` (decl, samples), `lib/base/aos_stat_expand.py` with an expand-aware claim reader (flat readers untouched), and the base shape checks (`open`: X is an object; `expandable`: X is not an object, or has a non-object `"."`). Long form is allowed by position, first in a claim's `cost` values (`{".":0.7,"lo":0.47,"hi":0.91}`). Readings and `/v1` wires stay flat.
- Only non-label fields expand. Validate `"."` with the field's kind, then project to the flat `/v1` stat before any op, diff or grouping. `/v2` only when a type needs long form on its wire.
- Test `test/misc/p-stat-expand.sh`: long equals short for each op, diff, `merge_by`; `{".": null}`; missing or nested `"."`, label as object invalid; `p-cost.sh` unchanged. Depends: S1, S4.

## S6. Judgments (new spec and lib)

- `spec/claim/judgment/`: an assessment plus `question` (op, spec address or type, operands by copy, each with its `rev`), `audience`, `seen` (by copy), `answer`, optional `until`; `source` has the judge's `rev`. Kept by its maker; key = hash of question, operands, audience, judge rev (ccache, Nix); none overwrites another.
- Word `judge`, like `measure`: question on stdin, judgment on stdout, exit 3 = accepted. A judge has its own claim (cost of one ask). Reuse only on matching revs, evidence, audience, a trusted judge rev, `until` not passed. A negative judgment is not a positive fit.
- Chain: the six ops emit nothing new. The caller lists layers (nsswitch): `incomparable` and `unsupported` go up; `missing` is the caller's choice; `invalid` and broken never. Exit 3 stops the chain until that answer comes. `escalate` only when layers run out.
- No hold-and-wait: hold the only slot your judge needs and you release it or route around.
- Decl: an executable check reads a store handed in env, never asks, under 2 s. Lib `lib/base/aos_judgment.py`; test `p-judgment.sh`: chain, pending, expiry, negative fit, the 2 s decl. Depends: S2, S4.

## S7. Relax limit Judging (doc only)

- `impl/std/limit/main.md:63`, in direction: judging uses only limits, readings, call words, time and recorded answers, no randomness (same inputs, same outcome). Whoever runs an algorithm may ask an agent or a person (ruling 17), records the answer as a judgment first, and bears the cost, wait and error. In this implementation the limit judge does not itself wait for an answer while judging a call; a new answer applies from the next call. No limit reads a judgment yet; that is S8.
- `aos_limit.py` and limit tests unchanged. Depends: S6.

## Later (behaviour; each waits)

- **S8 compare chain in use**, and a judged reading kind for limits. Waits: S6, RF5, the errors talk.
- **S9 risk gates** (a strict table of accepted levels read before exec). Waits: errors and cleanup talks, his go.
- **S10 one read-only walker** (`lib/base/aos_walk.py`) on the `#` syntax, when a consumer exists; kernel-measured relations wait for the flow and concurrency talks.

## Order and his rulings

S1, S2, S3 any order. S4 after S1, S2; S5, S6 after S4; S7 after S6. Nothing in S1-S7 waits on `next.md`; RF3, RF4 ship flat. His rulings (12-22 ~13:50): S1-S3 after RF3 is in; `claim/` top spec; names as listed (cost ones stay: `cost/concept`, `cost/expanded`, `cost/type/value`). S9 his go.
