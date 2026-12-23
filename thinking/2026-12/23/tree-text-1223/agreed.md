What fable, astra and argon agree on for turning the live tree into text: layers, depths with prices, the process as a program text, ask_agent() and its refusals, and the growth path; design only, nothing was built or run.

# Agreed

← [README](README.md)｜facts: [pack](pack.md)｜first step and defaults: [first-step](first-step.md)｜go-aheads: [forks](forks.md)｜where the three differed: [README](README.md)

## 1. What the text is

One set of rows, one row per sentence, in `nodes.jsonl`. **Fixed (format):** `node, since, layer, text, mark, by, read_at, written_at, source, check, call`. `since` tells a restarted node from the old one, `source` is `name#hash`, `call` the id of the call row that made it; unknown is `null`.

| Layer | Holds | Builds back | Goes stale |
|---|---|---|---|
| shape | which nodes, under whom | yes, by aos-C interface 5 | when a node comes or goes |
| settings | source, cwd, env names, extensions; also tools, model, timers | the first four yes; the rest is only listed | when its hash changes |
| purpose | three lines kept apart: assigned, observed, said by itself | no | with its source |
| state | running, busy, goal | no | at once |
| past | a bounded slice, summarised | no | at once |

- **Purpose cannot be looked up**: no node stores one. Each purpose sentence is somebody's claim, so it carries a mark: `program`, `model`, `self` (the node), `user` (he confirmed it). A system text is its creator's words.
- **Three views of the same rows**, reader's choice (`--view`): him (one line per node, equal ones folded; the default), a joining agent (its neighbourhood), a builder (blueprint and gaps only). Describing lines are never built.

## 2. Depth: five rungs

| Rung | Reads | Model tokens, 45 nodes | Permission |
|---|---|---|---|
| 0 | name, place, kind, state | 0; 0.1-0.2 s | none |
| 1 | settings, tool names, sizes, groups of equal system text; a local program, no contents printed | 0; seconds not measured | building it |
| 2 | system text, by a model, once per group | at most 53k-61k | go-ahead |
| 3 | last 8 KB of history, 2 KB of mail, by a model | at most 91k-112k more | go-ahead |
| 4 | the agent itself | 67k-145k hidden in each asked agent (a mean; one can be 10k or 200k; the eca share is assumed); all 33: 2.2M-4.8M | go-ahead, per node |

Default: rung 1. The whole tree read once by one agent would be 3.9M-5.2M. The big saving is bounding what is read. A cheaper model comes second: with no price source it only shows as an order, not a sum.

Arithmetic, 3 to 4 bytes a token: rung 2 = 95,530 bytes + 36 answers of 300 + 36 prompts of 500 (both assumed). Rung 3 = 249,483 bytes + the same again. Beyond the listing, everything is reached through `@real`, a link out of the read-only mount into the real folder: so only a program that never writes goes there.

## 3. The process, as text

```text
describe-tree <root> into <out>: say what each node is for.
Depth 2 (1 unless the caller says more). May write: <out> only.
May spend: 70k tokens, 900 s, 0 live asks.

1. nodes = list_nodes(root)
2. For each node: s = read_settings(node).            sizes and hashes, never contents
3. groups = agents with equal system text and tools.
4. Price the steps this depth allows. Stop if the high end is over what is left.
5. Depth 2: for each group, or only the listed ones: assigned = describe(group), at most 300 tokens out.
6. Depth 3: for each node on the caller's list: observed = digest_history(node, 8 KB, 2 KB).
7. Depth 4: for each node on the caller's list, while live asks are left:
     said = ask_agent(node, "What are you for, who sends you work, what do you write?")
8. check(node): a tool or folder it names that settings or ledger lack: "not corroborated"; keep both.
9. merge(): rows into the chosen view; the header says what was not done, and why.

Refused or failed for one node: keep what is there, mark it, go on. Do not resend.
Taken but not answered: mark "answer pending", keep the message id, go on.
5 equal refusals in a row from one kernel: drop that step for the rest.
Step 1 or writing <out> fails: fail the whole.
Worked if every node has a line, every sentence a mark and a time, and the shape builds back.
```

The caller's list is what he marked unclear on the page of the run before.

**The text does not say who does a step.** A names file beside it binds each name to a program, a model call or an agent. So it is neither rigid nor "just let an agent do it": order, limits and refusals are plain to read, while a step can be an agent today and a program tomorrow.

| Step | Today | Cost | Reports |
|---|---|---|---|
| list_nodes | program | 0 | nodes, gaps |
| read_settings | to be written | 0 | fields, sizes, what it could not read |
| describe, digest_history | one model call each | tokens, booked exactly by a `--from` tag | text, sources, assumed |
| ask_agent | `agent ask --queue` | hidden in the asked agent, estimated | answer or refusal |
| review | him | his seconds | what he ticks |

- **Before:** do the free steps, then price the rest from real sizes. The range is a forecast, not a promise.
- **Cap:** no one-shot call starts unless its input plus its `--max-tokens` fits what is left. A live ask cannot be capped, so under a hard cap the text itself refuses it.
- **After:** one call row each (aos-C interface 3); the booked figure is printed beside the forecast.

## 4. ask_agent()

- **Default: off.** The caller allows a number of asks. Two kinds: `live` asks the agent itself; `fresh` starts a throwaway worker on material you hand it. Only `live` gives a `self` sentence. `fork` is a third way, not built here.
- **What a live ask costs the agent:** it re-reads its whole context, and question and answer stay in its history.
- **Not asked by default:** human desks, remote doors, stopped, paused or busy agents.
- **Worth it** only when cheaper rungs left the node unclear and what is missing exists only in its conversation.

```json
{"call": "ask_agent", "node": "notes/clerk", "mode": "live", "question": "...", "max_tokens": 300, "seconds": 600}
{"outcome": "refused", "answer": null, "left_behind": null,
 "refusal": {"kind": "busy", "by": "eca kernel", "limit": "slots", "asked": 1, "left": 0, "unit": "slot",
             "retry_at": null, "sent": false, "guessed": true, "raw": "no eca slot: ..."}}
```

Refusals, his system-call comparison and today's gaps: [refusal](refusal.md).

## 5. Growth: one worked example

The rule for an interface: it gets a **name** when a second caller or a second provider needs it; it is **written** as `claim.json` beside the process; it is a **promise** once two parts that change separately rely on it. *Brought in* = an existing aos thing gets a name and a claim. *Created* = new code, new claim, own exam.

| State | Who does what | Reason to move | Interface | Tokens |
|---|---|---|---|---|
| start | one agent reads files and writes the text | - | `describe-tree/claim.json` | up to 3.9M-5.2M |
| + tool 1 | program lists nodes | same result every run, 0.1 s | brought in: `read(root)` as `list_nodes` | shape 0 |
| + tool 2 | program reads settings, returns no contents | 85% of the bytes are fsm history | created: `read_settings/claim.json` | 24k-32k in: settings 8k-10k, system texts 16k-22k |
| + sub-task | a temporary call per group; agent keeps the unclear ones | a refusal or error loses one group, not the run | created: `describe/claim.json` | at most 53k-61k, on a cheap model |

Only sizes and the 0.1 s were measured. What decides a move stays open: aos-C's decider and thresholds, changeable; adopting spends trust. "Is the new description as good?" is the question `prefer` of [compare-noq-1223](../compare-noq-1223/agreed.md). On the real tree the tools come first, because contents may not reach a model without his yes.

## 6. Never, or unwise

Never in the text: words of history or mail, env values, secrets, CLI transcripts. Unwise: acting on the text without looking at the node; feeding a node its old description. The strongest objection, shared by all three: a costly, stale second directory that rebuilds what whoever started the node already knew. The first step tests that.
