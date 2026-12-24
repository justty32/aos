This file lists what the aos project already thought, designed or built about measuring (the user, agents, cost, comparison), for the journeys-1224 thinkers.

Paths: T = `thinking/2026-12`, N = `thinking/2026-11`, Q = `thinking/quotes/aos-原話`. Nothing was run; "built" means the code or a recorded run was seen, not re-tested.
**Stopped 12-23** = he ordered the aos-C designs and compare-without-quantifying stopped, judged bad AS BUILT: 「現在的東西都是他媽的垃圾，通通停掉」 (`wf/progress/user-decide.json:63`). No finer reason was found; he then chose hands-on work instead (`wf/progress/later.json:110`). Ideas only; do not use them as templates.
Cost and limits: he has not looked at them carefully yet and must think more. Nothing there is to be changed.

## 1. Past measurement ideas

### The user
| Measured | Instrument; unit | Where | Status | Gives us |
|---|---|---|---|---|
| **His understanding, per concept** | `user.concept` = evidence (shown, checked, passed, asked, used); `user.grasp` = estimate from it (chance with a range, forgetting over time); `user.bridge` = effort of one way of teaching | T/22/resource-futures-1222/`types.md` T1, `README.md` | design only, not built, not stopped; he ticked (12-22) "a private record he can see and delete, fed by his words and skippable quizzes" | **a user model already drafted: start here** |
| His pace and window | `user.pace` (seconds per unit read, choice, typed answer); `user.window` (time offered now; a ceiling, never charged) | same | design only | his time, without limiting him |
| Attention | the attention kernel counts per item: `asks`, `notes`, `high`, `do`, `waiting`, `options`; counts per day / now | T/17/user-attention-1217/02; `proto9/lib/agent/attention` | built; shipped limits only warn | base of a user model |
| Reading load | same ledger: `chars`, `lines`, `terms` (foreign words), `figures` | same | built | a stand-in for comprehension, not comprehension |
| Answer time | `answer_sec`, shown to answered; median per kind of question; seconds | same, 07 | built | habits; but includes time away |
| Whether he understood | the plan says it CANNOT be read; only stand-ins: sent back, slow answer | same, 02 end | stated limit | the central gap for "understanding" |
| Comprehension by behaviour | a "don't understand" key; sent back to re-explain; folds opened; notes asking "what is this" | N/14/aos-brainstorm/03 (人39, 44, 47) | only an idea (agent's) | cheap signals with no "how many points?" question |
| Comprehension by quiz | the agent guesses how he would retell it; he only marks right or wrong | same, 人51 | only an idea | the nearest thing to an exam of understanding |
| Score validity | a score needs "for whom" and "when, in what state"; it is a spread, not one number; AI readers may not track human ones | same, 人48-50 | only an idea | rules for any user model |
| Code understood | "fog of war": each file records when a person last truly understood it; unit: area | same, 軟7 | only an idea | understanding of code as a stock that decays |
| His control | what a thing produced since he last touched it (commits, lines, mails) | N/19/aos-htop-1119/04 | idea; tried with hand-written numbers | distance built up by "go for coffee"; nobody records his touch |
| Review effort | seconds until he ticks a page (works / does not / don't understand); before that, lines that are not plain moves | T/23/aos-c1-1223/`review.py`, `stoprule.py` | stopped 12-23; no real seconds collected | how to price journey 4's "he spends time understanding" |

### Trust
| Measured | Instrument; unit | Where | Status | Gives us |
|---|---|---|---|---|
| Trust spent on adopting changes | balance starts at 0; each changed field costs 1 point; too little means it asks him; he tops up with `grant` | T/23/csv-decider-1223 | small experiment, run with a cheap real model | a working toy of trust as a resource; after a bad change: as usual (default), suspend, or zero. Hole: any agent can edit the file |

### Agents, models, comparison
| Measured | Instrument; unit | Where | Status | Gives us |
|---|---|---|---|---|
| Reliability | same job many times, count passes, print a 95% range; 4 CSV cases, one kept unseen: 6/8 = 75% (41-93%) | T/23/csv-trial-1223 | built, real cheap model | honest small-sample rates; one better run is often luck |
| Who decides "better" | replaceable decider program: same records, other rule, other verdict | T/23/csv-decider-1223 | built | keep readings apart from judgement |
| Work of one agent | exam: existing tests plus guardian checks in a sealed fresh copy; must fail a deliberately broken copy | T/23/aos-c1-1223/`exam.py` | stopped 12-23; fake model only | check the exam itself before trusting it |
| Five readings, never one score | correct, time, money/tokens, review, clean; unknown stays unknown | same, `readings.py` | stopped 12-23 | column set for comparing journeys |
| Cleanliness | lint, largest file as % of cap, import cycles, coupling edges, re-exports; counts | same, `measure.py` | stopped 12-23 | static counts: same family as his pointer budget |
| Code | counts, coupling, history; strength = "price of a named next change"; pointer COUNT is description only, one pointer outliving its buffer matters more | T/22/resource-futures-1222/`types.md` T4 | design only | direct argument about the pointer budget |
| Compare without numbers | a judge says first / second / same / incomparable / cannot tell; sides swapped; checked against his own ticks on 20 pairs | T/23/compare-noq-1223/agreed.md | stopped 12-23; throwaway probes only | "cannot tell" as a legal answer; calibration costs his time |

### Cost
| Measured | Instrument; unit | Where | Status | Gives us |
|---|---|---|---|---|
| Any cost | cost = later reading minus earlier one; kinds: used, held, per call | `proto9/spec/impl/std/limit/main.md` | specified | pointer uses are "held" or "per call"; peak stack fits less well (a peak is not a difference) |
| Algebra | compare, add, subtract, reduce to a number, convert with a named rate; a type may support only some | `proto9/spec/cost/type`, `cost/concept` | specified, built | an invented resource can say "comparable, not convertible" |
| Tokens, money, work time | model-call ledger; price per million; seconds | T/22/cost-step1..3-1222 | built | subscription CLI use passes it by; no hourly rate for him is produced |

Specified today for attention: `proto9/spec/agent/attention/` (main, main-user, main-user-who, as-attention, as-attention-reach, standard, butler). For cost: `proto9/spec/cost/` (type, concept, money, time, hourly). For limits: `proto9/spec/impl/std/limit/`.

## 2. His own words
1. 12-12, Q/第457段起.md:4 「資訊量*理解難易度，你得幫我控管」
2. 12-12, Q/第502段起.md:4 「所謂成本，就是兩個時間點的state的差距。」
3. 12-13, Q/第555段起.md:12 「"給我挑"<-這會消耗我的注意力，這是成本，盡量不要。」
4. 12-17, Q/第722段起.md:4 「確定性的測算就是多跑幾次，記錄幾次符合要求。」
5. 12-20, Q/第739段起.md:13 「使用者可理解性/注意力等等，才是一個很重要的資源，和token一樣。」
6. 12-21, T/21/resource-framework-1221/user-1221-addendum.md 「測量這件事本身是一個函數，而agent本身也是一個函數，所以也可以是人類加入的，比如人類可理解度，就可以是讓人類打分。」
7. 12-22, T/22/rf-talk-1222/words.md:14-15 「比如人類理解力，可能在某些領域比較高，某些領域比較低」「不可以單純弄成一個數字」
8. 12-21, Q/第749段起.md:11 「要比或計算，就是盡量先收斂到這邊再來做。換算匯率就自由一點」 (「這邊」 = money or time)
9. 12-23 (voice), Q/第769段起.md:7 「不管是单位时间或单位金钱或单位的使用者注意力，它能达到效果多少？」
10. 12-23, T/23/direction-1223/rulings.md:13 「如果他持有"使用者信任度"這個資源，那就消耗這個資源。消耗太多就必須去尋求使用者認證」

## 3. Five lines
1. **Reusable now:** the attention ledger, the cost rule "later reading minus earlier one" with types that may refuse conversion, and repeated runs printed as a range.
2. **Reusable as a toy:** the CSV trust balance and its swappable decider: trust is already spent, topped up and asked for there, and can fall after a bad change (off by default), but it is forgeable.
3. **Stopped 12-23:** the aos-C exam, five readings, stop rule and compare-without-numbers; he called them garbage and no finer reason is recorded. Fact: the main exam ran only on a fake model and no review seconds of his were ever collected.
4. **Designed, never built:** the per-concept record of what he understands (12-22) and the 11-14 signals for it (don't-understand key, right/wrong on a guessed retelling, fog of war over code). The 12-17 plan says understanding itself cannot be read, only stand-ins.
5. **Not found:** a model of his speaking habits, trust that differs by area, HIS understanding of a codebase kept as a number, and any budget set on pointers, struct fields or stack.
