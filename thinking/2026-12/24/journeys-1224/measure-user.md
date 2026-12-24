Fable draft of journeys-1224, second wave: measuring for a model of the user, built on past material.

# measure-user: measuring toward a model of the user (journeys-1224)

Every number is an estimate; nothing was run or counted. Every list, zone and threshold is an example or a replaceable default.

## 1. Conclusion (five lines)

1. Measuring him is the same act as measuring a program, the machine or a process: a **reading** is a name, a way to get it (count, run, watch, probe, or ask), how sure, how old. A **line** of a model is a claim that predicts later readings. The mechanism does not know it is about a person.
2. A model of him is a short list of such dated bets. "Unmodelled" is the normal state of everything else, not a gap. (Presumes part of how he works repeats; his 16:08 words say so.)
3. Most evidence is free: he answers perhaps 20-100 questions a day. Instruments are not missing; rows are: tick or typed, seconds, overrides and his own sentences are not kept in one place.
4. Any model is tested his way (12-17: 「確定性的測算就是多跑幾次，記錄幾次符合要求」): a sealed guess before, the real reading after, wins and losses against a no-model guess, no score. A line that never wins is dropped.
5. The ability boundary is a set of such lines about (him, a kind of work, a form of presentation), read by agents as an interface: "what must I hand over here". It is advice to agents on form, order and depth: it answers nothing for him, withholds nothing, gates nothing; he reads, edits and deletes every line.

## 2. The general form, then examples

**P1. A reading and a line, about anything**
```
 READING  about: anything (he, a package, a rule, a journey, a pair of things)
          name: any word      got by: count | run | watch | probe | ask | someone's judgement
          value: its own unit or word      sure: n and range, or "said once"
          when, by whom, what it cost to get, good until
 LINE     claim -> what it predicts -> readings behind it -> scope -> born, last evidence, expires
          hits / misses / idle, counted from sealed guesses
 he:      "a naming question: he types"       program: "a change in parse/ breaks eval/"
 machine: "rule 7 prevents double commits"    process: "a stage report saves one redo in five"
```
Caption: his 12-21 words, 「測量這件事本身是一個函數…也可以是人類加入的」: the getter may be a script, an agent or him; the user model is readings and lines whose "about" is him.

Examples of readings about him, sorted only by what getting them costs him.

| reading (example) | got by; unit | noise | samples before it speaks | stale |
|---|---|---|---|---|
| **free by-products** | | | | |
| tick / typed / dropped / later | question row; share per kind | reads the pair (asker, him), not him | 20 per kind | when the asker's model or rules change |
| seconds to answer | shown to answered, while "back"; median | time away, batches | 15 per kind | weeks |
| override of the recommended option | row; x of n with range | the recommendation steers | 30 | per asker |
| rewritten afterwards; opened or not | git: lines he changed within 14 days, per tag; pages report an open (not today) | a changed need is not dislike | 8 jobs per tag | months |
| his words; "what is X"; asked to explain | his sentences; term, count, dates | echoing an agent's word | 3 uses = his word; 1 ask = unfamiliar that day | ends at his first own use |
| **probes he agrees to** | | | | |
| two skippable questions after an explanation; or "where is X decided", timed | right/wrong, seconds; a miss is booked on the explanation | recognising is not using | 3-5 per concept | halves in about 4 weeks |
| "which of these two" forms | first, second, same, each wins somewhere, cannot tell | order: swap sides | 10 pairs | months |
| one small unaided change | minutes; tests pass | dearest, most direct (15-30 min) | 1-2 per area | months |
| **asked outright, written by him** | | | | |
| what wins when two things each win somewhere; fields he calls his own; what he wants to learn; where no line may be kept | his sentence, dated | self-estimates err both ways | 1 | no clock: a count that contradicts it is shown beside it; he decides |

## 3. From readings to a model

**P2. The life of a line** (same for a line about a program or a rule)
```
 pattern seen a few times (default 3) -> CANDIDATE: guesses silently, changes nothing
   wins against no-model over 10+ guesses -> ACTIVE: agents may use it; visible to the owner
   a miss widens its range; repeated misses -> back to CANDIDATE
   no evidence by its date -> EXPIRED, kept as history
   the owner of the thing edits or deletes at once; [ ] "do not derive this again"
 the owner's own sentence outranks any count; a conflict is shown, never settled silently
```
Caption: born narrow, promoted by predicting, dropped by silence; for lines about him the owner is him.

Example: "reads Go fluently; predicts no syntax question in a review; evidence 14 reviews, 0 such questions, so under about 20% a review; born 12-10, expires 02-22". Others: "wants a picture for concurrency (4 of 5 pairs)"; "a typed answer means the options missed the point (11 of 13)".

**Keeping chaos out.** Scope starts at the narrowest place the pattern was seen; wider is earned in two or three places. A line may say "no pattern: do not predict", and the model may abstain. Context comes only from what he sets (afk, "tired"), never from guessed mood. The 11-14 warning stands: a model of him repeats old habits and hides new ideas, so "none of these" and free typing stay on every question.

**P3. Testing: sealed guess, then the real reading**
```
 before:  guess = one offered answer | "something else" | "cannot tell"   (stored, not shown)
 after:   hit / miss / abstained, credited to the lines used
 against: A = the default (for him: the recommended option)
 report:  model right where A wrong: 9     A right where model wrong: 2     abstained: 14
```
Caption: paired wins and losses, no accuracy score: comparing without quantifying, turned on the model itself; about 50 tokens a question.

## 4. The ability boundary as an interface

General form: lines scoped by (who, kind of work, form of hand-off) predicting what the receiver does with it. The same form gives "which model for which kind of task". Filled in for him and Go:

**P4. One way to draw it** (last 30 days; tags are free words)
```
 tag              min/100 lines  questions  his corrections  reads as  an agent hands over
 CLI, flags, I/O        4           0        3, all held      INSIDE   diff, two lines
 goroutines, channels  19           6        1, wrong         EDGE     sequence picture + race-test result
 cgo, unsafe            1           0        0, unopened      OUTSIDE  checks, and "nobody read this"
 SQL migrations         -           -        -                UNKNOWN  ask once, or probe
```
Caption: a dated contour, not a wall on him, read from review time, questions, whether his corrections held, and what he approved unopened.

- **As an interface.** His point about interfaces turned round: whatever agents do inside, what reaches him in a field meets these lines. The attention `standard` (plain Chinese, 500 characters, pictures) is already this at the general level.
- **Use.** Inside: say less. Edge: explain more, picture first. Outside: add checks (tests, a second reader) instead of explanation, and state what nobody understood. Unknown: do not guess. Learning is offered only where traffic pays (E2). He can always open anything.
- **It moves.** He learns (corrections that hold). He forgets (weeks of silence return an entry to "unknown"). The code moves away from him. A better picture moves it with no learning, so an entry names the form.
- **Other fields, general level.** May carry: how he decides (types when the frame is wrong), how he reads, his pace. Does not: knowledge, review speed, how right his corrections are, trust. His 12-22 words: comprehension is high in some fields, low in others; it is not folded into one number.

## 5. What the past work gives

- **Reusable.** The attention ledger (12-17, built): questions, characters, options, answer seconds. 12-22 resource-futures: `user.grasp` (range, n, forgetting), `user.bridge` (cost of one way of explaining), prediction and outcome recorded apart. His 12-22 ruling: what he understands is a private record he can see and delete, fed by his words and skippable checks. 11-14 ideas never built: a "don't understand" key, a retelling the agent guesses and he marks, later reversals, "fog of war" over code. 12-23 csv-trial: rates as ranges (6 of 8 = 41-93%). compare-noq: five answer words; the model's pick is not shown before he ticks. 12-21 human-ack: an acknowledgement is not an answer, nor a fast tick understanding.
- **Failed.** The 12-23 builds (exam, five readings, stop rule, compare-without-numbers) were stopped as bad as built: 「現在的東西都是他媽的垃圾，通通停掉」; no finer reason is recorded. Facts beside it: about 25 files of harness, run only on a fake model, no second of his review collected. My reading, not his: instrument first, reading never. 12-17: answer seconds include time away; what he says on the window's screen, his main channel, never becomes a row. Not found: a built model of him, decay rates.

## 6. Limits and risks

- **Measuring changes behaviour.** Counted ticks get ticked differently; probes teach; a recommendation steers. Agents can game it with options he always ticks, so typed answers and overrides are the valuable rows.
- **Small numbers.** 4 of 5 is 38-96%; most lines stay candidates for weeks.
- **Boxing him in.** "He does not read concurrency" stops agents showing it, so he never does. Guards: expiry, "unknown" after silence; only form changes, never access.
- **Private inference.** No mood, tiredness, health, or anything outside his work with agents. Rows stay in his user node; agents get active lines only.
- **His rule.** 「不要預設使用者會做啥行為，也不要去限制使用者」; 「不要訂死，自由一點，不要去預設」. A model is a presumption, tolerable only as an agent's marked, scored bet about form. No line is a reason to skip asking him unless he says so (D2). `user-building.md` said "no user model"; his 16:08 words reopen that; both are levels in D1.

## 7. Worked examples

**E1. Does the model earn its place?** One week, 120 questions. The no-model guess is right on 84. The model abstains on 30 and is right on 72 of the other 90. Paired: model right where no-model wrong 12, the reverse 4. A hint, not proof (1 chance in 13 by luck). 9 of the 12 come from one line ("a naming question: he types"): it goes active; three idle lines are dropped. Cost: 6,000 tokens, 0.03 USD.

**E2. The concurrency edge.** Six reviews a week touch goroutines at 19 min per 100 lines against 5 elsewhere: about 84 extra minutes a week, and one correction of his was wrong. Three offers: (1) a picture and race-test result with each review: 2,000 tokens each, saves perhaps 48 min a week; (2) learning: 150 min with the dip, saves perhaps 70 min a week, pays back in about 2 weeks; (3) checks instead: a second reader and the race detector, 0.40 USD a week; it stays outside. For cgo, touched once a month, only (3) pays. General form: (cost to move the boundary) against (traffic across it x cost per crossing).

## 8. Decisions only he can make

**D1. How much of a model of you**
- [ ] Only what I said or ticked, quoted
- [ ] Also lines counted from by-products, in a file I edit, tested by sealed guesses (recommended; presumes rows may be kept)
- [ ] Also probes, each kind when I agree
- [ ] None

**D2. What an active line may do**
- [ ] Change form, order and depth only (recommended)
- [ ] Also pre-tick an option, marked with its line
- [ ] Also stop asking for a kind I name, and tell me afterwards

Unfinished: `past-measure-2.md` not read; 11-14 originals taken from `past-measure.md`; no real row counted; the general form tried only on four one-line examples.
