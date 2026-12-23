Fable's first draft for tree-text-1223: how the live tree becomes text by a process that is itself a text with priced calls; design only, nothing run or built.

# draft-fable

**Where I read differently.**
- R1, R3: purpose cannot be read; no node stores one. Each purpose sentence is a claim: whose, from what, how old.
- R2: the big cut is bounding (3.9M-5.2M to about 100k), not a cheaper model; without prices "cheaper" is only an order (compare-noq-1223).
- R4: "computed" is too strong. Before: a range from byte counts. After: a one-shot call is booked exactly if tagged with `--from` (not tested); a live ask is not.
- Pack 4.1 understates a live ask: question and answer stay in the asked history for every later round; without `--queue` a busy agent answers with its running round's reply.

**aos-C interfaces reused, and where short.**

| Interface | Short by |
|---|---|
| 5 back from a tree: shape, config | history, goals, state are "never in the text". True for the part that builds; add: describing lines may stand beside it, and `build` skips them |
| 3 call row: every step, refusal, estimate | `refused` means the callee lacked something and did nothing; a kernel's no has other fields and may follow spending: extra key `refusal`. No outcome for "taken, not answered": `stopped` plus `left_behind`. `origins.lines` assumes lines: the slice goes in the name (`history[6841-6853]#hash`). A range: `estimated` plus `spent_max`. Payer: `paid_by` |
| 2 claim: each step, the grant | `limits` lacks names for spending in others: `asks_live`, `asks_user`, `tokens_asked` |
| 4 decide: `go_on` before each paid call | new readings `nodes_done`, `nodes_refused`, `next_tokens_high`. What follows a refusal is the text's to say (Q7) |
| 1 the text | enough |

**Bins.**
1. The source mark on every sentence; the `refusal` object and its four kinds; the header count of what was not done; "describing lines are never built"; an ask lists the asked node in `touched`. The kernels' own structured refusal is proto9's bin 1; until then the adapter reads English and says `guessed`.
2. The table, and the view (aos-C's `--view`, default `him`). Every value in force is printed in the output's header.
3. Constants: answer 300 tokens; the question; 1 retry. Not yet: fork and fresh-source bindings, prices, a purpose field in the node, a ledger message id.
4. None. Three go-aheads: a model reads real system texts; one reads real history and mail; any live ask.

| Open point | Default | Chooser | Test |
|---|---|---|---|
| steps | shape, config | caller `--steps` | add `history` |
| digest bound | 8 KB history, 2 KB mail | caller `--set` | 2 KB |
| model | cheapest served | caller `--model` | another |
| ask binding | none; `live --queue` once `asks_live` > 0 | whoever pays, in the grant | fake agent in scratch |
| who may be asked | idle fsm, eca agents | caller `--ask-kinds` | a paused one: `not_there` |
| on refusal | skip, mark, go on | the text, a line per kind | scratch llm kernel, tiny limit |

## Q1 The live tree as text

One node (invented), long view:

```
notes/clerk: fsm agent, running, idle  [P 12:48]
 built from src/fsm-text, model luna, cwd shared by 15  [P 12:48, builds back]
 own words: goal "keep the day index in order"  [N, set 12-21]
 purpose: Files incoming notes per line, answers lookups from two leads.
   [M luna 12:49, from system text #3f2a91c0, unchecked]
 lately: 3 rounds since 09:10, all from one lead; wrote 2 files under wf/
   [M luna 12:49, from history 6841-6853; P: both files in its records]
 not read: mail bodies, env values, CLI transcript  [P]
```

P = a program read it. M = a model wrote it from the named source. N = the node's own words (goal, system text, an answer). U = he confirmed it. Times: when the source was read.

Layers:
- shape (P): builds back (interface 5).
- config (P): target, cwd, env names, ext build back; later tools, timers, a changed llm line are only listed. Stale when its hash changes.
- purpose (M, N, U): describes only; stale with the config hash.
- state (P), past (M, bounded slice): describe only; stale at once (0.1 MB a minute).

One set of rows, three views; one text does not serve all. `him`: a line per node, equal configs folded (how many: unverified), Chinese, one screen. `agent`: the blueprint. `joiner`: its kernel's children and how to reach each.

## Q2 The process as a program

```
describe-tree <root> into <out>: say what each node is for.
May spend: 150k tokens, 900 s, asks_live 0, asks_user 0. May write: <out> only.
1. nodes = list_nodes(root).  (program)
2. For each node: meta = read_meta(n).  (program; never returns history)
3. Print the estimate for 4-6 from the sizes. Stop if its high end is over the grant.
4. For each agent: purpose = digest_config(n).  (one cheap model call: system text, tools, goal)
5. For each agent: lately = digest_history(n, 8 KB, 2 KB).  (one cheap model call)
6. While asks_live is left, for each agent whose purpose is unknown or contradicted: ask_agent(n, Q).
7. check(n): a sentence naming a tool or folder that meta lacks is marked "contradicted"; both stay.
8. A step refused for n: write the row, mark n "not <step>: <kind> by <who>", go on. Never resend.
   no_room with retry_after inside the seconds left: wait, try once.
   list_nodes refused, or <out> not writable: fail the whole.
9. merge(): rows to text in the asked view; the header says what was not done and why.
Worked if: every node has a line, every sentence a source and a time, the shape part builds back.
```

Prose, one call a line: an estimate needs only call, set and bound, and the set is known after free steps 1-2. The estimate is a partial run: do what is free, price the rest. Cheap steps first: a refused dear step loses refinement, not the node.

```
estimate (steps 1-2 done: 45 nodes, 0 tokens)
digest_config   <=36 calls  24k-32k in, <=10.8k out
digest_history  <=36 calls  62k-83k in, <=10.8k out
ask_agent       0           (33 would be 2.2M-4.8M, in the asked agents)
total           <=72 calls  108k-137k tokens, usd unknown; grant 150k: fits
assumed 3-4 bytes a token; cache, prompt overhead, his review time not counted
```

Arithmetic: (30271 + 65259) / 4..3; (218930 + 30553) / 4..3; 36 x 300 out, twice. 8k over the pack's (c): two calls a node, so the config sentence outlives the history.

Cap: the claim's `limits`; a child gets a part; `go_on` sees `next_tokens_high` before each paid call. Booked: a row per call, from the ledger by tag; a live ask by the asked agent's ledger change in its time window, `estimated`.

## Q3 ask_agent()

```json
{"call": "ask_agent", "node": "notes/clerk", "via": "live", "queue": true,
 "question": "In 3 sentences: what are you for, who sends you work, what do you write? Use no tools.",
 "answer_max_tokens": 300, "grant": {"tokens_asked": 200000, "seconds": 600}}
```
```json
{"outcome": "done", "answer": "I file notes ...", "cut": false,
 "touched": ["notes/clerk: history +2"], "paid_by": "llm kernel, on the asked agent", "estimated": true,
 "spent": {"model_calls": 1, "tokens_in": 131000, "tokens_out": 180, "usd": null, "seconds": 41, "asks": 0},
 "checked": "3 of 3 tools named are in its list", "refusal": null}
```
```json
{"outcome": "refused", "answer": null, "refused": "no eca slot: 4 of 4 held",
 "refusal": {"kind": "no_room", "by": "eca kernel", "limit": "slots", "asked": 1, "left": 0,
  "retry_after": null, "sent": false, "guessed": true, "raw": {"exit": 1, "text": "no eca slot: ..."}},
 "spent": {"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "usd": null, "seconds": 2, "asks": 0}}
```

- Bounded: the caller cuts the answer (`cut`); "use no tools" cannot be enforced.
- Checked: tools named against the tool list, folders against cwd and records. A contradiction is shown, not settled.
- Cost to the asked: its context read once (fsm mean 126k-133k, as much as digesting the whole tree), two entries kept for good.
- Not allowed: human desks, remote doors, paused or stopped agents; never without `--queue`. Default: not called.

## Q4 Growth

| State | Who does what | Measured reason to move | Interface that appeared | Cost now |
|---|---|---|---|---|
| 0 agent only | one agent with file tools | - | `describe-tree/claim.json` | not measured; ceiling 3.9M-5.2M |
| 1 + tool `list_nodes` | program: shape | same result each run, 0 tokens, 0.11 s | brought in: interface 5 `read(root)`, named in the names file by the text | shape 0 |
| 2 + tool `read_meta` | program: config, sizes, hashes | history is 85% of the bytes; a tool that never returns it rules out reading all | created: the node sheet, `read_meta/claim.json` | 86k-115k in, in one context |
| 3 + sub-task `digest_history` | a temporary one-shot call per node, no node left behind | largest node 16,232 bytes: fits the cheapest model; a refusal loses one node | created: `digest_history/claim.json`, limit 1 call | 108k-137k, <=72 cheap calls |

What decides: the plan's thresholds (10 cases; 3 of 10) and the decider's `winner` on one snapshot; adoption spends trust; comparing two descriptions is compare-noq-1223's. A thing is named when a second caller needs it, and is a promise once two parts read it.

## Q5 Impossible or unwise

- Never in the text: history or mail word for word, env values, key file names, tool inputs. A digest may leak them, hence the go-ahead.
- Stale at once: state, "lately". Length: one screen for him; the long form is for lookup.
- Trust: a fluent M sentence reads like a fact, so the mark stays in the short view. Nothing acts on the text. Never feed a node its old description: it returns as "own words".

## Q6 Objection and first step

Objection: whoever started a node knew what it was for, and the tree kept none of it; rebuilding that from traces costs tokens every pass and can be wrong. A line given at creation is better. I would change my mind if the step below gives sentences he ticks for most nodes.

```
$ ./tree-text ~/aos/mnt --steps shape,config --model haiku   (proposed, not built)
estimate: <=36 calls, 24k-32k in + <=10.8k out = 35k-43k tokens, usd unknown. go? y
read 12:48-12:49: 45 nodes, 36 from config, 9 by program, 0 asked, 0 refused
notes/clerk  Files incoming notes per line ...  [M haiku, system text, unchecked]
spent 39,800 tokens (estimate 35k-43k), 52 s; rows in out/calls.jsonl
```

The model call goes through a scratch llm kernel: no order to the live tree, a clean ledger, a staged refusal (not verified that it reaches the model).

## Q7 Refusal

| Kind | Who, why | Retry |
|---|---|---|
| `no_room` | a kernel's limit: llm limit, eca slots, input too big | after `retry_after` if given; too big: shrink |
| `forbidden` | a hook, a holder's drop, the grant itself, a kind not askable | no; ask who set it |
| `not_there` | stopped, paused, unreachable, screen open | not by this process |
| `pending` | taken, not answered (today's 3, 124, 125) | never; it may still answer, and cost |

An upstream error is `failed`, not a refusal.

- (ii) Default: skip, mark, go on. Asking the payer or him is never automatic: the last line prints the grant to add. Header: "12 of 45 not digested: no_room, llm kernel, 'out all day', resets 00:00Z".
- (iii) A look (`limit ls`, `llm queue`) promises nothing. Only eca `take` reserves: a slot, not tokens or an answer, and it holds what others wait for. So: call, and take a no as normal.
- (iv) Fixed: `kind, by, limit, asked, left, retry_after, sent, raw`. Today: no JSON; llm 5 mixes limit, hook, drop; agent 3 mixes refused, parked, running; eca's codes all become 1.
- (v) Each refused try is a row: `seconds` is the wait, tokens 0 if `sent` is false, else unknown. Retries are sibling rows with one input hash.
- The comparison breaks: a no can follow spending or a long wait; "taken, not done" is a third state; a retry writes history twice; the refuser may be a person.
