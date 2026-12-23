Fable's first draft for tree-text-1223: how the live tree becomes text by a process that is itself a text with priced calls; design only, nothing run or built.

# draft-fable

**Where I read differently.**
- R1, R3: purpose cannot be read, no node stores one. Each purpose sentence is somebody's claim (a model's, the node's, his) and must say whose, from what, how old.
- R2: the big cut is bounding, not a cheaper model: 3.9M-5.2M down to about 100k. With no price, a cheaper model changes nothing measurable; "cheaper" is an order without numbers (compare-noq-1223).
- R4: "computed" is too strong. Before: a range from byte counts. After: a one-shot call is booked exactly if it carries its own `--from` tag (from the facts sheet, not tested); a live ask is not (no message id, eca usage elsewhere).
- R6: right; add his attention as a refuser (3 human desks).
- Pack 4.1 understates a live ask: question and answer stay in the asked history and are re-read every later round; asked of a busy agent without `--queue`, the reply is the running round's, maybe not an answer.

**aos-C interfaces: reused, and where short.**

| Interface | Short by |
|---|---|
| 5 back from a tree: shape and config, unchanged | says history, goals, state are "never in the text". Keep for the part that builds; add: describing lines may stand beside it, `build` skips them |
| 3 call row: every step, refusal, estimate | `refused` means "the callee lacked something, nothing done"; a kernel's no has other fields and may follow spending: extra key `refusal`. "Taken, not answered" has no outcome: `stopped` plus `left_behind`. `origins.lines` assumes lines: put the slice in the name (`history[6841-6853]#hash`). An estimate needs a range: `estimated: true` plus `spent_max`. No payer: `paid_by` |
| 2 claim: each step, the grant | `limits` lacks names for spending in others: `asks_live`, `asks_user`, `tokens_asked` |
| 4 decide: `go_on` before each paid call | new flat readings `nodes_done`, `nodes_refused`, `next_tokens_high`. What follows a refusal is not its question; the text says it (Q7) |
| 1 the text | enough |

**Bins.**
1. The source mark on every sentence; the `refusal` object and four kinds; the header count of what was not done; "describing lines are never built"; an ask lists the asked node in `touched`. A structured refusal from the kernels is bin 1 for proto9, not this line; until then the adapter reads English and writes `"guessed": true`.
2. Below.
3. One constant each: answer 300 tokens; the question's wording; 1 retry; 5 equal refusals end a step; fork and fresh-from-source bindings; prices; a purpose field in the node; a message id in the ledger.
4. None. Three go-aheads: a model reads real system texts; a model reads real history and mail; any live ask.

| Open point | Default | Chooser | Seen | Test |
|---|---|---|---|---|
| steps | shape, config | caller `--steps` | header | add `history` |
| digest bound | 8 KB history, 2 KB mail | caller `--set` | header | 2 KB |
| model | cheapest served | caller `--model` | call row | another |
| ask binding | none; `live --queue` once `asks_live` > 0 | whoever pays, in the grant | header | fake agent in scratch |
| who may be asked | idle fsm and eca agents | caller `--ask-kinds` | header | a paused one gives `not_there` |
| on refusal | skip, mark, go on | the text, a line per kind | header | scratch llm kernel, tiny limit |
| view | `him` | reader `--view` | first line | `agent`: same facts |

## Q1 The live tree as text

One node (invented), long view:

```
notes/clerk  fsm agent, running, idle                      P 12:48
  built from src/fsm-text, model luna, cwd shared by 15    P 12:48  builds back
  tools      6, none added after start                     P 12:48
  own words  goal "keep the day index in order"            N set 12-21
  purpose    Files incoming notes per line, answers        M luna 12:49, system text #3f2a91c0,
             lookups from two leads.                         unchecked
  lately     3 rounds since 09:10, all from one lead;      M luna 12:49, history 6841-6853;
             wrote 2 files under wf/                         P: both files in its records
  asked      no (asks_live = 0)                            P
  not read   mail bodies, env values, CLI transcript       P
```

P = a program read it. M = a model wrote it from the named source. N = the node's own words (goal, quoted system text, its answer). U = he confirmed it. The time is when the source was read.

| Layer | By | Builds back | Stale |
|---|---|---|---|
| shape | P | yes (interface 5) | when a node comes or goes |
| config | P | target, cwd, env names, ext: yes. Later tools, timers, changed llm line: listed only | when its hash changes; re-check costs 0 tokens |
| purpose | M, N, U | no | when the config hash changes, or he says so |
| state | P | no | at once |
| past | M, bounded slice | no | at once (0.1 MB a minute) |

One set of rows, three views; one text does not serve all (8 lines x 45). `him`: one line per node, equal config hashes folded ("14 more like this"; how many fold is unverified), Chinese, one screen. `agent`: the blueprint only. `joiner`: its kernel's children, purpose and how to reach each.

## Q2 The process as a program

```
describe-tree <root> into <out>: say what each node is for.
May spend: 150k tokens, 900 s, asks_live 0, asks_user 0. May write: <out> only.
1. nodes = list_nodes(root).               program: path, kind, status
2. For each node: meta = read_meta(n).     program: config, sizes, hashes; never history
3. Print the estimate for 4-6 from the sizes. Stop if its high end is over the grant.
4. For each agent: purpose = digest_config(n).   one cheap model call, system text + tools + goal, <=300 out
5. For each agent: lately = digest_history(n, 8 KB, 2 KB).   one cheap model call
6. While asks_live is left, for each agent whose purpose is unknown or contradicted: ask_agent(n, Q).
7. check(n): a sentence naming a tool or folder that meta lacks is marked "contradicted"; both stay.
8. A step refused for n: write the row, mark n "not <step>: <kind> by <who>", go on. Never resend.
   kind no_room with retry_after inside the seconds left: wait, try once.
   5 equal refusals in a row from one refuser: drop that step for the rest.
   list_nodes refused, or <out> not writable: fail the whole.
9. merge(): rows to text in the asked view; the header says what was not done and why.
Worked if: every node has a line, every sentence a source and a time, the shape part builds back.
```

Prose, one call a line: an estimate needs only the call, the set and the bound, and the set is known after the free steps 1-2. So the estimate is a partial run: do what costs nothing, price the rest. Cheap steps come first, so a refused dear step loses refinement, not the node; degrading needs no code.

```
estimate (steps 1-2 done: 45 nodes, 0 tokens, 0.11 s; read_meta seconds not measured)
digest_config   <=36 calls  24k-32k in, <=10.8k out
digest_history  <=36 calls  62k-83k in, <=10.8k out
ask_agent       0           (33 would be 2.2M-4.8M, in the asked agents)
his review      1           seconds unknown
total           <=72 calls  108k-137k tokens, usd unknown, grant 150k: fits
assumed 3-4 bytes a token; cache and prompt overhead not counted
```

Arithmetic: (30271 + 65259) / 4..3; (218930 + 30553) / 4..3; 36 x 300 out, twice. It is 8k over the pack's (c): two calls a node, so config sentences are kept while the hash stands. Step 2 today is `kernel ls -j` plus a script on the save file; 4 and 5 are one-shot `llm call`s.

Cap: the grant is the claim's `limits`; a child gets a part; `go_on` sees `next_tokens_high` before each paid call; a cap stops between calls. Booked: a row per call, read back from the ledger by tag; a live ask as the asked agent's ledger change in its time window, `estimated: true`.

## Q3 ask_agent()

```json
{"call": "ask_agent", "node": "notes/clerk", "via": "live", "queue": true,
 "question": "In 3 sentences: what are you for, who sends you work, what do you write? Name tools and folders. Use no tools. Say unknown if unsure.",
 "answer_max_tokens": 300, "grant": {"tokens_asked": 200000, "seconds": 600, "retries": 0},
 "tag": "describe-tree/r12/ask/clerk"}
```
```json
{"outcome": "done", "answer": "I file notes ...", "cut": false, "at": "2026-12-23T04:49:10Z",
 "touched": ["notes/clerk: history +2"], "paid_by": "llm kernel, booked to the asked agent",
 "spent": {"model_calls": 1, "tokens_in": 131000, "tokens_out": 180, "usd": null, "seconds": 41, "asks": 0},
 "estimated": true, "checked": {"tools_named": "3 of 3 in its list", "folders_named": "1 of 2 seen"}, "refusal": null}
```
```json
{"outcome": "refused", "answer": null, "refused": "no eca slot: 4 of 4 held", "touched": [],
 "refusal": {"kind": "no_room", "by": "eca kernel", "limit": "slots", "asked": 1, "left": 0,
  "retry_after": null, "sent": false, "guessed": true, "raw": {"exit": 1, "text": "no eca slot: ..."}},
 "spent": {"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "usd": null, "seconds": 2, "asks": 0}}
```

- Bounded: the length is requested and cut by the caller (`cut`); "use no tools" cannot be enforced, a breach shows later in the ledger.
- Checked by program: tools named against the tool list, folders against cwd and records. A contradiction is shown, never settled silently.
- Cost to the asked: its whole context read once (fsm mean 126k-133k, as much as digesting the whole tree), two entries kept for good, a round of its time.
- Not allowed: human desks (his attention), remote doors, paused or stopped agents, a parked round; never without `--queue`. Status is a snapshot, so a refusal can still come.
- Default: not called.

## Q4 Growth

| State | Who does what | Measured reason to move | Interface that appeared | Cost now |
|---|---|---|---|---|
| 0 agent only | one agent with file tools does all | - | only `describe-tree/claim.json` | not measured; ceiling 3.9M-5.2M, 20-27 windows |
| 1 + tool `list_nodes` | program: shape | same result each run, 0 tokens, 0.11 s | brought in: interface 5 `read(root)`; named in the names file beside the text | shape 0 |
| 2 + tool `read_meta` | program: config, sizes, hashes | history is 85% of the bytes, config + system text 95,530; a tool that never returns history rules out reading all | created: the node sheet, `read_meta/claim.json` `returns` | 86k-115k in, one context re-read each step |
| 3 + sub-task `digest_history` | one temporary one-shot call per node; agent keeps the unknown ones | largest node 16,232 bytes, fits the cheapest model; a refusal loses one node | created: `digest_history/claim.json`, limit 1 call | 108k-137k, <=72 cheap calls |

What decides: the plan's two thresholds (10 cases; 3 of 10), its owner's to change; the decider's `winner`, old against new on one snapshot; adoption spends trust. Comparing two descriptions is compare-noq-1223's. A thing gets a name when a second caller needs it, is written as a claim beside the text, and is a promise once two parts read it. Temporary = no node left in the tree.

## Q5 Impossible or unwise

- Never in the text: history or mail word for word, env and registry values, key file names, tool inputs, CLI transcripts, the attention folder. A digest may leak them: digests are his go-ahead.
- Stale at once: state, "lately". Purpose from config lasts as long as its hash.
- Length: one screen for him; the long form (about 360 lines) for lookup.
- Trust: a fluent M sentence reads like a fact, so the mark and "unchecked" stay in the short view. Nothing acts on the text; a command re-reads the node. Never feed a node its old description: it comes back as "own words".

## Q6 Objection and first step

Objection: what a node is for was known to whoever started it, free, and the tree kept none of it; rebuilding it from traces costs tokens every pass and can be wrong. A line given at creation beats a describer. What would change my mind: the first step below gives him sentences he ticks for most nodes, and shows drift between declared and observed, which a creation line cannot.

```
$ ./tree-text ~/aos/mnt --steps shape,config --model haiku      (proposed, not built)
estimate: 45 nodes, <=36 calls, 24k-32k in + <=10.8k out = 35k-43k tokens, usd unknown. go? y
read 12:48-12:49: 45 nodes, 36 from config, 9 by program, 0 asked, 0 refused
notes         kernel, 3 children                               P
notes/clerk   Files incoming notes per line ...                M haiku, system text, unchecked
spent 39,800 tokens (estimate 35k-43k), 52 s; rows in out/calls.jsonl
```

The model call goes through a scratch llm kernel, not the live one: no order to the live tree, a clean ledger, and a staged refusal (unverified that scratch reaches the same model).

## Q7 Refusal

| Kind | Who, why | Retry |
|---|---|---|
| `no_room` | a kernel's limit is full: llm limit, eca slots, input too big | after `retry_after` if given; too big: shrink |
| `forbidden` | a hook, a holder's drop, the grant itself, a kind not askable | no; ask who set it |
| `not_there` | stopped, paused, unreachable, screen open | not by this process |
| `pending` | taken, not answered (today's 3, 124, 125) | never resend; it may still answer, and cost |

An upstream error is `failed`, not a refusal.

- (ii) Default: skip, mark, go on (Q2 line 8). Asking the payer or him is never automatic: the last line prints the grant to add and `--only-missing`. Header: "33 of 45 described; 12 not digested: no_room, llm kernel, limit 'out all day', resets 00:00Z".
- (iii) A look (`limit ls`, `llm queue`, `eca-kernel queue`) promises nothing. Only eca `take` reserves: a slot, not tokens or an answer, and it holds what others wait for. So: look, call, treat a no as normal.
- (iv) Fixed: `kind, by, limit, asked, left, retry_after, sent, raw`. Gaps today: no JSON anywhere; llm 5 mixes limit, hook, drop; agent 3 mixes refused, parked, running; eca's codes all become 1; asked and left only in part.
- (v) Each refused try is its own row: `seconds` is the wait, tokens 0 when `sent` is false, else unknown. Retries are sibling rows with one input hash. A door refusal still writes a ledger line, so retry loops are capped.
- The system-call comparison breaks: a no can come after spending or a long wait; "taken, not done" is a third state; a retry writes history twice; the refuser may be a person; limits stack and are booked in different places.
