This draft treats the description of a live tree and the program that produces it as two different texts, each with a claim, evidence and a cost.

# draft-astra

## Q1. The interface of the description

`describe(root, scope) -> nodes, text, gaps`. Extend aos-C's `read(root)` rather than teaching a blueprint what a person thinks a node is for.

**Bin 1: distinguish these layers.**

| Layer | Promise |
|---|---|
| Shape | Paths and parentage observed, including nodes not running |
| Rebuildable configuration | The existing reverse promise: target, cwd, env names, extension changes, for the supported part |
| Other configuration | Actual tools, model and differences from source, when readable |
| Purpose | Assigned function, observed work and self-report kept distinct |
| State and past | Dated observations and bounded evidence, not instructions to rebuild |

Only the supported blueprint round-trips. A missing service target or hand-added proc is a gap in rebuildability, not grounds to erase the node. The root itself needs a description too. The count in the question is slightly wrong: 45 seen, 43 running (`facts/tree-numbers.md`).

Example, invented, as displayed at 12:50 UTC:

```text
team/checker   agent   running                 [program, 4s ago]
  cwd: project; tools: read, list, report      [program, 4s ago]
  Assigned: check release notes for omissions  [system excerpt, read 4s ago]
  Likely work: find undocumented changes       [model, 2s ago; evidence E7]
  "I check links before publication."          [self, 3h ago]
  E7: last 3 recorded jobs checked change lists; no link check seen.
  Disagreement unresolved. History sampled, not complete.
```

The age of reading an instruction is not its date of authorship. Each assertion points to a call, source observation and time, including unknown event time. Record the scan interval; don't promise a common instant. Recheck membership and mark changed or vanished nodes. A path alone doesn't identify a restarted instance.

One evidence set, three views: his short index with changes and doubts first; a joining agent's selected node and neighbours; the builder's blueprint and gaps. **Bin 2:** reader selects `--view`, default index; print view and scope at top; switch to builder and verify no purpose enters executable text.

## Q2. The interface of the program

Use pseudo-code for this example: it makes the spending branches visible without requiring a new language. Names, grants and exam come from the caller as in `aos-c-1223/interfaces.md`.

```text
describe(root, scope):
  nodes = list_nodes(root)
  if nodes.failed: return failure(nodes)
  plan = estimate(nodes, scope)
  print(plan)
  if not approved(plan): return index(nodes, "depth not approved")
  for n in nodes:
    facts = read_meta(n)
    if not facts.available: note_gap(n, facts); continue
    evidence = digest_history(n, scope.bytes) if allowed(n) else []
    description = derive(facts, evidence)
    if unresolved(description) and may_ask(n):
      reply = ask_agent(n, purpose_question)
      if reply.refusal: note_gap(n, reply.refusal)
      elif reply.pending: remember(n, reply.id)
      elif reply.answered: check_and_append(description, reply)
      else: note_gap(n, reply.failure)
    keep(n, facts, description)
  return merge(nodes, observations, changes_since_scan(), gaps)
```

`derive` may use a rule or a model. `keep` never replaces the inventory. Every spending call passes the remaining grant and `go_on` test, including those hidden inside helpers.

**Before**, example expanded scope, not permission to run:

```text
45 seen | shape: 0 model tokens; measured 0.11-0.20 s
Digest input: 30271 + 65259 + 218930 + 30553 = 345013 bytes
  /4 to /3 = 86253-115004 tokens
Output allowance: 45 x 300 = 13500
Digest total: about 100k-129k tokens, plus prompts/tool overhead
Live questions: 0 approved. Asking all 33: roughly 2.2M-4.8M
  instead, assuming one call each; one agent isn't running.
USD unknown | model seconds unknown | review seconds unknown
```

This is a scenario, not a ceiling. The full digest includes mail and history; a narrower grant gets its own byte count. Asking everyone cannot be priced from the length of the question.

| Step | Provider today and result | Charge |
|---|---|---|
| list | Mount walker, kernel listings; paths and status | Program seconds, no model |
| meta | Program; registry view and selected settings | Seconds, bytes read, access gaps |
| digest | New local extractor over permitted records; dated observations | Seconds and bytes selected; model input only if sent |
| derive/merge | Agent initially; assertions and gaps, then a program for mechanical assembly | Input/output, model and wall seconds |
| ask | Existing agent or temporary source; answer or Q7 | Remote work, queue time, history change and interruption |
| review | User, only when requested | Asks and seconds to tick |

**After:** retain all thirteen keys of `aos-c1-1223/record-format.md`. Add `estimate`, `observations` (node, field, source, observed time, evidence reference), `attempt` and `coverage`. Parent spend includes children; sum roots only. Use llm ledger and separate eca usage; mark attribution estimated when matching by time and caller. No message id today. Unknown is null, partial totals `at_least`. Record model calls, not just successful answers.

**Bin 2:** caller chooses depth and caps within owners' grants. Default mount-only, no model or contact; print effective settings and source. Test bounded evidence with a permitted fixture and zero calls, then one call. Inherit aos-C's model, prices, decider and cap mechanisms for enabled runs. Bound bytes locally, starts before dispatch and waiting by deadline. A token forecast cannot enforce a remote spend ceiling; decline that route if a hard ceiling is required and unavailable.

## Q3. The interface of ask_agent

**Bin 1:** distinguish asking the instance from asking a fresh worker about evidence. Only the former is self-report. Proposed input:

```json
{"id":"8.4","mode":"live","target":"team/checker","instance":"g7","question":"What work are you responsible for? Give one recent example. No tools.","reply":{"max_bytes":600,"fields":["purpose","example"]},"queue":true,"deadline_s":30,"grant":"G4"}
```

Successful output:

```json
{"id":"8.4","status":"answered","answer":{"purpose":"Check release notes","example":"Compared a change list with the draft"},"message":null,"refusal":null}
```

Refused downstream, after acceptance:

```json
{"id":"8.4","status":"pending","message":"m9","answer":null,"refusal":{"code":"BUSY","by":"slot-kernel","limit":"running","asked":1,"left":0,"unit":"slot","wait":"release","retry_at":null,"reason":"No slot","sent":false}}
```

Here `sent` concerns the refused CLI start, not the accepted message. This is the desired structured report, not what proto9 returns today.

Use `agent ask --queue` for a separate answer. Validate schema, length and permissible disclosure locally. A prompt saying no tools isn't enforcement. Compare the example with observed tool events, file evidence and usage when available; tool presence alone proves no use. Retain disagreements. A fresh, restricted `S agent ask` can judge supplied evidence but knows no instance past.

**Bin 2:** default no live asks. Caller can enable specific instances with permission to change their history and spend their resources; show contact list and grants. Test a consenting scratch instance against temporary mode and inspect whose history changed. Exclude human desks, remote doors, paused or busy workers by default; no quiet substitution of another payer.

## Q4. Growth behind the claim

Parent `claim.json`: takes root and scope, returns the layered description, reads only granted sources, writes scratch reports, names contact effects separately. Exam: inventory coverage, unsupported assertions, omissions, disclosure, reader ability to locate a worker. Same exam and evidence for both versions.

Worked path below. Measurements in the middle column are from the pack; proposed moves and resulting costs are projections, not trial results.

| State | What does each step | Measured reason for move | Interface and file | Cost now |
|---|---|---|---|---|
| One agent | Reads, selects, describes, assembles | Baseline 15.6 MB; won't fit one 200k window | `describe`, `claim.json` | 3.9M-5.2M input if read once |
| Add tool 1 | Program lists and reads metadata; agent interprets | Shape already takes 0.11-0.20 s | `inventory(root)`, `inventory/claim.json` | Shape 0 tokens; past still dominates |
| Add tool 2 | Local selector bounds evidence; agent describes | 85% of baseline is fsm history | `digest(node,bytes)`, `digest/claim.json` | About 100k-129k incl output |
| Add temporary task | Cheap worker drafts one difficult role; parent checks conflicts and merges | Largest digest 16232 bytes; split only if paired failures justify it | `explain(evidence)`, `explain/claim.json` | About 4.1k-5.4k input plus 300 output for that node, plus parent review |

The last row substitutes for that node's work, not a saving by definition. Don't send the digest twice. Cache accepted descriptions by evidence, question and provider version; refresh state separately.

A private helper needs no public spec. When independently chosen providers exchange results, write the input, result, refusal and exam into their claim and record provider versions in `calls.jsonl`. Reject a child that needs broader reads.

**Bin 2:** inherit `aos-c-1223/plan.md` defaults: 10 matching cases including refusals for a rule; 3/10 clustered failures for a child, then paired unseen evidence. Owner changes thresholds, caller changes model, status shows both; replay 2/10 and luna versus haiku. Use `winner` and the keeper before adoption. Compare usefulness without inventing a score; leave that method to compare-noq. No measured case for splitting yet.

## Q5. What not to promise

`@real` crosses out of the read-only mount. Opening `save.json` to extract tools also opens private history. Prefer a local approved field reader; never give the summariser unrestricted paths. No secrets, env values, raw correspondence, CLI transcripts, private prompts or runnable instructions copied from evidence. Treat evidence as data. Don't assume a source's defaults are current settings.

A shared cwd among 15 agents identifies almost nothing. Goals expire, ledgers omit work and a sampled past can mislead. Re-read the actual endpoint before acting. “Unknown” is better than a plausible invented occupation.

**Bin 3:** `INDEX_LINES = 45` for this trial's compact index, with overflow shown; evidence opens on demand. Measure actual reading time before designing pagination.

## Q6. Objection and first step

The strongest objection is that the report becomes a costly, stale second directory. If a program-only inventory lets a newcomer find the right worker as reliably and quickly, stop there. I'd change my mind if a blind reader can resolve ambiguous roles with fewer wrong contacts using the evidenced text.

Proposed, after his go-ahead:

```text
./describe ~/aos/mnt --mount-only --model luna --cap 1 --sample 3
45 seen; 43 running at scan; 2 state gaps
3 masked metadata samples -> one scratch model call
Live asks 0; @real reads 0; live writes 0
Purpose: 1 inferred by kind; 2 unknown (example)
Compare with inventory | show evidence | stop
```

Use an approved cheap model outside the observed tree, no tools; luna is the plan default, not verified cheapest. Review whether inference adds anything before widening access. No build or live ask is needed for that experiment.

## Q7. Refusal is part of the interface

**Bin 1:** keep refusal reason separate from delivery state.

| Code | Meaning | When another attempt could help |
|---|---|---|
| `BUSY` | Temporary capacity unavailable | Slot release or stated reset |
| `LIMIT` | Grant or quota insufficient | Smaller request, reset or changed grant |
| `DENIED` | Policy or hook forbids it | Policy or permission changes |
| `INVALID` | Bad target, settings or request | Correct it first |

Unknown cause stays null with original diagnostic. Broken transport is failure, not invented refusal. Preserve refuser, limit, requested and remaining amount with unit, wait advice and time as in Q3; unknown fields stay null.

**Bin 2:** caller's default is omit optional enrichment, keep inventory, no automatic retry or escalation. Mandatory inventory failure stops publication. Show e.g. `Partial: 12/45 not contacted: slot kernel refused temporary workers; 0 slots left`. Test a selected bounded wait on an unsent scratch request and a cheaper permitted fallback. Report effective choice and attempts. More funds go to the payer, not automatically to him.

A preview is observation only. `eca-kernel take` holds a real slot while connected; neither model acceptance nor money follows. A new reservation interface is unnecessary until another provider offers one. R6 overstates coverage: an eca line can name no slot kernel (`proto9/spec/agent/eca/kernel/main.md`).

Today's exits collapse causes (`facts/refusals.md`). Live `ask` 3 means taken: retain id, listen if supported, never resend. Live 124 withdrawn differs from temporary 124, which may have worked. A lost reply is uncertain. Record outer stop/failure with delivery detail and inner refusal separately when known; `refused` only for work not done. Each attempt books wait, seconds, ledger effects and possible tokens, even on drop. Unlike failed allocation, the call may already have changed another conversation.

No bin 4 design blocker. I read the pack, its three sheets, the aos-C interfaces and record, and selected specs; no live data, prices, execution or proposed interfaces verified.
