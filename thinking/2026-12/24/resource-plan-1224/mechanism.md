Thinker C of resource-plan-1224: cost, resources and impact as small pieces in aos (ledger, price file, quote, caps, refusal, statement), nothing built.

# mechanism: cost, resources and impact as aos pieces (thinker C)

## 1. Conclusion (five lines)

1. aos already meters (model calls, questions to the user, mem/cpu) and has a limit table. Missing is the bookkeeping end: no price list, no statement, no "how much is left", no quote. Build those four before any more cost algebra.
2. Six small pieces cover user, agent, money/quota and time: a ledger at each meter (raw units, `who` = tree path, a `job` tag), one price file, a quote from history, caps by path prefix (a child only tightens), a refusal that names four doors, a one-screen statement.
3. The edge: a notice at 80% inside the reply (SIGXCPU), a refusal at 100% with exit 5 (EDQUOT) plus one JSON line: until when, who owns the cap, which doors are open (wait, cheaper model, ask the owner, hand in a partial result). A call already sent is never killed.
4. Columns stay side by side: money, quota, user minutes and wall time are not merged into one number. Impact is a class with a ceiling; going above it costs one tick-box confirmation, booked on the asker's attention account.
5. Quality (clean, coupling, readable, habits, security) stays out of the kernel: gauges in the project's own tools, dated readings, the owner's threshold; the statement only shows them. Readability is measured by the attention ledger: his review minutes per 100 lines.

## 2. What exists today (background; he has not reviewed it)

1. Measured, llm kernel: one JSON line per call in `ledger/<day>` (caller, model, in, out, sec); `llm tokens` prints day totals.
2. Measured, user node: per item `chars`, `lines`; per asker `asks`, `notes`, `chars_used`; an event ledger (in, shown, answer).
3. Measured, procs: mem and cpu through cgroups, only when an ns list sets a cap.
4. Limited: one table shape everywhere, `limits.json` rows `{cost, who: all|each|name, per: now|call|day|run|total, max, then: wait|refuse|warn}`.
5. The shipped attention table is all `warn` and blocks nothing; the llm spec says "usage is recorded, not enforced".
6. A refused caller sees exit 5 ("the same call again will not help") and one English line: limit, usage, max. Exit 1 = retry may work, 2 = wrong call. Past `mem` the biggest process is killed without warning.
7. Missing: money is never computed (a price format exists, nobody produces a price); no week window or vendor quota; the caller is a flat self-reported name, so no subtree, no inheritance; `warn` goes to a log, the caller never hears it; a refusal says neither until when nor whom to ask; no quote, impact or statement.
8. Over-built: 12-22 gave a cost-type algebra (six operations, field kinds, epochs, decimal rules, cost claims, about 1,000 lines of lib) before one dollar figure reached his screen. The 137 USD day would pass through it unseen.
9. Against 12-22: bookkeeping first, algebra on demand; history beats self-declared claims; "no policy" must still ship one default cap; attention is not turned into money.
10. Kept from 12-22: books in raw units, convert only when reading; a comparison may answer "mixed" (his "compare without quantifying": column by column).

## 3. Pictures

**P1. The exchange map**
```
   tokens --price list--> USD (API key) | plan % (subscription week)
     |  ^
     |  | one early answer saves a wrong path
     v  |   (down: a summary, a smaller diff)
  USER MINUTES <--one tick-- IMPACT (class 0-4)
     ^
     | debt: unclear code = review minutes later
  QUALITY gauges        WALL TIME: more agents = more USD, fewer minutes
```
Caption: every trade ends at the user's minutes; the rates are rows the owner may write, none is built in.

**P2. Where the pieces sit**
```
/proj           caps: usd/day 20, asks/day 6   (owner: the user)
  /proj/gen     caps: usd/day 5                (set by /proj; a child only tightens)
    /proj/gen/w1   charged to itself and to every ancestor (cgroups)
meters = the only places that can refuse; each keeps its own ledger:
  llm kernel  {t, who:"/proj/gen/w1", job:"crud", model, in, out, sec}
  user node   {t, who, job, kind:tick|typed, chars, shown, answered}
  tool wrap   {t, who, job, impact:3, what:"push"}    (declared, not enforced)
prices.json (one file, the owner's) -> statement = ledgers x prices, on demand
```
Caption: no central budget daemon; caps are ceilings, not wallets, so nothing is transferred. Precedents: `sa`, `time make` (account); ulimit, disk quota (cap); `nice` (the voluntary part).

**P3. The edge**
```
0% ------------ 80% ------------- 100% of a cap
reply carries    reply carries     a NEW call gets exit 5, the old first line, then:
"left":1.90      "notice":"80%"
{"blocked":"usd/day","who":"/proj/gen","used":5.02,"max":5,"until":"2026-12-25T00:00Z",
 "owner":"/proj","can":["wait","cheaper:local","ask-owner","partial"]}
```
| Unix | means | in aos | the caller's door |
|---|---|---|---|
| ENOMEM | this request is too big | per-call cap, or quote > what is left | ask smaller, cheaper model |
| EAGAIN | busy now | too many running: queued, or exit 1 | wait |
| EDQUOT | your quota is used up | window cap: exit 5, `until`, `owner` | ask the owner, other pool, partial |
| ENOSPC | the disk itself is full | the vendor's plan is exhausted | other vendor or local; no one in the tree can grant |
| SIGXCPU | soft limit passed, finish up | the 80% notice | finish the step, hand in |
| OOM kill | killed, work lost | today's `mem` cap | none: never for an agent's work |

Caption: one default: tell at 80%, refuse new calls at 100%; the refused agent hands in what it has; the cap's owner gets one question per cap per window (a cloud budget alert).

**P4. The statement (one screen)**
```
/proj  today 15:40  job crud-gen                 (all est.)
             used   cap    left   note
USD          6.10   20     13.90  big 5.20, small 0.90
plan week    31%    -      69%    resets Mon 08:00
your minutes 34     60     26     5 asks (4 tick, 1 typed), 310 lines read
wall         1h10   17:30  50 min
impact       2 commits, 0 push, 0 outside; 1 confirmation asked
gauges       vet 0 | import cycles 0 | review 11 min/100 lines (last week 15)
top spender  /proj/gen/w2 3.40 USD (quote said 1.5-2.5: over)
unpriced     local: 410k tokens (no price row)
```
Caption: a bank statement plus a phone's battery screen, made by a tool that reads the ledgers; "unpriced" is shown, never counted as zero.

**P5. Impact ladder**
```
class example                      to undo           default
0     read                         nothing           free
1     edit own scratch             nothing           free
2     commit, edit a tracked file  1 min, alone      free, booked
3     push, mail inside, install   others must act   one tick from the owner
4     delete, mail outside, pay    cannot            one tick, every time
```
Caption: ask when (chance of being wrong x minutes to undo) exceeds the price of a tick; the owner may prepay ("class 3, 5 times today, /proj").

**P6. Request shapes for an AI caller**
```
$ budget                    -> usd/day 3.10/5 left 1.90 until 00:00Z owner /proj | asks/day 2/6
$ llm quote --model big <in -> {"in":41000,"out":[500,4000],"usd":[0.13,0.18],"n":20}
$ quote job crud-gen        -> {"n":7,"usd":[0.8,1.4,3.9],"min":[6,11,30],"asks":[0,1,3]}
$ llm call ... (over)       -> exit 5 + the JSON line of P3
$ budget ask /proj usd/day +2 --have "3 of 5 files" -> a letter to the owner; reply "max 7" or "no"
```
Caption: a quote is low, typical, high from past jobs with the same tag, with `n`; quote and actual are stored together (EXPLAIN, then EXPLAIN ANALYZE).

## 4. Attention and quality

**Attention as an account.** Record per question: kind (tick or typed), chars shown, shown-at, answered-at, chars he typed, whether he asked back (the sign of an unfamiliar concept), batch size, hour, dropped or put off. The price of a kind = the median of his last 20. One default rule: ask only when a wrong guess costs him more minutes than the question; otherwise decide, leave a one-line note, go on.

**Quality: my side.** Out of the kernel. A gauge is any program in the project that prints `name value unit`; readings are appended with a date; the threshold is the owner's; an answer may be `better|same|worse|mixed` against the last reading. The kernel meets gauges at three points only: a gauge run is a job (accounted), the statement shows the lines, a crossed threshold is one notice at the user node. Debt -> future minutes: a price row the owner may write.

## 5. Examples (every number is an estimate)

- **A Go generator feature, idea to merge.** Idea talk: 15 user min, 0.30 USD. Plan: 120k tokens, 1.10 USD, 2 ticks, 4 user min. Build: 3 agents, 1.8M tokens, 9 USD, 25 min wall, 0 questions. Review: 300 diff lines, 20 user min, 1 typed correction. Total 10.40 USD, 39 user min. If his hour is worth over about 16 USD, his minutes outweigh the dollars: the lever is review minutes (smaller diffs, a summary first), not a cheaper model.
- **The 137 USD day, replayed.** Cap `usd/day 20` on the API subtree. At 16 USD replies carry the notice; at 20 new calls get exit 5; he gets one tick question: [+10] [stop] [switch to local]. Loss near 20 instead of 137, for 20 s of his attention.
- **Refused mid-task.** 5 files to generate, cap 2 USD, 1.70 spent after file 3; the quote for file 4 is 0.3-0.6. Doors: wait 14 h; the local model, 0 USD, 12 min instead of 2; ask the owner +1 USD (a 20 s tick); hand in 3 of 5. Default: cheaper if the deadline allows, else partial plus one ask.
- **Price of a question.** Tick box: 20 s. Typed answer: 3 min. Unfamiliar concept, he asks back once: 6 min. A push: 15 min to undo x 5% chance = 45 s > 20 s, so ask; a scratch edit: 0 to undo, never ask.

## 6. Analogies (one line each)

- Ledger: the electricity meter; price list: the tariff; statement: the bill; cap: the fuse; 80% notice: the fuel light.
- Caps by path prefix: a family phone plan.
- Impact ceiling: a card's per-payment limit.
- Gauges: a blood test with a date and a range, not a bill.

## 7. Do not build, and the order for the rest

Not these: (1) one currency or one "cost score"; (2) a central budget kernel every call must pass; (3) wallets, transfers or bidding between agents; (4) a router that picks the model for the caller: give the quote, the caller chooses; (5) trained predictors for quotes: a median is enough; (6) a quality score or commit gate in the kernel; (7) a sandbox classifying every action: impact is declared, like `nice`; (8) more cost types before a statement line needs one.

Order, each step useful alone: (1) `prices.json` + `statement` over the existing ledger (read only; the first dollar figure); (2) the `job` tag; (3) `left`, the 80% notice, `budget`; (4) the JSON line on exit 5; (5) `usd` and `week` windows, path-prefix `who`, one shipped cap; (6) quotes from history; (7) reading time and kind in the attention ledger; (8) impact classes; (9) gauges in the Go project.

## 8. Uncertain, needs an experiment

- Does the vendor's plan % follow our token count? Compare one week of ledger with the plan's own meter.
- Is a median of 5-20 past jobs a usable quote? Store both for two weeks; count how often the actual falls inside.
- Can the user node see his reading time, or only shown-to-answered?
- Caller names and impact classes are self-reported: enough while every agent is his own?
## 9. Decisions only he can make

**D1. The shipped default for money**
- [ ] One daily USD cap that blocks, set once by you (e.g. 20), notice at 80% (recommended)
- [ ] Warn only, never block (as today)
- [ ] Nothing until you have read the limit code

**D2. Are your minutes turned into money?**
- [ ] Never: columns side by side, you compare by eye (recommended)
- [ ] Yes, with an hourly rate you write in the price list
- [ ] Only inside quotes, to rank options

**D3. Where do the quality gauges live?**
- [ ] In the project's own tools; the statement only shows them (recommended)
- [ ] In the kernel, which may refuse work when a gauge is bad
