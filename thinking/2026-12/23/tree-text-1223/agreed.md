What fable, astra and argon agree on for turning the live tree into text: layers, depths with prices, the process as a program text, ask_agent() and its refusals, and the growth path; design only, nothing was built or run.

# Agreed

← [README](README.md)｜facts: [pack](pack.md)｜not settled by all: last section｜go-aheads: [forks](forks.md)

## 1. What the text is

One set of rows, one row per sentence, in `nodes.jsonl`. **Fixed (format):** `node, since, layer, text, mark, by, read_at, written_at, source, check`. `since` tells a restarted node from the old one; `source` is `name#hash`; unknown is `null`.

| Layer | Holds | Builds back | Goes stale |
|---|---|---|---|
| shape | which nodes, under whom | yes, by aos-C interface 5 | when a node comes or goes |
| settings | source, cwd, env names, extensions; also tools, model, timers | the first four yes; the rest is only listed | when its hash changes |
| purpose | three lines kept apart: assigned, observed, said by itself | no | with its source |
| state | running, busy, goal | no | at once |
| past | a bounded slice, summarised | no | at once |

- **Purpose cannot be looked up**: no node stores one. Each purpose sentence is somebody's claim, so it carries a mark: `program`, `model`, `self` (the node), `user` (he confirmed it). A system text is its creator's words, not the node's.
- **Three views of the same rows**, reader's choice (`--view`): him (one line per node, equal ones folded, doubts first; the default), a joining agent (its neighbourhood), a builder (blueprint and gaps only). Describing lines are never built.

## 2. Depth: five rungs

| Rung | Reads | Model tokens, 45 nodes | Permission |
|---|---|---|---|
| 0 | name, place, kind, state | 0; 0.1-0.2 s | none |
| 1 | settings, tool names, sizes, groups of equal system text; by a local program that prints no contents | 0; seconds not measured | building it |
| 2 | system text, by a model, once per group | at most 35k-43k | go-ahead |
| 3 | last 8 KB of history, 2 KB of mail, by a model | 73k-94k more | go-ahead |
| 4 | the agent itself | about 67k-145k hidden in each asked agent; all 33: 2.2M-4.8M | go-ahead, per node |

Default: rung 1. Caller changes it with `--depth`; the header shows it; the test is rung 0 against 1 on one scratch tree. The whole tree read once by one agent would be 3.9M-5.2M. The big saving is bounding what is read, not a cheaper model.

Arithmetic: rung 2 = 95,530 bytes / 4 to 3, plus 36 answers of 300. Rung 3 = 249,483 bytes / 4 to 3, plus the same. Prompts are extra, perhaps 500 a call (assumed).

## 3. The process, as text

```text
describe-tree <root> into <out>: say what each node is for.
May spend: 60k tokens, 900 s, 0 live asks, 0 questions to the user. May write: <out> only.

1. nodes = list_nodes(root)
2. For each node: s = read_settings(node).            sizes and hashes, never contents
3. groups = nodes with equal system text and tools.
4. Print the estimate for the steps below. Stop if its high end is over what is left.
5. For each group: assigned = describe(system text, tools), at most 300 tokens out.
6. For each node marked unclear: observed = digest_history(node, 8 KB, 2 KB).
7. For each node still unclear, while live asks are left:
     said = ask_agent(node, "What are you for, who sends you work, what do you write?")
8. check(node): a tool or folder it names that the settings lack: "not corroborated"; keep both.
9. merge(): rows into the chosen view; the header says what was not done, and why.

If a step is refused for one node: keep what is there, mark it, go on. Do not resend.
If 5 in a row are refused by the same kernel: drop that step for the rest.
If step 1 or writing <out> fails: fail the whole.
Worked if every node has a line, every sentence a mark and a time, and the shape builds back.
```

**The text does not say who does a step.** A names file beside it binds each name to a program, a model call or an agent. That is why it is neither a rigid program nor "just let an agent do it": the order, limits and refusals are plain to read, while any step can be judged by an agent today and done by a program tomorrow.

| Step | Today | Cost | Reports |
|---|---|---|---|
| list_nodes | program | 0 | nodes, gaps |
| read_settings | to be written | 0 | fields, sizes, hashes, what it could not read |
| describe, digest_history | one model call each | tokens, booked exactly by a `--from` tag | text, sources, assumed |
| ask_agent | `agent ask --queue` | hidden in the asked agent, estimated | answer or refusal |
| review | him | his seconds | what he ticks |

- **Before:** do the free steps, then price the rest from real sizes. The range is a forecast with its assumptions printed. It promises nothing.
- **Cap:** no one-shot call starts unless its input plus its `--max-tokens` fits what is left. A live ask cannot be capped, so under a hard cap the text itself refuses it.
- **After:** one call row each (aos-C interface 3); the booked figure is printed beside the forecast.

## 4. ask_agent()

- **Default: off.** Two kinds of asking must not be confused: `live` asks the agent itself; `fresh` starts a throwaway worker on material you hand it. Only `live` gives a `self` sentence. `fork` is a third way, not built here.
- **What a live ask costs the agent:** it re-reads its whole context, and question and answer stay in its history.
- **Not asked by default:** human desks, remote doors, stopped, paused or busy agents.
- **Worth it** only when cheaper rungs left the node unclear and what is missing exists only in its conversation.
- **Checked** against its tool list, folders and ledger. A mismatch is shown, not settled.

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
| + tool 2 | program reads settings, returns no contents | 85% of the bytes are fsm history | created: `read_settings/claim.json` | 24k-32k in for the agent |
| + sub-task | a temporary call per group; agent keeps the unclear ones | a refusal or error loses one group, not the run | created: `describe/claim.json` | at most 35k-43k, on a cheap model |

Only the sizes and the 0.1 s were measured; the moves are a plan. What decides a move is not fixed: aos-C's decider and thresholds (10 matching cases; 3 of 10 failures), changeable, and adopting spends trust. "Is the new description as good?" goes to compare-noq-1223. On the real tree the tools come first, because contents may not reach a model without his yes.

## 6. Never, or unwise

Never in the text: words of history or mail, env values, secrets, CLI transcripts. Unwise: acting on the text without looking at the node; feeding a node its old description; more than one screen by default.

## 7. The host chose, where they differed

| Point | Chosen | Otherwise |
|---|---|---|
| refusal kinds | five, one per different next move | astra, argon: busy and limit as one; fable: no `invalid` |
| "taken, not answered" | outcome `stopped` plus `left_behind` (message id): no new outcome word | argon: a new outcome `pending` |
| when to stop | fewer than 5 nodes he marks unclear on the rung 1 page (fable) | astra: three lookups in two minutes; argon: 60% useful sentences |
| a purpose line written at creation | feeds this work, does not replace it; a separate proposal, later | all three agree |
