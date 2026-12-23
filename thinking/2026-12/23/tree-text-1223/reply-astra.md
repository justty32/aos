This is astra's cross-reading of fable and argon and final position on the tree description, its cost and its refusals.

# reply-astra

## To fable

- **Layers:** Agree on one evidence set and three views. Disagree that a system instruction or goal is necessarily the node's own words. Someone else may have supplied it. Preserve authorship when known; otherwise mark it as an assignment read by program.
- **Depth:** Changed my mind about stopping at the mount. The window's ruling permits a useful local settings reader without handing the file to a model. But your first run still needs permission for real system text. Equal instructions are worth counting locally before paying to interpret them separately.
- **Estimate:** Agree on pricing after the free steps and on tagging one-shot calls. Disagree with printing "150k: fits" while excluding overhead. Two calls per node are worth trying for reuse across scans, not yet worth making the default.
- **Ask:** The ledger cannot show a breach of "use no tools" (`facts/mechanisms.md:44`); it records usage, not tool events. A tool absent from today's list may have been used yesterday. Report missing corroboration, not contradiction, unless evidence covers that time.
- **Refusal:** Disagree on `pending` as a refusal. A paused agent queues the request; live 124 withdraws it, 3 keeps it, 125 leaves delivery uncertain (`facts/refusals.md:29`, `:30`, `:78`). Don't assume two permanent history entries or a safe retry from elapsed time alone.
- **Growth:** Agree with assembling cheap facts first. A second caller is evidence of reuse, not a prerequisite for a promise between a caller and an independently replaced worker.

## To argon

- **Layers:** Agree on keeping cards apart from the blueprint. Goal belongs to current work, not configuration. Two goals don't establish two known purposes. An agent can also be a kernel: checking kernel kind first can hide the agent.
- **First run:** Disagree with reading tails into a model before seeing which roles are unclear. No permission for that yet. Use `kernel ls -j` for env names rather than opening a registry containing values (`facts/mechanisms.md:15`, `:29`).
- **Measurements:** Your 3 path mistakes, 25k copying tokens, paired cheap-model tie and 18-second result aren't measurements in this line. Only shape time was measured. The 85% is a share of bytes, not measured tokens. Keep proposed trials separate from observations.
- **Ask:** Agree to separate callee work. But `--queue` isn't `on_busy:refuse`; checking status beforehand races. A live response cannot be capped at generation by `ask_agent` today. A slot refusal after acceptance isn't an untouched live request (`facts/refusals.md:24`, `:26`).
- **Refusal:** A queue wait is not a refusal. HTTP 429 arrives after dispatch with unknown usage; a broken table is a failure, not bad caller input (`facts/refusals.md:11`, `:17`). Agree on bounded retry as an available policy, not the default.
- **Growth:** Disagree that a local promise waits for `proto9/spec/` and a declaration check. Publishing it there is a separate decision; batching is a worker choice.

## Positions

**A. Layers and marks.** Shape, configuration, purpose, current state, bounded past. One assertion has node/instance, layer, value, source mark, evidence reference, observation time and event time if known. Marks P program, M model, N node's own words, U confirmed by him; confirmation links to the original assertion.  
One set of rows, three views: review index by default, joining agent's neighbourhood, builder's supported blueprint and gaps. Reader chooses; render all three and check that descriptive claims never enter the rebuild.

**B. Depth ladder.** 0 mount: names, place, kind, state; zero tokens, measured 0.11-0.20 s. 1 local settings, counts, sizes and grouping: zero tokens, time unmeasured, local allowlist. **Default and first step: 1.**  
2 approved settings/system to model: 24k-32k input, up to 10.8k output for 36 calls. 3 separately approved history/mail tails: combined 86k-115k input, 13.5k output allowance. 4 interviews: separate grants, 2.2M-4.8M for all 33 hypothetically.  
Caller selects depth within permissions; print effective rung. Test 0 versus 1 on the same fixture. Yes, show the program-only result: which roles can settings distinguish, and which remain indistinguishable?

**C. Refusal.** `capacity` (slot or quota), `denied` (grant or policy), `unavailable` (target explicitly not accepting), `invalid` (request needs fixing). Fields `code,by,limit,asked,left,unit,wait,retry_at,sent,reason`; unknowns null.  
Taken without answer is a delivery state, not a refusal. Upstream failure is failure. Keep an inner refusal beside the outer delivery state; don't infer either from an ambiguous exit.

**D. Call row.** Add only `refusal` (C) and `delivery:{state,id}` when applicable. Drop my `estimate,observations,attempt,coverage` keys: refer to the plan and cards through `input,output`, use row ids for attempts and derive counts.  
Book separate callee rows under the ask, including estimated or unknown spend; parent includes children. Name payer in the grant, history effects in `touched`, uncertainty in `gaps`. A caller ending its wait records `stopped`, not a fictitious completed answer.

**E. ask_agent.** Off by default. Modes: fresh worker on supplied material, live `--queue`, fork with separate permission to create a proc and copy context. Caller chooses within grants; test all three on scratch and inspect effects. No human desks, remote doors, stopped, paused, busy or parked targets by default.  
A live ask is worth its estimated 67k-145k hidden tokens on average only when the instance knows something material to the next decision that approved evidence and a fresh worker cannot supply.

**F. Refusal path.** `on refusal: keep earlier layers; mark the missing step; continue; retries 0`. Fail if inventory or required output fails. Caller can select one bounded retry for a known unsent capacity refusal; inject one and count the rows.  
`Partial: 12 of 45 nodes lack a digest: slot kernel refused capacity, 0 slots left.` For accepted asks say `12 accepted, answers pending`, never `12 not asked`.

**G. Interfaces.** Name a step when its provider can change independently. Bring in an existing promise by binding its name beside the text; create a missing one in the step's `claim.json`. It becomes a promise when caller and provider rely on the same inputs, effects, results and exam.

| State | Who does what | Reason to try | Interface | Cost |
|---|---|---|---|---|
| Agent only | Agent selects, interprets and writes | Full input 15.6 MB | `describe/claim.json` | 3.9M-5.2M input if read once |
| Tool 1 | Program inventories and extracts permitted settings | 13.3 MB fsm history plus system; avoid exporting it | Bind `read(root)`; extend in `inventory/claim.json` | Inventory 0 tokens |
| Tool 2 | Program groups settings, assembles cards and gaps; agent handles unknowns | 15 agents share cwd; measure remaining ambiguity | `merge/claim.json` | Index 0 tokens; interpretation extra |
| Temporary task | Fresh worker explains one unresolved role from approved evidence | Only if repeated failures justify splitting | `explain/claim.json` | Up to 16,232 sampled bytes in pack; about 4k-5.4k input plus reply |

These are prospective moves. Keep the plan's replay and adoption tests; measure missed roles and review time before adopting a split.

**H. Estimate.** Yes: do granted zero-model steps, then price the rest. The range describes a stated byte sample and assumptions, not a guaranteed bill. Enforce starts, local bytes and waiting time; `--max-tokens` bounds output where supported, not live agent work.  
Tag each one-shot `--from` uniquely to book its ledger row; unknown usage stays unknown. Caller selects model and sees route and price basis. Test luna against haiku on permitted material; a free shared local slot isn't free of interruption.

**I. Purpose at creation.** Feed it in. Tell him: write one line when starting a node if you know why it exists. Show that assignment before any inference, with author and date. It saves reconstruction but doesn't establish present work or explain drift.

**J. Objection and stop.** A costly describer may merely reconstruct worse versions of those creation lines. Give him three ambiguous lookups and the program-only index. If he finds all three correctly within two minutes, stop there. Otherwise identify exactly which missing distinction a deeper trial would test.

**K. Bin 4.** None. Go-aheads in order: build and run the local reader; send selected real settings/system text to an approved model; widen to selected history/mail; permit a named live interview or fork with its own effects and payer. Stop at the first sufficient rung. No live inspection or execution in this review.
