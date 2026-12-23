Fact pack for compare-noq-1223, stage 1: his two questions, the window's reading (marked), what aos already compares without a number and what it cannot; facts and pointers only, for the three designers.

# Pack

← [README](README.md)

Collected by reading, 12-23, from the working tree; one throwaway probe was run (section 3). Sheets: [cost-limit](facts/cost-limit.md), [existing](facts/existing.md), [his-words](facts/his-words.md). Paths under `proto9/` unless noted.

## 1. His words

Today, on alt's screen, verbatim:

> 「另一個去幫我想想，我們現在都說要量化，再來比對，那是否可以不量化就去比對呢？介面能提供支援嗎？」

**Reading (alt's, not his):** so far what aos compares is first turned into a number; he asks whether two things can be compared without that, and whether the interfaces can support it: which of two answers is better, is this tree the same shape as that one, is this change cleaner, has the agent done what was asked, which question should he see first. Any number there would be invented.

Earlier words that bear on it (more, with places, in his-words):

| Where | His words | Reading (the host's) |
|---|---|---|
| 758, 12-21 | 「首先是有些可以量化的東西，不然你if/else沒得用」 | the source of "quantify first" |
| 761, 12-21 | 「想遵守就遵守，不遵守也沒差的可選項」 | the five structures, that one included, are optional |
| 755, 12-21 | 「要提供的包括比大小的方式，濃縮成數值的方式，與其他成本合並或轉換成別的成本格式的方式」「比如比大小，kernel不需要實作那些，反正就是跑相關的.bigger之類」 | he listed comparing and reducing to a number as two different operations |
| 496, 12-12 | 「寫一個函數，只要傳回true，那就代表符合。」「我也在想是否可以傳回數字，然後可以多比對幾個。」 | fits or not came first; a number is for ranking several |
| ruling 4, 12-23 | 「丁 不訂死」 | which version wins: no fixed way |
| 12-23 | 「不要只限制數字。或者說可以限制，但要說清楚你要限制啥」 | on cost types in a limit table |
| ruling 5, 12-23 | 「選項這塊最好是勾選，不然我還要花時間打字。」 | when he is the one asked |
| 585, 12-13 | 「"給我挑"<-這會消耗我的注意力，這是成本，盡量不要。或許應該有一個審查部門來做這件事」 | asking him to pick is itself a cost |

Not found: any earlier sentence of his asking to compare without numbers. Searched by keyword, not read end to end.

Binding: `direction-1223/rulings.md`, `unfix-1223/agreed.md`, `wf/workflows/dispatch/aos-teams/11-問他之前.md` (four bins). aos-C today: 「以介面為重點。」; its five readings (review time, money, running time, clean, correct) are not merged into one score.

## 2. What already compares without a number

| Kind | Today | Answers |
|---|---|---|
| One thing against a statement | decl files: "X fits Y" when every required check exits 0. Only the exit code counts; no "cannot judge"; the record is the runner's own matter | fits / does not fit |
| Same or not | `aos-blueprint build`: target, cwd, env names, files byte by byte: `differs`. Trial `aos-c2-1223/shape.py`: `same shape`, or `+ / - / ~` lines | same, or what differs |
| Order | cost concept `comparable`: "The order is partial. `incomparable` is an answer for the caller to handle, not a failure." | `smaller`, `equal`, `bigger`, `incomparable`; cannot answer (a value is missing): exit 1 `missing` |
| Dominance | the declared `compare` rule of a cost type: field by field, some smaller and some bigger = `incomparable`. Its fields are numbers; they are not merged | the same four |
| One of a set of words | the decider contract `trial-1`: any program; the question brings its allowed words (`new`, `old`, `ask`); it may ask a model or a person; a failure is `hold`, never an answer | the offered words, plus `why` |
| Ordering many | attention's `next`: level, noted or not, nearer, fewer characters, figure, first come. Asks no model. "Not settable yet" | a list |
| Severity words | eca guard: allow, note, unsure, deny | a word |

`scalar` ("one number") is a separate, optional concept: it "can lose information and never replaces `compare`". `eca.load` and `eca.scope` have `compare` and no `scalar`, on purpose.

**So the reading "everything is first turned into a number" is only partly true.** What does ask for a number:

- Limit tables: a reading "is a number", the only rule is `max`, all three judges in `lib/` do `<=`. **No limit ever calls a cost type's `compare`.** `impl/std/limit/ways.md` already says "a nonnumeric reading defines how to compare two values", but not how.
- The declared compare rule takes number fields only; a word field (label) can only be equal or not.
- An operation of a cost type must not use a clock, network or changing file: so `.compare` cannot be a model or a person as written.
- The words are about size: `bigger` is not `better`.

## 3. Probe, run today

In scratch, two invented cost types whose only field is a word, each with a small `.compare` program, checked by the repo's own `check-type`, `check-comparable`, `check-scalar`:

- `stage` (draft < reviewed < adopted; an unknown word is `incomparable`): fits `cost/type` and `comparable`, does not fit `scalar`. **A type with an order and no number at all is legal today, without changing a line.** No such type is in the spec yet.
- `cycle` (rock, scissors, paper): **also passes `comparable`**, though its page demands transitivity. The page says it is not tested.

## 4. Judged comparisons: what is recorded

- `aos-c1-1223/record-format.md` (`calls.jsonl`): `id, parent, by, at, input, output, outcome, assumed, refused, touched, spent, origins, gaps`; extra keys allowed. `by` = who was called; input and output are `name#hash`; `spent` holds model calls, tokens, usd, seconds, asks; his review is a row with `by: "user"`. No key for a verdict.
- The trial's `decisions.jsonl`: `question, answer, meaning, why, why_user, seconds, failure, by`.
- The shipped aos-C decider: `new` if something is better and nothing known is worse; pulled apart: `ask`. The shipped CSV decider falls back to `old` when mixed.
- Trust: adopting spends a balance kept by the user's keeper, which starts at 0; `ask` puts it to him.
- Attention `decide`: 2 to 4 options, one recommended; answers are free text in his words; nobody checks who answers.

## 5. Duet's limit table (alt's summary; the text is not in the repo)

A reading's answer has one of three shapes: a number, one of a fixed set of words, one cost-type value. A rule has exactly one of `max`, `min`, `in`. An optional `by` names a judging program, with one sentence on how it judges.

## 6. Honest evidence

- Success is stated as a range: 5 of 5 passes is 57-100% (95%). The CSV trial tells him 「試的次數少，這個差別可能只是運氣。」, and no decider there takes that into account.
- Nobody has measured a judge: how often a model gives the same answer twice, or when the two things are shown in the other order. No pairwise judging by a model exists in `spec/` or `lib/`.

## 7. The next line

tree-text-1223 (running now) designs how a live tree is turned into text. It needs to compare two descriptions, or two versions, of a process: test case (b).

## Not read

Duet's own draft; most function bodies; `spec/claim/write.md`; his paragraphs outside 749-778 except by keyword. Whether other existing types pass their checks was not run.
