Fable draft of journeys-1224, written before the user's 16:10 rule: the user seen as a building, who learns and may be given suggestions.

# user-building: the user as the third building (journeys-1224, fifth addition)

Every number is an estimate, for magnitude only; nothing was run.

## 1. Conclusion (five lines)

1. He has structure too (ways of ordering, words, what he skips, fresh hours, rulings, what he knows), with the qualities of code: coupling (what waits on him), understandability (can an agent guess his answer), debt (postponed decisions, ticks without understanding). Three buildings, one ledger; he owns all three and only he has goals.
2. He is chaotic, yet a model grows from by-products (questions and answers, his corrections, what he rewrote): his words and way of ordering in days, his comprehension and how sure his "yes" is in weeks. Mood, new ideas and the right to contradict yesterday are never modelled. Each line is an estimate with evidence, a date and an expiry; one tick deletes it.
3. His interface is a file he owns: what may be asked of him, in what form, what he is not asked, where his ability boundary lies; per field and general. It binds the callers, never him: a default with exceptions. When he steps outside it, agents follow.
4. The boundary is a resource fact: inside it judging costs him minutes, outside it hours or cannot be done. It tells agents where to explain, where to give checks instead, and where learning would pay. Learning is an investment: break-even = (learn + slower first jobs) / saved per use; it leaks when unused.
5. Trades, cheapest first: the machine adapts silently, adapts and tells, suggests he changes. A suggestion is a question booked on the asker. Never: nagging, repeating a declined one, scoring him, holding work back, presuming he follows. aos needs one folder he owns and one new kind of question; no hidden profile.

## 2. Pictures

**P1. Three buildings, one ledger**
```
             PROGRAM           MACHINE (AI+tools+rules)  USER
 structure   packages, seams   tools, rules, briefs      habits, words, rulings
 coupling    import edges      rules that fight          jobs waiting on his answer
 understood  can he read it    does he know his rules    can an agent guess his answer
 debt        lines unread      rules with no case        open decisions; blind ticks
 interface   Go types, formats tool signatures           user/interface (P4)
 changed by  agent, he ticks   agent proposes, he ticks  ONLY HIM; others suggest
 has goals   no                no                        YES: the other two serve his
```
Caption: the same four columns are booked on all three; the last two rows are where he stops being a building.

**P2. The model grows with time**
```
 fed by by-products: question/answer ledger | his corrections | what he rewrote | what he left unread
 DAYS (30 exchanges)      WEEKS (200+)                        NEVER
 his words for things     glance, or needs a picture          mood, tiredness
 how he gives orders      where he changes his mind           new ideas
 what he skips            how sure his "yes" is               contradicting yesterday
 right about 80%          right about 60%                     life outside aos
 one line:  concurrency: wants a picture | sure 0.6 (0.4-0.8) | 7 cases 12-03..12-22 | expires 01-22
 wrong:     he strikes it with one tick; or a surprise halves "sure"; no fresh case = it expires
```
Caption: a weather forecast, not a portrait: ranges, dates, often wrong, cheap to correct.

**P3. The ability boundary is a cost map** (judging a 400-line change)
```
 INSIDE   plain Go in his style      read at 300 l/h    15-80 min   explain in 3 lines
 EDGE     concurrency, new library   150 l/h, unsure    160 min     a picture first, then 1 example
 OUTSIDE  generated parser, mud      60 l/h or never    400 min     no explanation: CHECKS he can
                                                                    read (5 min) + 1.5 USD of tests
 the boundary moves: a 30-min learning met 4 times a month at 20 min each pays back on use 2
```
Caption: explaining outside the boundary wastes both sides; there the honest product is a check, or a suggestion to learn.

**P4. His interface: binds the callers, not the callee**
```
 user/interface          each line: written by him | proposed from evidence, ticked; with its date
 general   questions in plain short Chinese, tick boxes, a strange concept explained first
           not asked: names inside a package; anything a standing ruling already answers
 dev/go    reads Go fluently | decides architecture himself | generated parsers: checks, not reading
           concurrency: picture first
 ops, writing   empty until he or evidence fills them
 a module's interface: a promise; a break is a bug
 his: a default with exceptions, an age and a "sure"; he leaves it any time, without notice
   he reads the parser today -> the agent follows, books nothing against him, notes "exception 12-24"
   third exception -> one slip: "change this line?"
```
Caption: an agent that breaks his interface made an error; he cannot break it, he can only have changed.

**P5. Who adapts**
```
 a mismatch shows 3 times
   the machine can remove it and he sees no change .. ADAPT SILENTLY (parse his short words, retry)
   the machine can, but what he sees changes ........ ADAPT AND TELL (one line + how to undo)
   the saving needs his head ........................ SUGGEST (a slip)
   under 15 of his minutes a month .................. nothing
 machine adapts: his 2-min tick + 150 tokens a session      he adapts: 20-60 min and a dip
```
Caption: the machine bends first.

**P6. A suggestion slip**
```
 SUGGESTION (1.5 min of yours, booked on the agent that wrote it; waits in the statement)
 today: 14 questions this week answered by typing, 90 s each          [ledger: 14 lines]
 other: every question carries 2-4 tick boxes and "none of these"
 saves: 14 min a week    costs: 0.02 USD a week    risk: my options may steer you
 [ ] try a week  [ ] not now  [ ] never show this kind  [ ] do such things and just tell me
```
Caption: today's way, the other way, the saving in his minutes, money and time, the evidence; silence means "not now"; it is never sent to him while his own work is open.

**P7. Where the metaphor stops**
```
 a building: no will | measured as fully as you like | optimised toward its owner's goal
 he:  refuses without a reason | modelled only from his work with aos, every line visible to him
      | IS the owner: nothing optimises him; his debt is shown, paying it is his call
```
Caption: the metaphor makes his time and habits worth investing in; it is no licence to tune him.

## 3. Worked examples

**E1. What the model costs and saves.** Cost: none of his minutes to feed (by-products); 50k tokens a week to distil (0.25 USD); 2 min a week if he reads the new lines. Saves: 3 of 15 weekly questions pre-ticked from a ruling (4 min); explanations pitched right the first time (10 min); fewer wrong guesses redone (one 40-min redo a month). About 20 min a week for 2.

**E2. A wrong model.** The line "goroutine leaks: unfamiliar" is a month old; he has learned it since. Cost: a 3-minute explanation he does not need, each time: small. The reverse (the model says he knows; the explanation is dropped; he ticks blind) creates debt. So the offered default is lopsided: the model may add a picture or pre-tick an option; it never removes a question that is his or hides material.

**E3. Learning on the ledger**

| way | learn + dip | saves | break-even |
|---|---|---|---|
| tick boxes, not typing | 0 (machine side) | 14 min a week | at once |
| reports read at two fixed times | 0; agents wait up to 3 h | 6 re-entries x 10 min a day | day one |
| stating the shape as 5-10 checks | 60 min | 15-25 min of judging a job | 3-4 jobs |
| reading a behaviour diff, not code | 95 min | 20 min a review | 5 reviews |
| what each model is bad at (10 lines) | 20 min | one bad hand-off a week, 40-160 min | 1 week; stale in 3 months |
| a shortcut used monthly | 30 min | 2 min a month | never: it leaks faster |

Rows 1-2 are the machine changing shape. Rows 3-4 move the boundary of P3: they are what makes journeys 3 and 4 affordable.

**E4. His two modes.** 「讓使用者配合」: the machine switches a default and tells him; 10 s, he says "back" if he dislikes it; fits changes of form. 「提供建議給使用者」: a slip, 1.5 min; fits changes that cost him effort. Both are his choice; the fourth tick moves a kind from the second to the first.

**E5. What slips cost.** Five a week = 7.5 min. One in three taken, 15 min a week each: pays. One in ten, 2 min each: noise. Default for agents: write one only if (saving a month) x (chance he takes it) exceeds 15 min; at most one waits in a statement.

**E6. Coupling and debt, shown not pushed.** Six open decisions, 1.2 jobs waiting on each, agents assume meanwhile, one in five wrong at 40 min: 60 min a week hidden. On request: "open: 6; waiting: 7 jobs; assumed: listed". A tick "approved, not understood" lets him book debt himself; it is never inferred from how fast he ticked.

## 4. Risks and guards

| risk | guard |
|---|---|
| a wrong model agents trust: treated as who he was last month | each line has evidence, date, expiry (30 days without a fresh case) |
| a model that boxes or flatters: only "easy" things shown | the boundary changes HOW a thing is shown, never WHETHER; he can ask for anything |
| private things inferred | fed only by his work with aos; no mood, health, hours not named by him |
| a model he cannot see | plain text in his folder; one tick deletes a line; a deleted kind stays deleted |

## 5. Analogies (lesson; where it misleads)

- Pilot and cockpit: fix the cockpit first, train for what design cannot remove. Misleads: pilots must comply.
- A tailor's measurements: taken over many fittings, dated, redone when the body changes. Misleads: a body changes slower than a mind.
- Coach and athlete: one change at a time, the athlete decides. Misleads: his goal may change tomorrow.
- A doctor's advice: evidence, options, consent; care is the same after a refusal. Misleads: on goals he knows more.
- An API with a changelog but no compatibility promise: callers adapt. This is his interface exactly.

## 6. What this asks of aos; what not to build

- `user/` in his user node, three text files: `interface` (P4), `model` (P2 lines), `ways` (rulings quoted with dates, declined kinds). Agents read; they add only by quoting him or by a ticked slip. "Suggestion" and "model line" are kinds of question in the existing attention ledger. One statement section, on request: "three habits that cost most this week".
- Not to build: a score or streak, reminders, a hidden profile, behaviour toward him that changes without telling, any gate waiting for him to comply.

## 7. Uncertain, needs an experiment

- Does the model make agents guess better? 30 questions, the guess written before asking; this measures the machine, not him.
- Do tick boxes steer him? Count "none of these" over 20 questions.
- Is 30 days the right expiry? How long is a comprehension line true?
- Can a boundary be found from by-products at all, or only when he states it?

## 8. Decisions only he can make

**D1. When a better way of working together is found**
- [ ] Changes of form: do it and tell me; ways that need my effort: a slip (recommended)
- [ ] Always a slip first
- [ ] Nothing unless I ask

**D2. What the model of you may hold**
- [ ] What I said or ticked, plus estimates from my work (words, comprehension, how sure), each visible with evidence and expiry (recommended)
- [ ] Only what I said or ticked
- [ ] Nothing between sessions

**D3. Who writes your interface**
- [ ] I write the general part; agents propose field lines from evidence, I tick (recommended)
- [ ] Only I write it
- [ ] Agents write it, I strike what is wrong

**D4. How many suggestions**
- [ ] At most one waiting, in the statement I open (recommended)
- [ ] Only when I ask
- [ ] No cap; paid from the asker's account
