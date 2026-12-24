Thinker A (the model) of resource-plan-1224: the resources, their units, how they convert, the goals, what can be computed.

# model: resources, units, conversions, goals

All numbers are estimates (est.), for magnitude only.

## 1. Conclusion

1. There are three kinds, not four piles: **spent** (tokens, dollars, minutes, questions), **windows** that refill or expire (weekly quota, his energy for the day, context, the hours before he leaves), and **stocks the work leaves behind** (his understanding, correctness confidence, cleanliness, coupling, habit fit, security, reversibility).
2. Nearly every debt of the third kind is repaid in one currency: **his minutes, later**. So his minutes, not money, are the common measure. Money is the only thing he can get more of; the conversions worth designing are money -> his minutes.
3. Conversions are ranges, not rates; many are lossy or one-way. The danger is **cliffs**: context full, quota out, cap hit, he has gone home, an action that cannot be undone. A plan is mostly "do not hit a cliff mid-task".
4. Goals conflict (12 below). He states **one target, a few caps, and what to do when a cap is hit**: a card of tick boxes, no weights, no formulas.
5. **Count with numbers, choose by order.** Ledgers, caps and expiring quota need numbers. Choosing works by dominance, priority order and "which of these two"; his ticks reveal the rates over time. Understanding and trust cannot be computed, only sampled or asked.

## 2. Pictures

**P1. Where everything drains**
```
 dollars --buy--> tokens --fill--> context [cliff: full]
 quota (weekly) ->  |
                    v
               agent work --leaves--> STOCKS: correct? clean? coupled? safe? fits him?
                    |                    | low stock = interest on every later change
          questions, diffs, reports      v
                    v               his minutes LATER
            his minutes NOW --build--> understanding, trust --lower--> minutes per review
 clock -----------------------------> [cliff: he leaves]
```
Caption: two sinks (his minutes, the clock); money and quota are taps.

**P2. The quantities that matter (S spent, W window, K stock)**

| side | quantity | unit | kind | refills | cliff |
|---|---|---|---|---|---|
| user | reading and thinking | minutes | S | - | - |
| | decisions; interruptions | count x weight 1-3; count (5-15 min re-entry each) | S | - | - |
| | energy | none; ask | W | overnight | late-day ticks without reading |
| | understanding | lines changed unread | K | only by reading | "I no longer know my code" |
| | trust | none; sample | K | slowly | one bad surprise |
| agent | tokens in/out | tokens | S | - | rate limit |
| | context (a desk: clearing it loses your place) | % full | W | compaction, lossy | full |
| | tier, local model | redo chance per task kind; local: 0 USD, 3-10x slower | a choice | | |
| money | dollars | USD | S | never; keeps | cap ("137 USD unnoticed") |
| | quota | % of week | W | reset; the rest dies | exhausted mid-task |
| time | wall, latency | minutes per round | S | - | - |
| | until he leaves | minutes | W | tomorrow | answer delay 2 min -> 16 h |
| | project calendar | days | S | - | deadline |

Caption: a window cannot be saved up; it is used or lost.

**P3. Stocks as debts and assets**

| stock | cheap proxy (Go) | falls when | who pays later |
|---|---|---|---|
| understanding* | lines changed since he last read it; 2 "explain it back" questions | a merge he did not read | his minutes |
| correctness* | share of behaviours actually run; issues found by the last cold review | untested change | redo: tokens + his minutes |
| reversibility* | R0 git revert / R1 minutes to undo / R2 cannot undo (sent, deployed, paid) | acting outside the repo | nobody can (R2) |
| coupling | import edges between packages (`go list`); files per commit; cycles | "just call it" | every change touches more; bigger diffs |
| cleanliness | lint count; long functions; duplicates | hurried patches | agent tokens, then his minutes |
| understandability | a cheap model answers 5 questions from the README alone | stale names and docs | his minutes; new agents too |
| habit fit | his corrections per review | no habits file | his minutes and patience |
| security | govulncheck; outside inputs; secrets scan | a new dependency | weakest link: a cliff |
| tests (insurance) | cover %; do tests fail when code breaks | code outgrows them | premium in tokens now |

Caption: * the three that matter most: understanding (his stated point), correctness, reversibility (it sets how much of the other two an action needs). Coupling drives all three.

**P4. Exchange rates (est. ranges)**

| from -> to | how | rate | flaw |
|---|---|---|---|
| money -> time | bigger model | 2-5x price, 0.5-0.8x rounds | lossy |
| money -> time | N agents in parallel | Nx money, time / 1.5-3 | lossy; more for him to read |
| time -> money | wait for reset; local model | all saved; hours to days, or 3-10x slower | cliff: he leaves |
| money -> his minutes | reviewer pre-digests a diff | 50-200k tok (0.5-3 USD) for 10-30 min | lossy: a summary can hide the bug |
| his minutes -> correctness | one early tick question | 1-2 min for a wrong hour (300k tok + 20 min) | 0 if it could be looked up |
| structure -> later minutes | 5 min on a map and names | 2-5 min saved per later review | pays back after 2-3 changes |
| expiring quota -> stocks | tests, lint, maps overnight | price near 0 in the last hours | output must need little review |
| his minutes -> trust | read closely early, sample later | slow | lost at once |
| tokens -> context | every round | 1:1 | one-way; cliff |
| anything -> R2 action | deploy, send, pay | - | one-way |

Caption: no rate is a constant: a thing's price is how much is left and how soon it expires.

**P5. Twelve goals and where they fight**
```
 1 least of his minutes for a correct result    7 most that he learns (Go)
 2 most understanding per minute of his         8 least regret if interrupted now
 3 done before he leaves                        9 fewest interruptions
 4 never above N dollars                       10 highest correctness confidence
 5 use the quota before it resets              11 first runnable thing soonest
 6 stay inside a coupling budget               12 next change stays cheap

 1 x 2,7   understanding costs minutes         3 x 6,12  speed borrows from structure
 5 x 1     burning quota makes things to read  4 x 3     money is what buys speed
 9 x 10    batching delays the early question  8 x 3     small safe steps have overhead
 10 x 3,4  one more review round costs both    11 x 12   the quick skeleton becomes the debt
```
Caption: no setting satisfies all: one target, the rest caps.

**P6. The goal card**
```
 target (one):  ( ) fast  ( ) cheap  (x) I understand it  ( ) quiet  ( ) clean
 caps:          [x] money <= 5 USD today    [x] my minutes <= 30    [x] done by 17:30
                [x] at most 4 questions     [ ] no new package edges
 at a cap:      (x) stop and tell me  ( ) cheaper model  ( ) wait for reset  ( ) go on, note it
 no answer in 15 min:  (x) take the marked default and flag it  ( ) wait
```
Caption: caps first, then the target, then a fixed tie order (his minutes, time, money). Presets are filled cards.

## 3. Examples

**E1. One feature in the Go generator, 14:00, he leaves 17:30** (est.)

| way | tokens | USD | wall | his minutes | redo | understanding |
|---|---|---|---|---|---|---|
| A agent builds, he reads the end | 400k | 4 | 40 min | 35 + 0.4 x 20 = 43 | 40% | low |
| B plan, 1 tick question, build, reviewer writes a 1-page map | 460k | 5 | 50 min | 2 + 15 + 0.1 x 20 = 19 | 10% | medium |
| C he draws the structure, AI comments, then builds | 350k | 3.5 | 90 min | 40 + 10 = 50 | 5% | high |

B beats A on minutes, redo and understanding and loses 1 USD and 10 min of wall: 1 USD bought about 24 of his minutes. Between B and C no number settles it: C costs 31 more minutes and gives "high". The card decides: target "I understand it" with cap 30 min picks B and says C broke the cap; cap 60 min picks C.

**E2. Thursday 16:30, quota resets Friday 09:00, 25% left (est. 5M tokens)**
Left-over quota is worth nothing at 09:00; his Friday minutes are not free. So spend it on output that is cheap to accept:
- tests for the generator, cover 45% -> 70%: he samples 5 of 120, 5 min;
- a coupling and lint report naming the three worst places: 3 min;
- next week's fork as three 10-line sketches: one tick, 2 min.

5M tokens for 10 of his minutes, and three stocks go up. The same quota on a new feature gives a 2,000-line diff and 90 min of reading. Cliff: a question raised at 17:40 waits 15 hours, so the job asks before 17:15 or carries a marked default.

## 4. Computing, and comparing without numbers

Computable honestly:
- **Ledger** (after): tokens, USD, wall, questions, characters and diff lines put to him. Two sides per row: what was spent, which stock moved (tests +12, edges +2, unread lines +300).
- **Price list** (before): per model per token; per item to him = characters / reading speed (300-500 a minute) + a decision class (light 0.5, medium 3, unfamiliar concept 10 min).
- **Estimate** (before): low / usual / high from past jobs of the same kind; a 3-5x spread, shown.
- **One more round?** Two rounds with no new blocker: stop.

Not computable: understanding, trust, habit fit, energy. Sample them (explain-back; correction rate) or ask (one tick at day end: light / fine / too much).

Without quantifying:
1. **Dominance**: better or equal on every axis needs only an order per axis (A against B).
2. **Priority order**: caps first, then the first axis where the options differ noticeably. No weights.
3. **Which of these two**: both shown with consequences in his terms; he ticks; the tick is kept. Twenty ticks later the rate is known unstated.
4. **Classes**: small / medium / large, R0 / R1 / R2: ordered, never added.
5. **Good enough**: under every cap, stop optimising.

Numbers stay necessary where small things add up against a limit (money, his minutes a day), where a thing expires on a date (quota left against hours left), and for the look back. The 137 USD day (est. 0.4 USD x 340 retry rounds) was such a sum: nothing was compared, so only a counted cap ("10 USD a day, then stop and tell") catches it.

Against the 12-22 study: it models only what was spent, as counters (no expiring windows, stocks or goals) and ends at "incomparable", where choosing begins. Its hubs are money and time, but quality stocks have no honest price in money, only in his minutes. Nobody produces the rates it takes as inputs; order and kept ticks can stand in.

## 5. Analogies

- Quota with a reset: an airline seat; unsold at take-off is worth zero.
- Quality stocks: debt whose interest is paid in the owner's minutes; tests are the insurance premium.
- A cap: `ulimit` and ENOMEM; the system refuses, the caller decides what next.
- Two-sided ledger: double-entry bookkeeping; every spend names what it bought.

## 6. Uncertain; needs an experiment

- Do characters predict his reading minutes? Time 20 real items.
- Do the cheap proxies follow his judgement? Five Go packages: cold-reader score against his explain-back.
- Redo chance per task kind and tier in Go: log 20 tasks. Estimate against actual: two weeks.
- Does a pre-digest hide defects? Plant three and read the summary.

## 7. Only he can decide

**D1. What is everything finally weighed in?**
- [ ] My minutes (recommended): debts are repaid there.
- [ ] Money and time (12-22).
- [ ] Nothing: priority order only, never convert.

**D2. How do you state a goal?**
- [ ] The card: one target, caps, what to do at a cap (recommended).
- [ ] Named presets only.
- [ ] Numbers or weights per job.

**D3. Which stocks do we keep first (up to three)?**
- [ ] Freshness of my understanding  [ ] Correctness confidence  [ ] Reversibility class (recommended three)
- [ ] Coupling  [ ] Habit fit  [ ] Security
