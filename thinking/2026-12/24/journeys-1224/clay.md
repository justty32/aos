Fable draft of journeys-1224, written before the user's 16:10 rule: mud first, then sculpt, and the building machine treated as a building.

# clay: mud first, then sculpt (journey 4 and the idea under it)

Every number here is an estimate. Money assumes 5 USD per million tokens.

## 1. Conclusion

1. In "mud then sculpt" the code stops being the product. Three things last: the **frame** (what touches the outside), the **shape checks** (examples that say what "right" is) and the **machine** (tools, rules, child agents). The code is a casting that can be poured again.
2. Costs move: tokens come early and are 2-3x more; his minutes come late and go to judging, not designing. It wins only if he can judge the shape **without reading the code**; if he must read it, floor by floor is cheaper.
3. A "wrong here" that does not become a check file is paid again after every redo. One rule carries the whole method: every correction leaves a check.
4. Improve the machine the **second** time the same kind of mistake appears: a tool if a program could catch it, a rule if it is judgement. Two levels only (the job, the machine); there is no third.
5. aos needs four small things: a throwaway copy to mould in, a `shape/` folder the builder cannot edit, one line per round with its cost, a proposal slip he ticks. No self-improving loop, no quality score.

## 2. Pictures

**P1. What is paid when** (# = his minutes, . and o = AI work)
```
                 start ------------------------------------> each later change
 floor by floor  him ######## design          ### review        10 min
                 AI  ....... steady; every floor is kept
                 first run after 2 h; a wrong idea shows late and floors come down
 mud then sculpt him #  say it   ### judge  ## judge  ## sculpt  10 (sculpted) / 25 (left as mud)
                 AI  oooooooo mud  ooo repair  ooooo redo  ooo sculpt
                 first run after 30 min; a wrong idea shows early; 1-2 castings thrown away
```
Caption: floor by floor pays his thinking first and learns late; mud pays tokens first, learns early, and still owes him the understanding at the end.

**P2. The frame inside the clay**
```
 +--------------- mud: may be ugly, may be thrown away ----------------+
 |  package layout, names, helpers, internal types, error text, speed  |
 |  +----------- frame: right before the first mud ----------------+   |
 |  | 1 what it reads and writes outside: flags, files, wire       |   |
 |  | 2 the format of any data that will be kept                   |   |
 |  | 3 the fence: who may exec, open the net, see a secret, delete|   |
 |  | 4 the shape checks: 5-10 examples "this in -> that out"      |   |
 |  +--------------------------------------------------------------+   |
 +---------------------------------------------------------------------+
 mud SETS when: a file in its format is kept | other code imports it |
                another person uses it | it is pushed or deployed
```
Caption: a clay figure stands on a wire frame; the frame is 10-15 of his minutes and the only part he writes or ticks himself. After mud sets, redo is no longer cheap.

**P3. The sculpting loop**
```
 SEE the shape, no code reading        SAY "wrong here"            MOVE
 - run the examples: in -> out         point at one output line,   repair | redo | child
 - behaviour diff against last round   write what it should be     | tool | rule
 - package picture, side-effect list   = a new file in shape/           |
 - numbers: seconds, MB, deps, lines          ^                         v
       ^                                      |          round line: move, cost,
       +--------------------------------------+--------  checks 9/12 -> 12/12, his verdict
```
Caption: the shape of a Go program is four views: what it answers to the examples, which packages point at which, what it touches outside, and a few measurements. None needs the source.

**P4. Which move**
```
 one or two checks fail, cause in one package ............... REPAIR in place
 third repair in the same place, or the frame was wrong ..... REDO, checks kept
 builder cannot see its mistake; or two shapes to choose .... CHILD with fresh eyes
 same kind of mistake a 2nd time, a program could catch it .. TOOL
 same kind a 2nd time, a matter of judgement ................ RULE (one line + its case)
```
| move | costs | pays for | hidden price |
|---|---|---|---|
| repair | 100-300k tok, 3-5 min | this job | patches pile up; mud gets muddier |
| redo | 1-2M tok, 10 min judging again | this job, clean | keeps only what a check holds; unchecked good behaviour is lost |
| child | 0.3-1M tok, one more report | an independent look | more for him to read; a child told the parent's view agrees with it |
| tool | 300-500k tok once, 1 tick, upkeep | every later job | one more thing that can be wrong |
| rule | 0 now, 150 tok in every later session, 2 min | every later job | a pile nobody reads; rules that fight |

Caption: read from the top; the first line that fits is the move.

**P5. Does improving the machine pay back?**
```
 pays back after N jobs = (tokens + his minutes to build and approve) / (saved per job)
 behaviour-diff tool   400k tok (2 USD) + 10 min | saves 8 min judging a round  N = 2
 rule "ask before a new dependency"      2 min   | saves 0.3 x 10 min a job     N = 1
 child-reviewer set-up 600k tok + 20 min         | saves 5 min a job            N = 5
 a general "self-improvement framework" 5M + 3 h | no recorded case             never
```
Caption: build it when you can point at two past rounds it would have saved; otherwise just do the job again.

**P6. The machine is a building too**
```
 level 1  the job      Go code            checks: shape/ examples      debt: lines he never read
 level 0  the machine  tools, rules,      checks: a test per tool,     debt: rules without a case,
                       child briefs               the case behind each rule    tools nobody calls
 the same two books on both levels: what was spent (4 columns), what the result is like
 mud for the machine: a rule starts as one line in a note -> used twice: kept -> 30 days unused: deleted
 STOP: there is no level -1. A machine change needs a recorded failure on level 1.
       A change to HOW the machine is changed needs his own words.
```
Caption: his rules folder has coupling, readability and debt like any code; sculpt it the same way, and stop the climb at two levels.

**P7. What it looks like in aos**
```
 /job/relnote/           a folder; the builder agent runs under it
   shape/                frame.md + examples; builder reads, only he (or his tick) writes
   mould-3/              throwaway copy the builder works in; marked "mud" until he says "set"
   rounds                one line a round: move, tokens, USD, wall, his minutes, checks, verdict
   proposed/tool-bdiff   slip: the two round lines it answers, its cost, how to remove it  [ ] tick
```
Caption: four files and folders; redo = a new `mould-N` beside the same `shape/`.

## 3. Worked examples

**E1. A 2000-line Go command-line tool, mud way**

| round | move | him (min) | tokens | USD | wall | checks |
|---|---|---|---|---|---|---|
| 0 | frame: 4 ticks, 6 examples | 15 | 100k | 0.5 | 15 min | 0/6 |
| 1 | mud | 0 | 1.5M | 7.5 | 25 | 6/6, runs |
| 2 | he tries it: 3 wrong -> 3 new checks; repair | 12 | 300k | 1.5 | 15 | 9/9 |
| 3 | input format was the wrong idea -> redo | 10 | 1.2M | 6 | 25 | 14/14 |
| 4 | sculpt to his package picture; he makes one small change by hand | 20 | 800k | 4 | 30 | 14/14 |
| total | | **57** | 3.9M | 19.5 | 1 h 50 | |

Floor by floor (earlier study): 110-136 min, 15-23 USD, about 3 h, and the wrong input format would surface near the end. The mud way saves about an hour of him for about the same money, **if** rounds 2-3 are judged by examples.

**E2. The same, judged by reading.** Round 2 by reading 2000 lines of mud at 300 lines an hour: 400 min, and round 3 throws that reading away. Mud read by a human is the dearest path of all. Either he judges from outside or he should not use this journey.

**E3. A correction that left no check.** In round 2 he says "dates should be local time" in chat; no file. The redo in round 3 brings UTC back; he notices a week later: 15 min and a third round. Writing the check costs 1 min.

**E4. The machine after three jobs.** 12 rule lines and 2 tools were added. One sculpting pass: 20 of his minutes, 200k tokens. Five rules have no recorded case and go; two say the same thing; one tool was called once. What is left fits one screen. Without the pass, at 4 new rules a job, session 20 starts by reading 80 rules (12k tokens each time) and obeys perhaps half.

**When to pick which journey.** Mud fits when he does not know what he wants until he sees it and the result can be checked from outside (generators, converters, one-off tools). Floor by floor fits when the frame **is** the product (a format, a protocol, a kernel), when an action cannot be undone, or when he will maintain it by hand.

## 4. Analogies (lesson; where it misleads)

- Sketch then ink: cheap lines find the composition. Misleads: ink follows the sketch; a redo need not follow the mud.
- Clay against marble: clay adds and removes, marble only removes. Kept data and published interfaces are marble.
- Clay model of a car body: the clay is never driven; the measured surface goes to the factory. Misleads: code mud does run, so it tempts you to ship it.
- Lost-wax casting: the mould is the asset, the casting is replaceable. That is `shape/`.
- The kiln: firing is one-way. "Set" is a decision, not something that just happens.
- Evolution: works without understanding given cheap tries and a hard test. Misleads: it improves only what the test sees and leaves junk inside.
- A compiler compiling itself: the machine builds the machine, each stage checked against a fixed suite. Misleads: a compiler has a spec; his rules do not.
- A workshop's jigs: a jig is made on the second identical cut. A wall of jigs for jobs that never came back is the regress.

## 5. Risks, and what needs an experiment

| risk | cheap guard |
|---|---|
| mud ships | the folder is "mud" until he says "set"; push, deploy or import from mud asks one tick |
| understanding never arrives | before "set", one small change by his own hand; or say openly "black box with a contract" for a leaf |
| a machine nobody understands | every rule carries its case; unused 30 days = deleted; the whole set fits one screen |
| checks written by the builder | he writes or ticks the examples; a child that never saw the code adds more from the frame; now and then break the code and see if a check fails |

Experiments, on one real small tool:
- Can he judge a Go program from examples and pictures? Count faults found from outside against faults found later.
- Does a redo with the same checks converge, or trade old mistakes for new ones? Log three redos.
- How many examples make a shape (10? 30?) before a redo loses nothing he cares about?
- Is sculpted mud as easy to change as floor-built code? The same small change by hand on both.
- The real tax of a rule: tokens read and how often obeyed as the pile grows.

## 6. Decisions only he can make

**D1. In journey 4, what do you review?**
- [ ] The frame, the examples and the round lines; code only where it touches exec, net, disk or secrets (recommended)
- [ ] All the code, after sculpting
- [ ] Nothing but whether the checks pass

**D2. When does mud become "set" (others may build on it)?**
- [ ] Only when you say so, after one small change by your own hand (recommended)
- [ ] When all checks pass
- [ ] No formal step

**D3. Who may change the machine (tools, rules, child agents)?**
- [ ] The agent writes a slip naming two recorded cases; you tick (recommended)
- [ ] Tools freely inside its own folder; rules need your tick
- [ ] Anything, and you read a weekly list
- [ ] Only you
