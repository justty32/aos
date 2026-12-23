Facts on what aos does today around costs, comparison and limits, for the question "can two things be compared without first turning them into a number?" (read-only collection; nothing was run).

Paths are under `proto9/`; S = `spec/cost`.

## 1. What a cost value is
- Stat: `{"format":..,"value":{..}}`, a flat object; "Label values are strings or `null`; other declared values are JSON numbers or `null`" (S/type/stat.md:9). Enforced by `check` (lib/base/aos_stat.py:23-36).
- Field kinds: counter, gauge, peak, last, floor, label (S/type/main.md:51-58). Only label is non-numeric; it may have `enum` (:17).
- Declared `compare`/`scalar` lists take "non-label fields" only (:19-20; lib/base/aos_stat_type.py:99-106).
- Keys not in the descriptor are "allowed and ignored" by the value fit (S/type/value/readme.md:7).

## 2. The concepts
- A concept = checks on a type folder; "No concept is listed in `type.json`, and no fit is written down" (S/concept/readme.md:9).
- Each `decl/check-X`: no args, env `AOS_OBJ` (type folder), `AOS_SPEC`; prints `X: pass` exit 0 or `X: fail <why>` exit 1; also sub-checks its required concept or cost/type.

| concept | requires of the type |
|---|---|
| comparable | `compare` rule or `.compare`; at least one exit-0 compare sample |
| addable | a counter or gauge; `add`/`merge` sample; merge order-free |
| subtractable | addable; `sub` sample; `sub(a,add(a,b))` gives b |
| scalar | comparable; `scalar` rule or `.scalar`; number never contradicts compare |
| be-money / be-time | is that type, or a one-hop `convert` sample to it with exit 0 |

### comparable
- "A comparable type can compare two stats of its own type. The order is partial. `incomparable` is an answer for the caller to handle, not a failure." (S/concept/comparable/readme.md:7)
- Answers: `order`: `smaller`, `equal`, `bigger`, `incomparable` (S/type/main.md:99). Can't answer: exit 1 `missing`/`unsupported`/`no_conversion`; exit 2 `invalid` (:105).
- "bigger" has no general definition, only laws (self is equal, swap mirrors, transitive; readme.md:15-17). The declared rule: listed fields one by one; some smaller and some bigger, or unequal labels, gives `incomparable` (S/type/main.md:78-80; code aos_stat.py:168-184, plain `<` `>`).
- Checked: swap and self-comparison on samples; "It does not test transitivity." (readme.md:25; lib/base/aos_stat_fit.py:74-100). Determinism is not checked there.
- `.compare` program: no args, run in the type folder, stdin `{"a","b","inputs"}`, stdout `{"order":..}`, default timeout 5 s (S/type/main.md:92-99).
- Inputs: may be declared per op; without `format` "a plain JSON value" (:24); missing required gives `missing`.
- Model: "An operation depends only on its operands and inputs. It does not use a clock, network, or changing file. This is a rule for the operation, not a sandbox." (:115)
- Across types: "converts what is not in it, then uses that type's compare" (:121).
- Numbers: not required by the program path. A program needs no `compare` key (aos_stat.py:340-346); operands reach it whole, so label strings and undeclared keys are visible to it. Declared number fields must still be number or null. (Read from code; no such type exists or was tried.)
- "A scalar type can express a stat as one number with a unit. That number can lose information and never replaces `compare`." (S/concept/scalar/readme.md:7)

### Existing types
- Comparable without a scalar: `eca.load/v1` (spec/agent/eca/kernel/costs/load) and `eca.scope/v1` (.../scope). money (`.scalar` program), time and llm.tokens have scalars.
- All five compare numeric fields by declared rule. No `.compare` program exists under spec/.
- Claims: `cost` maps type name to `value` object; "A `null` cost field means the resource is used but the size is unknown. An absent field makes no claim. Ceilings stay in `limits.json`." (spec/claim/main.md:31-33)

## 3. Limits (spec/impl/std/limit)
- "A reading is a number measured at a moment" (main.md:11). Kinds: used, held, per call (:22-24).
- One rule shape: keys `cost, who, per, max, then`; `"max"` is "A number" (:50-56). No min, set, or judge key. `then`: wait, refuse, warn.
- "It asks no model and uses no randomness" (:65). "block using measured numbers and increases known beforehand, not estimated future usage" (:71).
- A forecast may block only as a kernel's choice, "not built in the table" (:93-96); no key selects it (:100). A blocking hook can (:101).
- Broken table (unknown key or value, unmeasurable reading): refuse all covered calls (:83).
- ways.md: "A cost interface | Objects report readings; programs can supply readings" (:15); "values give numbers so far" (:29); "Subtract numeric readings; a nonnumeric reading defines how to compare two values." (:35); "A program can supply a reading: run it without words, taking one number from stdout's last line." (:37)
- Hooks: "A hook cannot be called" lets the call through: "A hook therefore cannot guarantee a limit" (:25). llm has one event, `before_call`; exit 5 blocks (spec/llm/kernel/hook.md).
- Unknown reading: the table pages state no general rule. eca: "`mem` and `cpu` count unmeasured slots as 0" (spec/agent/eca/kernel/impl/main.md:114).

## 4. Code that does the comparing today
All take numbers only; none calls the cost-type `compare`.
- `Limits.judge`, lib/llm/kernel/llmklimit.py:93-125: `if used <= row['max']` (:113); `row_why` requires `num(max)` >= 0 (:31). `queue_limit` takes `min` of maxes (:88-90).
- `judge`, lib/agent/eca/kernel/ecakjudge.py:43-65 (`<=` :51); `reading` uses `x[..] or 0` (:32). Row check ecaklimit.py:27.
- `judge`, lib/agent/attention/attention_limit.py:68-84 (`total <= row['max']` :78); `max` int/float (:52).
- lib/base/aos_limit.py: `num` :13, `set_max` :129-162 accepts a number only.
- Ledger: llmkused.py:56-57 turns null `in`/`out` into 0.
- Cost-type compare callers found: only the checks (aos_stat_fit.py:85-91, aos_stat.py `scalar_law` :446). `limit_reading` (aos_stat_claim.py:29) does `value + extra`; no caller found in lib, tool, src.

## 5. Duet's limit-table proposal
- The stated shape (answers: number, word from a set, cost-type value; exactly one of `max`/`min`/`in`; optional `by`) was **not found** in thinking/, wf/ or wf/inbox/.
- Only mentions: wf/HANDOFF.md:40 says Duet's mail #585 (unread then) reports the cost definition and limit-table draft written, with three questions. thinking/2026-12/23/direction-1223/rulings.md:22: "甲 能", plus 「不要只限制數字。或者說可以限制，但要說清楚你要限制啥」 (not only numbers; say what is being limited). unfix-1223/pack.md:35 summarizes an earlier Duet report.

## Not found / not read
- Duet's draft and report (under ~/aos, not opened); aos mail #585 (not opened).
- money/time `samples.json` mostly unread; S/type/decl sample runner internals partly read.
- No checker or program was run, so which types pass which concept is not verified.
- Not read: attention spec, spec/claim beyond main.md:1-71, hook/proc pages beyond the lines cited.
