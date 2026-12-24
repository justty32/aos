This file is the wider second pass over all of `thinking/` for journeys-1224: past work on modelling the user, understanding, trust, interfaces and measuring that `past-measure.md` lacks or only names.

Paths: O = `thinking/2026-11`, T = `thinking/2026-12`, Q = `thinking/quotes/aos-原話`. BR = O/14/aos-brainstorm. Read only; "built" = a recorded run or code was seen, not re-tested.
How wide: `aos-原話/`, `aos-濃縮版原話/` and `user-advice/` were read through; October and November were searched by keyword and only the hits read; December in named folders. `thinking/user/` does not exist.
Ideas marked "agent's" were never his words.

## 1. Items

### A model of the user
| What | Instrument; unit | Where | Status, why | Gives us |
|---|---|---|---|---|
| Understanding per concept | evidence `user.concept`: shown, checks, passed, asked, used (recognise or apply); estimate `user.grasp`: p, lo, hi, n, with forgetting; "what is missing" = walk back over what a concept needs | T/22/resource-futures-1222/types.md T1 | design; he ticked all 8 recommendations 12-22, no plan followed; a code and spec search finds none of it | the ready draft of a user model. Unknown is unknown, not 0 |
| Rules around it | he sees it and can delete it; sources are his words and skippable quizzes; a right answer proves that example only; a wrong one counts against the explanation, not him | same README ruling 2; scenes.md | first two ticked by him; the rest are scenes with invented numbers | fits "do not restrict the user" |
| Understanding as a resource | not used up; grows with use and saves attention. By area; never averaged: the weakest area the job needs decides | T/22/rf-talk-1222/proposals.md | agent's proposal, on his sentences 6-9 | stock (understanding) against flow (attention) |
| Profile that writes itself | grown from the traces of his replies; he only says "not like that" | BR/03 人55-56 | agent's idea; today only prose preferences | cheapest way to keep a model |
| Words he already knows | a personal list; a word outside it is swapped or explained | BR/03 人33-34 | agent's idea; `terms` counts all foreign words, not unknown ones | first concrete piece of "ability boundary" |
| Stand-in that guesses him | hide his replies to 43 past questions, let an agent guess; hit rate = how predictable he is | BR/05 E3, BR/03 人19 | experiment written, not run then; no later run found | a test for ANY user model. Warned: it repeats old habits and never says "the question is wrong" |
| His decision behaviour | replies on tick pages: not as recommended, unopened, skipped, notes. 128 questions at once: 19 answered; picked page of 17: all 17 | BR/01a:41-62 | real data, November | amount and placing change what he answers. Hole: no reply times |
| Meaning of silence and "take the recommendations" | understood, trusts, bored, or did not read | BR/04 #1-2 and its contradictions; BR/03 人37-38 | agent's ideas; they contradict each other | do not book silence as trust; record HOW each ruling came about |

### Understanding of code
| What | Instrument; unit | Where | Status, why | Gives us |
|---|---|---|---|---|
| Area understood | per file, when a person last really understood it | BR/03 軟7 | agent's idea | the stock; needs his touch recorded |
| One-glance check | show him one new folder now and then; frown or skip = slim it down | BR/04 #12 | agent's idea | spot check, not full review |
| Strength of structure | price of a NAMED next change, tried in a scratch copy: seconds, chance of breaking | T/22/resource-futures-1222/types.md T4 | design; named changes for key modules ticked by him | tells when the mud needs sculpting |
| Counts in code | pointers, casts, longest function, public symbols, who embeds a struct | same | design. Both designers: pointer COUNT is description only; danger is a pointer outliving its buffer. Each measure is itself scored: did it predict later fixes? | a check on every invented budget: does this number predict anything? |
| Do newcomers understand the docs | fresh cheap agents walk fixed stations; say in three sentences what aos is; pass / half | `wf/workflows/testing/04`; T/22/newcomer-r5-1222, newcomer-r6-1222 | built, run in rounds; station 1 passed first in round 5, after the readme was fixed | a working exam of understanding: it tests the TEXT, through agents, not him |

### Trust, risk, judgement
| What | Instrument; unit | Where | Status, why | Gives us |
|---|---|---|---|---|
| Agent record | assigned, passed first, repaired, rejected, escaped later; rating as a range; its own "sure" is scored too | T/22/resource-futures-1222/types.md T2 | design | could feed a trust balance; the 12-23 toy is fed only by his grants |
| Sampled judging | an agent judges what no test can; samples compared with his verdict; the judge is scored | same README ruling 3 | ticked by him, not built | trust without his reading everything |
| Risk | three levels: undoable, redo, irreversible (a gate, never a price); not one number | T/22/rf-talk-1222/risk.md | proposal; he said risk matters; bearer, algorithm and kernel may each set it | how far "go for coffee" can go |
| Whose view | the user's own record of how a thing really behaved, beside what it claims | T/20/decl-trust-view-1220 | idea; he said aos does not handle it for now | trust as evidence, not score |

### Measuring itself
| What | Instrument; unit | Where | Status, why | Gives us |
|---|---|---|---|---|
| A measurer is a function; a person can be one | declared claim and others' assessment kept apart; `human.read` with field `understandable` | T/21/resource-framework-1221/design.md | designed on his words; no human measurer found built | his score has a place, but costs attention |
| Forecast and outcome | two records joined by id; the forecaster is scored | T/22/resource-futures-1222/types.md | design | "this will save you time" can be checked later |
| Look, think, answer | three times of his, not one | T/23/direction-1223/rulings.md:15 | his ruling is the format of questions and what costs him; splitting the timing is the window's reading; only one clock exists (shown to answered) | the real unit of attention |
| Three readings of a function kept apart, no combined score | repeated runs: pass, self-consistency, tokens/time | O/07/tool-evolve, O/07/impl-plan | built in the previous prototype | he chose "no single score" already on 11-07 |

## 2. His own words (new here)
1. 11-07, O/07/tool-evolve/README.md:15 「metainfo評估中可以加入"人類可理解性"，這需要使用者(也就是我)參與評分。」
2. 11-07, O/07/kb-ideas/README.md:77 「可以先用AI的角度去評價。一個值可以細分這樣。啊有需要我評分的話要等我有空」
3. 11-13, O/13/any-resource-os/00-使用者原話.md:37 「人類理解他需要多久？」 (of the function a=1+2)
4. 11-14, BR/00-原話.md:7 「人本身也是一個外部計算單元，取得好不好懂這個值就靠這個，然後這個計算單元有些特性，比如他一次只能處理一些事，並且很慢很懶www」
5. 11-24, O/24/aos的目標-1124/00-使用者原話.md:11 「從token用量到人類可理解性，再到更專業更細分的程式碼耦合度等」
6. 12-08, Q/第228段起.md:11 「我們在使用C stdlib的時候通常也很少有人會去看.c，都是只看.h.」
7. 12-11, Q/第423段起.md:8 「失敗這東西，必須先有一個可檢驗標準，以此爲基礎去判斷失敗與否。」
8. 12-19, Q/第725段起.md:4 「讓人類使用agent時的軌跡作爲原始碼，去編譯出新的agent網路架構」
9. 12-21, Q/第749段起.md:12 「這些計算函數，可能本身就是會隨時間和環境變化的，就像你說的，有可能我很急，所以一個小時對我來說很貴」
10. 12-22, T/22/rf-talk-1222/words.md:12 「人類注意力、理解力也是這類硬資源。」
11. 12-22, same:14-15 「比如人類理解力，可能在某些領域比較高，某些領域比較低」「不可以單純弄成一個數字」
12. 12-23 (voice), Q/第769段起.md:6 「你界面只要符合某些东西，然后 a o s 就可以帮你管理」

## 3. Five lines
1. **Start from 12-22, not from zero:** a user model by concept (evidence, estimate with a range, forgetting), private and deletable, was drafted and he ticked its privacy rule. It was never built, and was not in the 12-23 stop order.
2. **His steady line since November:** understandability is a resource, a person can be the instrument, it differs by area, and it must not be squeezed into one number.
3. **Real data about him is thin:** the November tick pages, the attention ledger, and the trust toy's grants. No quiz, retelling or stand-in test on him was found run.
4. **Failed or warned against:** 128 questions at once (19 answered); reading silence as trust; AI readers as proof that he understands; counts (pointers) as if they were danger.
5. **Not found (November and October only by keyword):** his speaking habits as a model, trust by area, a price for interfaces against freedom inside, suggestions that "sculpt" the user, and counted code budgets shared out by module importance.
