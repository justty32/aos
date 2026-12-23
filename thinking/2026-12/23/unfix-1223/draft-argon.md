Argon's stage-2 draft on not fixing policy in aos: inventory, principle, effects/trust, process fixes, change list.

# draft-argon

## Q1. Inventory and format vs policy

The window catches his anger at fixed policy but skips half his words (pack 1, q756, q233, q164): strict interfaces, free policy. Ten worst fixings (proto9/):

1. A4/C6 (llmklimit.py:11, attention_limit.py:14): closed readings -> open typed readings (money/trust/time/success) -> kernel.
2. A5 (limit/main.md:56,68, aos_limit.py:6): 3 `then` actions (no `wait` on `used`/attention) -> pluggable handler -> kernel/caller.
3. A18 (limit/main.md:69, llmklimit.py:14): forecasts cannot block -> forecast reader + block choice -> kernel.
4. A17/C5 (limit/main.md:63, attention_queue.py:8): no model, fixed order -> default + swappable decider -> kernel/user.
5. C1/C2/D1 (agentbaseconst.py:18, agentround.py:125): rigid 300s tool cut, no round cap -> default + budget hook -> agent/caller.
6. C3 (agent/main/llm.md:34,55, agentround.py:37): failed round merges -> merge default or fail-fast -> agent/caller.
7. D, B25/D25 (kernlib.py:253, aos_srv.py:6): env-only inheritance, 3 `ROLES` -> tree overlay + open roles -> parent kernel.
8. B10-B11/A19 (proc/hook/main.md:80,94): missing hook allows (kills Duet cap), timeout blocks -> per-hook fail mode -> registrar.
9. A1/A8-A9 (llm/kernel/main.md:130,133,170): FIFO only, no deadline/retry -> FIFO default + order plug, deadline -> kernel/caller.
10. C7/C18, E4 (confirm.txt, agentgoal.py:81, table.py:142): fixed confirm, tool=progress, 10% keep -> defaults + decider -> user/caller.

**Test:** **Format** = what two parts must agree on to parse/compose (wire, exits, schemas, math). **Policy** = what one side can vary without breaking the parser (order, caps, stops, winners).
- **Format:** Exit 5 (A20; triggers/resets free); "who = path" (canonical id; grouping free via `--origin`/map).
- **Safety default:** Broken limit table blocks all (A6, scope P): keep fail-closed default, allow row isolation/override.
- **Policies (unfix + default):** Missing hook allows (B10/A19 -> per-hook fail mode, default closed); ask no model (A17 -> default, not ban); closed `then` (A5 -> defaults + handler); UTC days (A15 -> UTC wire, open window); FIFO (A1 -> default + order plug).
- **Fine:** A11 (`llm`), A2 (pass/block hooks; add `after_call`), A25 (`owner`), A27 (rounding), A28 (cash/api), B6 (box), B22 (leftover), C27 (eca), D28 (aliases).

## Q2. The principle

1. **Interfaces, not choices:** specs fix calls, shapes, exits, safety floors; policy stays outside.
2. **Seam + named default:** works out of the box; kernel/caller/user overrides without code edits.
3. **Hook, not verdict:** define where a decider runs and valid replies, not its pick.
4. **Honest freedom (q389, q758):** vary policy freely while contracts hold and enforcement never lies.
5. **Seams on splits (q164, q233):** one general plug (hook/table/decider) beats many flags.

- **Pushback:** JSON settings bloat; complex rules need pluggable programs. Specs keep wire/safety floors (B6, B22, A28, A23); v1 specs need not require hooks (q189), only allow overrides.
- **Unix/Plan 9:** Narrow fixed waist (streams, exits, 9P, `/net`); free policy (`$EDITOR`, shells, mounts) -- q756.
- **Choosers:** User owns attention/trust/confirm; kernel owns shared caps; caller sets tighter bounds. Strictest cap/safety wins (A24); closest scope wins preferences; over-cap exits 5.
- **Inheritance/visibility:** Layered defaults (`watchact.py:77`, `attention_std.py:1`) + hooks; `status` shows effective rule + source. Add optional tree policy overlay, overridable per child (replaces env-only D).
- **Override test:** Narrow waist + default + visible status stop chaos. Test: without editing `$AOS_HOME`/source, a 5-line config/hook selects another policy, shows in `status`, passes `decl`.

## Q3. Effects, user trust, and his attention

- **One shape:** Reading `{name, unit, value, who, scope, at, kind: measured|forecast|balance, source}` (no cost/effect split), predicate (numbers/bools/enums, ruling #3), decider returning open verdict (`allow`/`refuse`/`wait`/`ask_user`/`wrap_up`).
- **Breaks:** Tokens/money sum; **success** is a post-run ratio needing N; **trust** is a revocable pre-adopt balance; **attention** only formats/budgets pre-delivery.
- **Missing:** Closed `llmklimit.py`/`attention_limit.py`; no forecast hook (Duet $1M ran); `attention_user.py:37,139` logs batch wall-clock + AFK without read/think/answer or `--recommended`; no trust store (C).
- **Trust/forgery:** Ledger at user/kernel, writable only via user calls (`me`), never agent tools (no self-mint/overstating). Kernel/reviewer prices changes (prompt+unseen=1, code/tool=5, external=ask), never proposer. Short balance sends tickable `decide`; approval refills.
- **CSV proof:** Add `--decider <prog>` (`trial.py:121,139`, `table.py:142`) reading `calls.jsonl` + `trust.json` (start 2: prompt=1 auto-adopts; tool=3 checkbox ask). ~80 lines.

## Q4. Why our process keeps fixing policy

- **Why 1 pick:** `D S/brief.md:28`, `A-s2/s3`, `F A-s3:12`, `aos-teams/08:15,20` force one winner; `D/forks.md:15` calls freedom a flaw; `user.md:20-21` skips "open + default" (0/20 recs, E2); even this prompt pushes single picks.
- **Wording:**
  - `user.md:20-21`: "Classify: (1) wire/safety invariant -> fix in spec; (2) policy -> leave open (seam + default, don't ask him to fix one); (3) direction/visible name -> <=4 plain lines (gloss jargon) + tickable options."
  - `aos-teams/08` & briefs: "Test 'open + default' first. Escalate only with one line on why it cannot stay open. Never call 'kernels differ' a defect."
  - `user.md:9` / `attention/standard.md`: "User asks: plain text, gloss jargon, 2-4 tickable options (include 'open, default X' when viable), one-line effect each."
- **Must NOT:** Dump choices on him (q164: no speculative knobs) or accept lazy "configurable" lacking seam, default, chooser, and conflict rule.

## Q5. Ordered change list

1. **Process** (`user.md`, `aos-teams/08,09`): decide/ask -> 3-way filter + tickable asks (**S**; stops new fixings).
2. **Duet's cost draft (iv)** (`duet/.../cost/`, `spec/cost/readme.md`): cost/effect split -> unified effect (6 facts, predicates, balance) (**S**; aligns terms).
3. **Limit spec/engine (i)** (`limit/{main,ways}.md`, `aos_limit.py`, `llmklimit.py`, `attention_limit.py`): closed sets, no forecast block, fail-open hooks -> open readings/predicates/actions, per-kernel rules, per-hook fail mode, one engine (**M**; D1/D2/D6 + hook hole).
4. **Attention time/format (iii)** (`spec/agent/attention/*`, `lib/agent/attention/*`, `me`, `meweb`): batch wall-clock -> read/think/answer minus AFK, limitable time, `--recommended` log, glossed tickable `decide` (**M**; his time).
5. **CSV trial + trust (ii, v-1)** (`csv-trial-1223/*`, draft `spec/user/trust.md`): hardcoded keep/start -> `--decider`, effect log, user-owned `trust.json` + pricer + ask (**M**; proves loop).
6. **Agent/kernel unfixings** (`agentbaseconst.py`, `agentround.py`, `aos_srv.py`, `kernlib.py`): 300s cut, fail-merge, 3 `ROLES`, env-only -> defaults + overrides + tree overlay (**M**; function trees).
7. **Starter set -> Loose-text network (v-2, v-3)**: templates from proven CSV trial (**M**), then network (**L**).

**Do NOT touch:** Wire/math (`aos_req`, exit 5 A20, `llm` A11, A27, A28), safety floors (B6, B22, A23, A25, C27), good overlays (`watchact.py:77`, `attention_std.py:1`, `$AOS_SRV`, `compact_idle`), minor caps (A22, B30, D22) until needed (q164).

**Needs him:** Zero design rulings now -- 12-23 rulings leave all five follow-ups open with defaults (Override Test). Ask only later for any new user-visible name.

*Unverified: facts from pack.md and sheets a-e only; no files read/run.*
