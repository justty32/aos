Fable draft of journeys-1224, second wave: the plan for cost and resources redone with the user's additions of the day.

This file is the second-wave "replan" draft of journeys-1224: the afternoon's pieces planned again as one open mechanism, with general steps and the Go trial as one filled-in example.

# replan: one way of looking, steps that do not care what the thing is

Every number is an estimate. Every list, count and name is an example or a default anyone may replace. Nothing was run.

## 1. One picture, ten lines

```
 anyone names it        any reader: script | meter | test | an agent's judgement | his tick
        \                      /
  RESOURCE = a name + a way to read it --> READING: value | range | "cannot tell"; when; by whom
     |  optional; added and dropped by whoever wants them; none required:
     |  limit ("stay under", "must look like") | share-out | rate into another resource
     |  what an agent meets at the limit | end date
     v
  THING -- t1 ---- a stretch of work: who acts, who looks ---- t2 -->
           LEDGER line = readings at t2 minus readings at t1, side by side, nothing merged
  SUGGESTION: anyone proposes to add, change or drop any of this, with ledger lines;
              the thing's owner ticks or ignores
```
1. A way of looking, not the truth. It presumes: a thing can be read twice by something repeatable; somebody owns it; he wants to see.
2. A resource is a name plus a way to read it. The mechanism never asks what kind: a count, a measurement, a feeling he ticks, a relation between two things.
3. Cost is his own sentence (12-12): the difference between the state at two times. A ledger line is that difference for one stretch of work.
4. Limit, share-out, rate, what happens at the limit, end date are attachments; each may be absent. Who declares, which direction, which unit, whether it converts at all: not presumed.
5. Shape = the limits someone declared on a thing, "whatever is inside". Interface, check, budget, fence, the caps of a goal card, trust: all limits; they differ in the reader and in what an agent meets there.
6. Limits bind agents. For him the same line is a reading he may look at.
7. A journey = who acts and who looks, stretch by stretch. Floor by floor = limits first, inside after. Mud then sculpt = inside first, a limit added each time he sees something wrong. The four journeys are examples; a job may switch mid-way.
8. A building = any thing somebody gave a ledger and a shape. Program, machine, user were today's examples; a document, a running service, a way of working together are others.
9. One suggestion form serves an inner seam, a new budget, a machine change and a habit of his: ledger lines as evidence, ticks, silence changes nothing.
10. Both candidates survive without their counts: "building, shape, ledger" loses "three kinds"; "one ledger, many counters" becomes "any reader", its layers become rates somebody wrote.

**Today's pieces in these words** (a test of the words, not a claim about the world)

| piece | said this way | what the piece presumed |
|---|---|---|
| four aspects | four resources whose readers already exist | these four always matter most |
| spent, windows, stocks | three ways a reading moves over time | every resource is one of three |
| goal card | limits on a stretch of work, plus "what I want most" (outside) | one target, a fixed form |
| trust | a limit "this kind of work may go on unlooked-at", backed by checks and ledger lines | not used up; his 12-23 ruling says it is spent and topped up: try both |
| mud, sculpt, interfaces | inside before limits; a limit read without looking inside | he can judge from outside |
| invented budgets, shares | name + reader (source or run) + share-out by any rule | a catalogue; importance as the rule |
| user model, his interfaces | readings about him marked said / counted / guessed; limits on whoever faces him | he wants to be read |
| "do not presume or restrict him" | line 6 | it is always clear when he is the one acting |

**Outside, kept separate:** his goals; actions that cannot be undone (gates, never prices); the design not chosen (never readable); a limit with no reader (security and concurrency of unread mud: unanswered); parallel overshoot and calls already sent (existing limit code).

## 2. Names

| word | one line |
|---|---|
| 大樓 (building, thing) | anything that changes and that somebody cares about |
| 資源 (resource) | a name and a way to read it |
| 讀數 (reading) | one dated answer; may be a range or "cannot tell" |
| 帳 (ledger) | readings now minus readings then |
| 限制 (limit) | a line somebody put on a reading |
| 形狀 (shape) | all limits declared on one thing |
| 介面 (interface) | a limit read without looking inside |
| 泥土 (mud) | the inside no limit holds yet |
| 雕塑 (sculpt) | work that adds a limit or moves the inside toward one |
| 機器 (machine) | the AI with its tools and rules; a thing like the others |
| 信任 (trust) | leave to go on unlooked-at, for one kind of work |
| 建議 (suggestion) | a proposed change with its ledger lines and ticks |

## 3. Steps: general forms, each with a replaceable default, each only showing

His minutes are examples.

| step | general form (any thing) | default | needs | his min | tells him |
|---|---|---|---|---|---|
| S0 two times | note when a stretch began and ended, who acted, who looked | a `rounds` text file beside the thing, written by the agent | nothing new | 0 | nothing yet; makes existing readers usable by time |
| S1 statement | for one thing and two times, print every difference that has a reader; show "no reader", "cannot tell", and where from (measured, estimated, said) | one screen, on demand | one script that **reads** the model-call and attention ledgers | 5 | what the stretch took, what moved |
| S2 declare | a line `name, how to read, attachments` beside the thing; a runner appends dated readings | show only | a `resources` file, a runner, readers anywhere | 2-5 a line | whether a number in his head matches the thing |
| S3 round ledger | S0 + S1 per round, his verdict in his words if he gives one; a correction may be kept as an S2 line | the agent writes it; limits sit where the builder cannot write | S0-S2 | 1 a round | whether rounds get anywhere |
| S4 a person as a thing | the same files about a person; he owns and deletes; limits there bind whoever faces him | a `ways` file; each line marked said / counted / guessed, dated, with n | the 12-22 draft (evidence per concept, by area, never one number); the preferences file `wf/` keeps | 10 | how he is read, in a form he can correct |
| S5 suggestion | today's way (ledger lines), the other way, a forecast per reading (kept, joined with the outcome later), ticks with "none of these" | shown where he already looks; silence = no change | S1 | 1.5 a slip | what is offered and what it claims |

**Touches existing cost or limit code: none.** S1 only reads ledger files. Parked until he has read that code himself: a job tag in the model-call ledger, the 80% notice, a refusal with doors, any cap that blocks, suggestion as a kind of question in the attention ledger. General form of all five: the attachment "what an agent meets at the limit" (show, tell, ask, refuse).

**The same steps in five scenes** (examples)

| scene | S0 by-products | S2 declared | S3 a round |
|---|---|---|---|
| Go program | model calls, git, test output | his 10 / 100 pointer numbers beside the count; command surface read by example transcripts | pour, he looks, a check is added |
| document | diff size, minutes open | "answers these 5 questions", read by a fresh cheap agent | rough draft, he reads, a question is added |
| running machine | logs, restarts | "comes back alone after a kill", read by a script | change, watch a day, add an alarm |
| he learns a way | answer times, typed characters | "felt load today", read by his tick | try a week, look, keep or drop |
| agent improves its tools | tool calls, tokens at session start | "an old job replayed gives the same result" | add a tool, replay, keep or delete |

Recipes for one scene, labelled so: Go counters by syntax tree; "tests first" (general: a reader fixed before the work); "stop at round 3" (general: a reading that stops moving is shown; he decides).

## 4. Measurement

| rests on | exists? | reuse |
|---|---|---|
| two times of a stretch | no (S0) | his sentence of 12-12 |
| his minutes | one clock, shown to answered, time away included | his ruling: look, think, answer are three times; a one-tick self-report beside it |
| agent work, money | model-call ledger built; subscription command-line use passes it by | read it; show the rest as "no reader" |
| how sure | repeated runs as a range: built 12-23, 6 of 8 = 75% (41-93%) | pour the same mud several times; where castings differ, no limit holds |
| is the shape good | price of a named next change: designed 12-22, ticked by him | any thing: a named question for a text, a named operation for a machine |
| can a text be understood | newcomer walk: built, fresh cheap agents | tests the text, not him |
| does a reader mean anything | "each measure is itself scored": design | a count that predicts nothing is offered for dropping |
| does the model of him fit | guess before asking, hit rate: written 11-14, never run | scores the model, not him |

Also built 12-23: a toy trust balance with grants (forgeable). Not templates (stopped 12-23): the exam, five readings, the stop rule, the judge that compares. Removed 12-20: costs declared by the object itself. Lessons: 128 questions at once got 19 answers, a picked page of 17 got 17; silence is not trust; understanding has only stand-ins, differs by area, is never one number.

## 5. Two weeks on the Go generator: one example with values filled in

Any day can be dropped or moved; each stands alone. His extra minutes: 15-30 a day (example).
1. S0 on the generator as it is; S1 for last week.
2. S2: two or three resources he names, shown per module; his 10 / 100 beside the real count.
3. The outer shape of one part: surface, kept format, fence, six examples, where the builder cannot write.
4. One edge part poured as mud two or three times from the same shape; S3 lines; a list of where the castings differ.
5. He looks from outside; each "wrong here" becomes a check; the AI offers inner seams.
6. Sculpt round; one measured resource in a named scenario; one small change by his own hand, timed, if he likes.
7. A sibling part built in stages with reports; two reports sampled against the truth.
8. The machine: rules and tools added so far, each with its case; one old round replayed.
9. S4: `ways` drafted from what he said and what was counted; he edits. S5: one suggestion with its forecast.
10. A request nobody planned, put to both parts: his minutes and tokens for each. S1 over the two weeks, forecasts beside outcomes.

Then the same files on something that is not Go (this investigation's own pages): if they need changing, the forms were not general.

## 6. Left out, and where this is most likely wrong

Left out: anything that blocks; changes to meters, limits or the attention ledger; one currency or score; a profile of him he cannot see; a machine that judges its own improvement; a fixed list of resource kinds.

1. **The general form may be empty.** "Name, reader, difference" forbids nothing, so all the help sits in the defaults, and those are the scene recipes he objected to. The test is the last line of part 5.
2. **Everything is weighed in his minutes, the worst-read column.** One clock, time away included, understanding without a reader. "His minutes as the common measure" is itself a presumption; on 12-21 he said money or time, rates free.
3. **Showing may change nothing,** and two agreed conclusions go against him: trust "not used up" against his 12-23 ruling; "a pointer count is a bad cap" was argued, never tried. The plan lets both be tried.

## 7. Decisions (tick; each has an open door)

**D1. How shall the whole be drawn?**
- [ ] Name + reader, difference of two times, optional limits (recommended; presumes the open form is worth its vagueness)
- [ ] Building, shape, ledger, with program, machine and user as examples
- [ ] No single picture yet
- [ ] Another way: yours

**D2. What comes first?**
- [ ] S0 and S1: two times and one statement over what already falls out (recommended; presumes seeing before declaring)
- [ ] S2: your own numbers shown on the Go generator
- [ ] The two-week example as a whole
- [ ] Nothing until you have read the existing cost and limit code

**D3. What may the file about you hold?**
- [ ] What you said, what was counted, agents' guesses, each marked, all yours to edit or delete (recommended; presumes being read is acceptable when visible)
- [ ] Only what you said or ticked
- [ ] No file
- [ ] Something else

**D4. Who may declare a resource on a thing of yours?**
- [ ] Anyone; it only shows; you drop what you dislike (recommended; presumes the list is cheap to read)
- [ ] Agents suggest, you tick each
- [ ] Only you
- [ ] Per thing; you say
