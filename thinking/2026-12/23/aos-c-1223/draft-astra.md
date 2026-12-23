This is Astra's revised plan for aos-C: the interfaces a growing compiler offers, uses and produces, tried first on Python development in repo-aos.

# draft-astra

Changed since my first draft: specify the interfaces of the Python modules before asking for a split; the split itself is no longer the assignment.

## A. The target (Q1)

§§768–778: paths and objects first, declarations of kernels, procs and agents next, then calls, effects and decisions. A program can call an agent or a person as a function. A translator is itself such a program; it can grow a network behind its interface.

**Bin 1, executable result.** §761 requires a route from UTF-8 text to a specified set of aos interfaces. Smallest target description:

```text
object: out/aos-blueprint
invoke: aos exec out/aos-blueprint --help
spec: proto9/spec/base/cmd
expect: exit 0, existing help
```

Here the spec governs the launcher, not the blueprint application's argument semantics. The executable file plus its modules is the result. An imported `.py` alone is not C's final target. A blueprint is intermediate. Another target is a source folder with `.exec`, launched by `kernel exec` (absolute path, no argv); check the resulting proc against `spec/proc`, the hosting kernel against `spec/proc/kernel`, plus whatever specialised interfaces were promised.

Today `spec/base/decl.md` defines fits by required executable checks passing. `test/decl/checker/decl-check X --spec Y` reads their exits; 0 fits, 1 fails, 2 error. No shipped checker command. `spec/spec/.exec` checks page layout, not behaviour. Check each object against its own spec; separately test invocation and prose promises. No universal C checker.

**Bin 2, expression.** Default loose prose to one translator agent. Caller selects translator paths; record the effective chain and input/output hashes. Substitute a Python blueprint and existing builder without changing compiler code. Text plus bindings determine what is wanted, names, target and acceptance conditions; caller supplies authority. Ask or refuse if material meaning is missing. No fixed grammar or pipeline.

## A. Python interfaces as source (Q7)

`facts/road-git.md`: 29 commits moving code into 97 files, many verbatim moves. `facts/road-notes.md`: 24 hand parsers, CLI errors recurring across tools. No current size violation (`facts/python-structure-2.md`). Try separating argument interpretation from execution, not another generic size splitter.

`wf/ws/impl/map.md` locates providers; extend the working description with consumers, parameters, results, effects and evidence. **Bin 1 for promises to consumers**, not a compulsory source syntax. Prose job for `proto9/tool/blueprint`:

```text
Keep aos-blueprint executable by its existing callers.
Keep main(argv), help, stdout, stderr and status codes.
Give main a parser it can call without a kernel.
parse(argv) takes words after the program name.
Return action, path or None, absolute root,
absolute source directory or None, and variable bindings.
Raise ValueError with the existing reason on bad input.
Read options left to right, consuming even dash values.
Keep the first equals sign as the variable separator.
Use the existing NAME_RE; do not duplicate validation.
Parsing must not start procs or read AOS_HOME.
Keep blueprint loading and execution interfaces unchanged.
Show providers, consumers and changed dependencies.
```

Expected output: runnable folder, perhaps `aos_blueprint_args.py` exporting `parse`, thin entry retaining the import, updated file catalogue. The compiler chooses the boundary. No existing per-function decl verified; pin this contract with examples and executable tests, not invented decl coverage.

Compare unchanged `test/base/blueprint-cli.sh` and `blueprint-tree.sh` in baseline and candidate copies, plus `aos exec` smoke, malformed argv and import tests. Preserve modes and paths. Never edit exams, specs, other tools or live objects. Compare with a scripted verbatim move; if the boundary is already given, the script probably wins.

## B. A node that grows (Q4)

**Bin 1, outward contract**, extending the vocabulary of `spec/claim/function.md`:

```text
takes: job, source revision, target interfaces
returns: candidate folder, changes, evidence or refusal
touches: read source; write run/17/candidate only
spends: approved model calls, review requests, elapsed time
limits: grant G17; no adoption
```

Children share that envelope, not a fresh allowance each. Claims describe, not enforce. A changed callable cannot silently enlarge rights, omit evidence or change the meaning of success. Test the parent from outside before and after growth.

Keep judgement with an agent until repeated calls show which decision or operation fails. Extract a plain program when replay establishes a mechanical rule; add a child when a separate judgement has a testable result. Compare total work including coordination.

Adopting a new compiler spends separately granted trust. Use the keeper's version and balance together; reject stale changes, start forks at zero, roll back without refund. No success automatically grants authority. Shared-account accounting is not isolation (`unfix-1223/agreed.md`).

## C. Calls within the compiler (Q2, Q3)

**Bin 1, translation request and reply**, same meaning across agent and program adapters:

```text
call: 17.2 parent:17 provider:parser-plan@3
input: job:3-11, entry@hash   wants: module contract
result: refused   reason: unknown caller of parse
assumed: none   changed: none
spent: calls=1 USD=null   evidence: scan/2
```

Pass results by reference to another call. Preserve failed and partial results. Do not resend an accepted unfinished `agent ask` (exit 3). Specify parameters explicitly; no implicit permission through inherited context.

§758's five conveniences, all optional (`facts/machinery.md`):

- Quantities: convert Alice's declared estimate using supplied prices and FX. Missing conversion is an error.
- Include: resolve definition names to versioned sources/spec refs.
- New definition: `src('cathy', base, system='quickly do something')`.
- Structures: existing `Proc`, `Src`, `Ref`; add an observation for conditions.
- Functions: wrap instance lookup, comparison and `aos req K kernel exec S`. A proc kernel starts Cathy, not an llm endpoint. Confirm system instruction versus task.

**Bin 1, observation promise:** `at=t scope=K revision=r Bob=[] Alice=121USD sources=[listing,estimate,rate]`. Match Bob by declared identity, not merely fits. No general reverse lookup today. Start with one frozen listing and immutable other inputs. Change Bob after capture: replay stays true, fresh evaluation becomes false. For mutable sources require a common snapshot or refuse the one-moment guarantee. This promises no atomicity at launch.

Mechanical errors come from declarations, argument checks, unresolved references, conversions, denied effects and exams. An agent can repair malformed text or propose meanings and boundaries. It cannot manufacture facts or certify an untested promise.

## D. Text to tree and back (Q8, Q9)

**Bin 1, forward:** `build(text, bindings, root, grant) -> nodes, origins, effects, gaps`. Example `job:4 -> blueprint:7 -> root/team/bob@launch3`. Keep build id and source hashes; never infer provenance from a reused name.

Stage 1 produces code, not output procs. Stage 2 uses that very executable to build a reviewed tiny tree. The compiler's agents are a different tree.

**Bin 1, reverse:** `read(root, projection) -> text, observed nodes, omissions`. First projection: parent/id, target relative to install, cwd, env names and supported extension changes. Rebuild under a fresh root and compare these fields independently. Equivalent recorded structure, not equivalent behaviour or recovered intentions.

`aos_blueprint_read.py` follows listings and metadata. It loses recipes, refs, env values and later settings; added objects may be comments, stopped kernels hide children. Report gaps even on exit 0. Do not replay history, mail, goals, balances or readings. Compare original build, edited text and current tree; flag conflicts and new children with reasons or unknown origin.

**Bin 2:** viewer defaults to program-rendered blueprint; request agent prose instead, display renderer and cost, recompile and compare trees. Test a missing child. Stage 1 retains existing read tests; stage 2 proves rebuild. Even `show` executes Python; use trusted fixtures in isolation.

## E. Readings and decisions (Q5, Q8)

**Bin 1, evidence per attempt**, illustrative:

```text
review: 42s observed, 1 tick
money: 5 calls, 10120 in, 610 out, USD unknown
time: 68s wall, 8s queue, 19s tests
clean: entry -31 lines, 1 new dependency, 0 new cycles
correct: 1/1 jobs, exam@hash, evidence/17
```

Measure review from presentation to response; distinguish reading, thinking and typing estimates from elapsed time. Present purpose, unfamiliar concepts, risk, test delta and expandable diff. Reviewer judges coherence, not line count.

Capture every ledger row before cleanup, including failures and available cache counts (`spec/llm/kernel/tokens.md`). Require a tariff for USD. Missing is null, not free. Report in-flight excess; today's limits are not hard money guarantees (`facts/trials.md`).

Independent guardian owns frozen tests, baseline and hidden jobs. Count correct refusals separately. Give a range: 5/5 independent comparable trials gives roughly 57–100% by 95% Wilson, not general reliability.

**Bin 2, decider:** `winner(old,new,evidence) -> old|new,why`. Default hold on missing required evidence or failed exam; prefer demonstrated improvement without observed worsening. Caller or kernel selects executable subject to owner bounds. Show path and reason. Replay a slower, cleaner passing change with a cleanliness-first decider. See `csv-decider-1223/contract.md`.

**Bin 1, state:** stable run, node, parent, version, status, origins and evidence links. Illustrative `cat run/status` at three moments:

```text
17 ready | compiler v1 one agent | job:1-13 | scratch only
```
```text
17 running 19s | agent 1 checking parse callers
3 calls | USD unknown | exam pending
```
```text
17 done 68s | one agent | 5 calls | exam passed
output folder@h | no output procs | review pending
```

`aos-top`, proc folders and `kernel ls -j` supply observations, not ancestry. Link growth, reason, decision and output origins. **Bin 2:** viewer selects short or expanded call rows; print active view and verify equal totals.

## Proof path (Q4)

S under half a day, M one or two days, L longer. Proposed trial actions:

1. **M this week:** `one job` proves A/B/C/E. Company machine, one fresh `fsm-text`, cheapest approved preset, existing scratch tests. Owner selects preset and limits; show effective source and test another preset and zero allowance.
2. **S:** `tree job` proves D with a human leaf, then a hand-grown child.
3. **M:** `compare single split` proves B/C/E on paired unseen jobs. Hold if uncertainty prevents a no-worse claim.
4. **L in slices:** `grow job` proves versioned adoption, exhausted grant and rollback. The reusable starter set is the inside of the loose-text compiler itself (§§776–778), not a separate prerequisite.

Bin 3: name the initial fixture and projection `first_tree` and `shape_v1`; no general framework yet. No bin 4 question now.

## Strongest objection (Q6)

A growing compiler may learn to pass narrow exams while making mistakes harder to find. I would change my mind if it beat scripted moves plus human boundary choice on unseen work, including later repairs, review time and escaped defects, at affordable measured spend.

Evidence here is reading, not execution. Company availability, costs, proposed interfaces and trial outcomes remain unverified.
