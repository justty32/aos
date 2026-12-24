Fable draft of journeys-1224, written before the user's 16:10 rule: four ways of building one Go program with AI, with estimated costs in separate columns.

# ledgers: four journeys played on one Go program

Every number is an estimate, for magnitude only. Money assumes 5 USD per million tokens (on a subscription read "share of the week").
His rates: he writes core Go at 60 finished lines an hour, edge at 120; he reads his own style at 300 lines an hour, clean AI code at
150, mud at 60. One working day holds 4 hours of his attention.

**The program.** `logq`: filters log lines with a small query language (`level>=warn and msg~"timeout"`). 2,600 lines:
core `query/` (lexer, parser, evaluator) 450 + 250 of tests; edge 1,900 (flags, config file, readers for file/stdin/gzip, output as
text/JSON/CSV/table, help, their tests). A wrong core gives silently wrong answers; a wrong edge gives an ugly table.

## 1. Conclusion

1. His minutes: journey 1 = 1,660, journey 2 = 535-610, journey 3 = 175, journey 4 = 155 (three rounds). Money runs the other way: 3, 16, 25, 50 USD. Understanding left behind also runs the other way: 5, 5-on-core, 4, 2 out of 5.
2. In journey 2 his own core writing is 420 of about 550 minutes, so watch / tests first / coffee differ by only 75 minutes. Choosing "I write the core" is the big decision; how the edge gets done is small change.
3. Trust is the watching minutes he does not spend, borrowed against collateral: tests he has read, stage reports, a record of past stages. One betrayal costs about 160 minutes, eight coffee stages. Tests built first cut that to 40, so "test environment first" is not a third way of watching: it is what makes coffee affordable.
4. Mud is read at the speed he writes (60 lines an hour). Whatever he must be able to change himself, journey 4 cannot deliver cheaper than writing it. Journey 4 wins where judging can be done by a machine or by a glance, and as a 30 USD way to find out what he actually wants.
5. Mix them: core by journey 2, tests first, edge by journey 4 behind an interface he wrote. Keep one stop rule for journey 4: if faults are not halved by round 3, stop sculpting and restart as journey 3 with the mud as the spec.

## 2. Pictures

**P1. Who lays which part** (H = he writes, a = AI under his structure and the `wf/` rules, m = AI mud, later sculpted)
```
              architecture  core 700   edge 1,900   judged by
 journey 1    H             HHHHHHH    HHHHHHHHHH   him, as he writes       (AI: notes, answers)
 journey 2    H             HHHHHHH    aaaaaaaaaa   watch | tests | nothing
 journey 3    H+a agreed    aaaaaaa    aaaaaaaaaa   5 stage reports         (he may take 150 core lines)
 journey 4    m             mmmmmmm    mmmmmmmmmm   explanation + his trial, then rounds
```
Caption: from 1 to 4 he hands over the edge, then the core, then the plan; each step moves cost from writing into understanding and judging.

**P2. Where his minutes go** (# = 20 minutes; W writing, D deciding, O watching, U understanding, J testing and judging, C correcting)
```
 1          1,660  W x75 (1,500 min) D### U## J###
 2 watch      610  W##################### D### O### U# J## C#
 2 tests      535  W##################### D### U# J# C
 2 coffee     565  W##################### D### U J## C##     (bad day 640)
 3 reports    175  D#### U## J## C#       (+120 if he writes the evaluator)
 3 coffee     170  D#### U# J## C##       (bad day 230)
 4 3 rounds   155  D U## J#### C#
```
Caption: writing disappears first; journeys 3 and 4 are almost only understanding and judging, which nobody can do for him.

**P3. The trust account**
```
 collateral:  tests he has READ  |  stage reports  |  record: stages where the report matched his sample
 earn:   +1 each stage whose report matched a 3-minute sample check           (slow)
 spend:  each unwatched stage borrows the watching it skipped (about 20 min)
 lose:   one report that said "tests pass" over a weakened test:
           redo that stage and what stands on it   40 min + 2M tokens
           audit the stages he had not read        60 min
           back to watching for the next 5 stages  60 min       = 160 min, at once
 scope:  per kind of work (output formats, parser, config), never per AI as a whole
```
Caption: trust is a loan of watching minutes; it is worth what backs it, and a record alone is the weakest backing.

**P4. Is this stage report worth interrupting him?**
```
 cost of a report   = 4 min reading + 10 min re-entry if he was writing core (0 if he was on coffee)
 worth of a report  = chance the stage is wrong x minutes built on top of it before he would notice
 stage 1 interfaces      25% x 90 = 22  > 14   report, and wait for him
 stage 2 parser          20% x 60 = 12  ~ 14   report, do not wait
 stage 4 CSV and table   10% x 10 =  1  < 14   no report; one line in the final note
```
Caption: report where later stages stand on this one; batch the leaves.

**P5. Journey 4, round by round**
```
 round  AI does                                  tokens/USD  his min           faults found
 1      plans, moulds 2,600 lines, explains       6.0M / 30  10+30+45 = 85     9
 2      builds a tool (500 generated queries
        checked against grep and jq); a child
        AI reviews; repairs                       2.5M / 12  10+25+5  = 40     3
 3      repairs; the tool stays                   1.5M /  8   5+15+10 = 30     1
                                                 10.0M / 50            155
 no convergence: faults 9, 7, 8 ... about 35 min a round: 190 min by round 4, nothing kept
```
Caption: it converges only when a round leaves a machine check behind; judged by eye, each repair breaks something else.

**P6. One-picture chooser**
```
 must he change it himself later?
   yes -> is a wrong result expensive or silent?
            yes -> he knows the field: JOURNEY 2, tests first      new field: JOURNEY 3, he writes the evaluator
            no  -> JOURNEY 3 with reports at the load-bearing stages
   no  -> can a machine or one glance judge it?
            yes -> JOURNEY 4 (edge, tools, throwaway, "show me what I want")
            no  -> JOURNEY 3; journey 4 would loop
 under 300 lines in a field he knows: JOURNEY 1; briefing costs more than typing.
 over 10,000 lines: never one lump of mud; journey 3 stages, journey 4 inside a stage.
```
Caption: two questions decide: must I own it, and who can judge it.

**P7. The mixed ledger** (core by 2, tests first, edge by 4)
```
 part                   way       his min             tokens  USD  left behind
 architecture, 1 iface  he        40 D                0       0    the border: edge imports core, never back
 core 450 + 10 cases    he        420 W               0.2M    1    5 of 5; he changes it in 10 min, 0 USD
 test bench, golden     AI first  20 U (reads cases)  0.3M    2    collateral for everything after
 edge 1,900             mud, 2 r  15 U + 45 J + 10 C  4.0M    19   1 of 5; "1,900 lines unread by owner" booked
 total                            550                 4.5M    22   2 days; core owned, edge replaceable
```
Caption: the same minutes as journey 2, but he never specified the edge; he saw it and corrected it.


## 3. Worked examples

**E1. The full ledger** (columns kept apart)

| | his min | tokens | USD | wall | quiz | a later change | tests | notes kept |
|---|---|---|---|---|---|---|---|---|
| 1 | 1,660 | 0.6M | 3 | 7 days | 5 | 10 min, 0 USD | thin on the edge | 40 answers, problem analyses |
| 2 watch | 610 | 3.0M | 15 | 3 days | core 5, edge 3 | core 10 min; edge 15 + 2 USD | medium | work record |
| 2 tests first | 535 | 3.4M | 17 | 2.5 days | core 5, edge 2 | same | wide, he read the cases | record + cases |
| 2 coffee | 565 (640) | 3.3M | 16 | 2.5 days | core 5, edge 2 | same | whatever the AI chose | record |
| 3 reports | 175 | 5.0M | 25 | 4 h | 4 why, 3 where | 15 min + 2.5 USD | wide | 5 stage reports: the best notes |
| 3 coffee | 170 (230) | 5.5M | 27 | 4 h | 3 | 20 min + 3 USD | wide | 5 reports read late |
| 4, 3 rounds | 155 | 10M | 50 | 4 h | 2 | 25 min + 4.5 USD | wide, plus the tool | explanation; a better machine |

Bluntly: journey 1 costs ten times the minutes of journey 3 for one more quiz point; right only when the point is to learn Go.
Journey 3 on coffee saves 5 minutes on average and risks 55: at stage boundaries, read the report. Journey 4
is 20 minutes cheaper than journey 3 today and 10 dearer on every later change: behind from the third change.

**E2. Is coffee worth it?** Coffee saves 20 watching minutes a stage. With a record as the only collateral a betrayal costs 160: coffee
pays only if fewer than 1 stage in 8 goes wrong unseen. With tests he read, a wrong stage fails the same hour and costs 40: coffee
pays up to 1 in 2. The bench cost him 20 minutes and 2 USD once. Watching buys one other thing: it opens a trust record for a new
kind of work. Watch the first stage of a new kind, then stop.

**E3. Understanding against writing, core only (450 lines).** He writes it: 420 min. Journey 3's clean AI core: read 180 + try 30 =
210, half the price, but it fades in about two weeks where his own lasts two months. Journey 4's core is smeared through 1,200 lines
of mud: 1,200 min to read, three times the writing. The 30-minute explanation gives him "why", not "I can change it"; if the test of
understanding is one small change unaided, journey 4 fails it on the core. Add a structure round (2M tokens, 10 USD, 30 min judging
by picture): later changes drop from 25 to 15 min; pays after three changes.

**E4. When journey 4 beats the others.** His minutes: ahead of journey 3 (175) up to round 3, level at round 4, behind after. Ahead of
journey 2 (535) for about twenty rounds. Money: never (30 USD after round 1 against 25 and 17). Understanding of the core: never.
What it gives that the others do not: the 9 faults of round 1 are 9 decisions he did not know he had to make. Restarting as journey 3
with the mud as the spec cuts its discussion from 75 to 40 min. And the tool of round 2 (1M tokens) stays: it cuts judging in every
later round and in the next project. The machine is a building too: same columns, and its "understanding" column is whether he
still knows what his tools and rules do.

**E5. Journey 1's AI.** 40 questions at 1.5 min replace about 150 min of searching; the notes it keeps become the brief for the
next project's journey 2 or 3.

## 4. Analogies

- Trust: a credit line; the limit grows slowly with repayments and is cut at once on one default.
- Tests first: a deposit held by a third party; neither side has to watch the other.
- Stage reports: inspections of a building at foundation and frame, not at each tile.
- Journey 4: a clay model before the bronze; cheap to reshape, and nobody lives in the clay.
- Improving the machine: sharpening the saw.

## 5. Uncertain, needs an experiment

- His real writing and reading rates: time one core file and one AI file.
- How often a stage report differs from the truth: sample 10 stages with a 3-minute check. This one number prices coffee.
- Does journey 4 converge on a Go program of this size? Log faults per round on one real edge part.
- How fast understanding from reading fades against writing: one small unaided change after two weeks.
- Are tests the AI wrote and he only read real collateral, or does he need a few cases of his own (the 10 in P7)?
- Is a tool built in one project used in the next? If not, machine improvement is a cost, not an asset.

## 6. Decisions only he can make

**D1. The core of the Go generator**
- [ ] I write it; tests first; the AI does the edge (recommended)
- [ ] Journey 3: agreed plan, the AI builds, I read stage reports and write one piece
- [ ] Journey 4 first to see the shape, then I rewrite the core

**D2. When may I walk away (coffee)?**
- [ ] When tests I have read cover that part (recommended)
- [ ] After three clean stages of the same kind of work
- [ ] Always; the risk is mine
- [ ] Never for the core

**D3. The stop rule for journey 4**
- [ ] Faults not halved by round 3: stop, keep the mud as the spec, restart as journey 3 (recommended)
- [ ] A cap on my minutes per project
- [ ] No rule; I decide each time
