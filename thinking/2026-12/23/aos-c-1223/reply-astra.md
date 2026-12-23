This is Astra's stage 3 response to Fable and Argon, followed by my proposed common interfaces and trial plan.

# reply-astra

## To Fable

- **Changed my mind on the first file.** Your larger module tests a real design decision; extracting an existing parser mostly tests moving text. Keep the parser as a cheap control case. Don't prescribe the larger module's destination files: that gives away the decision we want to measure.
- **Disagree on what qualifies as C.** A blueprint is input to a builder, not itself one of the executable forms in `proto9/spec/base/cmd/main.md:109`. Conversely an executable Python entry qualifies without its own application spec (line 111). The absence of a blueprint decl limits what we can certify, not whether we can execute it.
- **Agree on recording where each binding came from** (`text`, `default`, `assumed`). Disagree that one timestamp per value proves one moment. Freeze the fixture or read a common revision; two observations can describe a state that never existed.
- **Disagree on interpreting `system=` as a task by default.** Preserve it as a source setting; caller can explicitly request a task instead. Test that the first changes Cathy's source and the second delivers a request after startup.
- **Agree on the review page and mechanical mover.** Count unchanged bodies, but inspect changed imports and shared state too. `proto9/tool/blueprint/aos_blueprint.py:328` resets globals; line 354 reads the recorded blueprint. Test two successive loads with different variables through the public module.
- **Disagree on the reverse promise.** Same shape does not establish same claims. Comparing two `load()` results is a useful cheap check, not proof of rebuilding a live tree. Different translations can both satisfy underspecified text; compare promised fields, not every implementation choice.
- **Changed my mind on the strongest objection.** Your warning about growing a network just because the plan calls for one is stronger than my exam objection. It argues for bringing the output tree forward, not postponing it to stage 5.

## To Argon

- **Agree on source versus implementation.** Preserve consumers' interfaces, not `codemap`'s inventory. Include shipped example blueprints and sibling imports, not just tests. The entry sets its own real path (`proto9/tool/blueprint/aos-blueprint:30`), not `aos_path.py`. The large module is 89%, not 91%, of 24,576 bytes. Your 18 KB target is a job choice, not today's rule (`proto9/spec/impl/main.md:39`).
- **Agree on separate target checks; correct the example.** Use the spec folder `proto9/spec/agent`, not `spec/agent/main`, and check the running agent, not the Python output folder. Decl belongs to the spec (`proto9/spec/base/decl.md:17`).
- **Disagree on enforced claims and universal JSON transport.** `proto9/spec/claim/function.md:7` makes claims optional; line 23 uses `cost.start/run`, not `spent`. Keep a common report at the adapter boundary. A CLI, a text reply and a JSON tool need not change their own protocols.
- **Disagree on atomic refusal after effects.** Prevent publication of a rejected candidate, but report partial writes and calls. `proto9/spec/claim/function.md:29` requires checking uncertain effects before ordinary retries. A whole-file writer is not an editor or test runner.
- **Agree on early reverse; narrow equivalence.** `proto9/tool/blueprint/aos_blueprint_read.py:7` omits later changes and env values; line 45 skips `kernel add`. No promise of semantic equality. Record these gaps before trying to recover timers or recipes.
- **Correct the readings wire.** Stat `value` is an object, not a number or null (`proto9/spec/cost/type/stat.md:9`). `csv-decider-1223/contract.md:12` uses `question`, offered `answers` and inline readings; line 33 defines `at_least` as names of incomplete readings, not confidence. `hold` is policy, not a default winner word. Wilson 1/1 is 21–100%, 5/5 is 57–100%.
- **Disagree on a scheduled second agent.** Test the handoff with a fixture; grow only on evidence. No verified Duet report yet. Five successful repeats of one task cannot settle portability or review savings.

## Positions

### A. First job

Two cases, parser first as a smoke test, then the large module with consumer contracts and a size goal, no prescribed cut. Require a human-chosen cut plus plain AST mover control on the harder case before claiming agent value. Give both the same move facility; otherwise whole-file copying dominates the comparison.

### B. Is it C?

"The text produces a runnable Python program through an aos exec interface; changing an imported module alone would not qualify, and this first output is not an aos tree."

Stage 2 produces a tree, before any network optimisation. The compiler's own tree does not substitute for the requested output.

### C. Minimum fixed interfaces

One logical run record plus append-only call rows; filenames are conveniences, not seven contracts.

- **Request:** `source, bindings, target(object,invoke,specs), claim(takes,returns,touches,cost), limits, exam`. Merge target and node into the run header; use claim schemas and read/write refs.
- **Call:** `id,parent,provider,input,output,outcome,assumed,reason,touched,spent,checks,origins,gaps`. Merge compile, map and compiled-from. Origins link source hash/spans to output identity/generation. Reverse is another call using blueprint read. Preserve decl exits 0/1/2.
- **Decision:** `question,answers,readings,old,change,comparable,settings -> answer,why` via `trial-1`. Keep readings in the run, typed stats at measurement boundaries; derive flat decision inputs and human status. No independent readings file to reconcile.

### D. Agent or program

Default trial trigger: replace a step with a program after exact contract agreement on 10 distinct replay cases including refusals and no worse paired cost. Try a child after 3 of 10 distinct jobs fail at the same separable judgement, then require independent paired evidence before adoption.

Kernel or caller changes thresholds via decider settings; replay 2/10 with trigger 2 versus 3 and show the effective rule. Too few cases: keep the current node.

### E. Tree back to text

Stage 2: on a quiet supported tree, rebuilding reproduces parent/id, normalised target, cwd, env names and supported extension changes, with omissions explicit.

Show a diff against the last build: `+ team/bob (origin unknown)` or `+ worker/checker (grown run 17, reason ...)`, including descendants. Never silently replace the original text.

### F. Five readings

Review seconds and asks; ledger tokens and priced USD; wall seconds including waits; size/cycles/body changes plus reviewer judgement; whole-job passes with Wilson interval and separate refusals.

With USD null, default allow bounded evidence collection and judge the exam, but keep `old` for adoption. Caller supplies a dated provider tariff approved by the spending owner. Test replay with and without it; no invented zero.

### G. Path

Proposed scratch commands, not installed names:

1. **M** `./trial one parser module` — request, call and readings; one cheap company agent, guarded tests, control comparison and status.
2. **M** `./trial tree team.md` — target and reverse; build, decl checks, hand addition, read, rebuild and visible gaps.
3. **M** `./trial compare cases` — decision interface; paired unseen jobs, uncertainty and second decider replay.
4. **L** `./trial grow worker` — unchanged parent claim; measured extraction, trust charge, stale proposal rejection and rollback.

### H. Stop rule

If the stage 1 control passes the same exam with no more review and repair time, and the agent contributes no useful boundary decision, stop growing the Python compiler. Still run the small stage 2 tree proof; do not fund a network merely to automate moves.

### I. Bin 4

None. A local trial script name in a thinking folder is a working detail, not a public command requiring his naming decision.
