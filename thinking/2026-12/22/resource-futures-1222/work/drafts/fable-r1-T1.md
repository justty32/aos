fable's round-1 draft for T1 of resource-futures-1222: the user's attention and understanding as resources, in five scenes of one future week.

# T1: the user's attention and understanding

Today attention counts one thing: how much an item costs to read (`chars`), per asker. The scenes need the other side too: what the user has to give right now, and what he already knows.

## 1. Scenes

**Tue 10:40, in a meeting.** A calendar probe says he is busy until 11:30; phone face down, watch on. A worker parks a round: two names for a spec folder, 180 `chars`, needs a decision. Focus reading: watch, glance only, 10–30 s. The item converts to 70 s at his watch pace and needs more than a glance: held. The asker's `check` answers "not before 11:30", so it takes other work. At 10:52 the live disk fills: a `high` note of 14 chars fits a glance and goes to the watch.

**Tue 11:34, toilet.** Phone, one hand. His ledger says phone sessions at this hour last 3–5 min. The batch is built to fit 240 s: three tap-only asks, the naming one first. An ask that needs typing, and one whose text leans on "epoch" (no evidence he holds it), wait for the desk. He answers all three in 150 s; his pace table gets three new predicted/measured pairs.

**Tue 19:10, train home, tired.** He took 31 asks today (usual 18) and his last answers took twice his usual time: focus left is estimated low. No decisions are offered. Tomorrow's review needs "one-hop conversion"; he holds "currency exchange" and "unit"; the gap is two concepts. He gets one read-only piece, 280 chars and a figure, built on currency exchange, with an optional one-tap check. He taps wrong. It is booked as "this explanation failed for this reader", on the explainer's account, and is not shown again in that form.

**Sat 14:00, hiking** (`hu afk 出門玩`). A design trio is blocked on a fork; parked agents burn nothing, so it waits for Sunday night's digest. At 14:20 a quota wall will cut six live rounds at 15:00: 900k tokens already spent, $4.10 by the price table. One yes/no tap is 15 s at his holiday hour, $0.60. Money against money, the note goes out. Both readings are recorded, so on Monday he can replay why he was pinged.

**Mon 09:30, desk, fresh.** A 50-minute free slot. Three waiting decisions all lean on "assessment vs measurement", which he has never been shown. Order: teach it, one check, then the three asks: dependency order, not size order. A week later he writes 「這是宣稱不是量測」 in his own letter; an agent measurer books it as evidence, with no quiz.

## 2. Resource types

- **`user.attention/v1`: what one item takes (demand).** Counters `chars`, `terms`, `figures`, `options` (today's), plus `decisions`, `typed` (answers that need typing), `breaks` (pushed to him, not pulled by him). Measured by the attention program at entry. Compare field by field; mixed is `incomparable`. Hub: time, with a required input `user.pace/v1`: his seconds per char, per option, per break, per device. Pace plays the part of the price table.
- **`user.focus/v1`: what he can give now (supply).** Current levels, all estimates with a low and a high: `slot_sec`, `depth` (0 glance, 1 tap, 2 read, 3 decide, 4 learn), `left` (share of today's capacity); label `device`. Sources, kept as separate views: his own word (`hu afk` note), a calendar probe, attention's ledger, the butler. Compare: another `device` is `incomparable`; so are a longer slot at less depth, and overlapping ranges. Hub: time, through `slot_sec`. It is never spent or added; it is the limit side of "cost in X against a limit in Y".
- **`user.concept/v1`: evidence about one concept.** One series per concept. Counters `shown`, `checks`, `passed`, `asked` (he asked what it means), `used` (he used it rightly); `last` evidence time. All measured. Mastery is not stored: it is `.scalar` with inputs `now` and a forgetting model, so the clock stays an input. Compare only within one concept. No hub: knowing is not spent.
- **The gap is not a type.** An item or page claims `needs.concepts` and `traits.teaches`. Matching `needs` against what he holds gives the missing list; each missing concept's page has its own claim. The gap's cost is those claims merged, in `user.attention/v1`, then time, then money.
- **`cost.hourly/v1`** stays the price of his hour, one reading per situation (desk, meeting, holiday, tired).

## 3. Measured and estimated

- **Measured:** an item's size; shown and answered times; the device that answered; asks taken today; checks passed; "what is X" follow-ups; his own use of a term.
- **Estimated:** slot length, focus left, mastery, read time of an unseen item, the cost of a break, the worth of his hour.
- **Never measured:** understanding itself. A right tap among three options is a one-in-three guess; evidence carries weight, not truth.
- **Correction:** each estimate used in a decision is recorded with it. The attention ledger later supplies the outcome under the same item id (70 s predicted, 150 s measured; "holds it" predicted, check failed). Refitting gives a new pace or model reading with a new time; old decisions replay with the old one. Shown-to-answer time is biased: he may have walked away.

## 4. Strains on today's design

- **Ranges.** A stat is flat numbers. Focus and mastery need low/high; compare on overlapping ranges should answer `incomparable`. The kinds table has no such kind.
- **A limit that moves.** `limits.json` holds fixed maxima. Focus is a limit that is itself a reading, different each hour.
- **Prediction and outcome.** The design records a decision's inputs but has no join from a prediction to what happened. Every correction above needs it.
- **Walking `needs`.** The gap is a walk over prerequisite claims; the framework does no search, so the walk is a caller's rule that many callers would repeat.
- **Concept names.** Concepts taught by a spec page can be named by its path; general ones ("mutex") have no home.
- **Privacy.** These readings say when he is tired and what he does not understand. Askers should get only "not now, after 11:30", never the reason. A cost type says nothing about who may read it.
- **Investment.** Teaching costs attention now and lowers every later item's cost. Costs here only go up.
- **Value.** Interrupting him needs the asker's cost of waiting. A `rate` claim carries it, but nothing checks claimed urgency.

## 5. Forks for the user

**F1. May the system test him?**
- Only passive evidence (his words, follow-ups, answer times): free, slow, covers only what he writes about.
- **Also one-tap checks on explanations, always skippable (my pick).**
- Scheduled reviews as in spaced repetition: best estimates, spends the attention being saved.

**F2. How much of his day may it sense?**
- Only what he says (`hu afk`, a stated timetable).
- **Also his calendar and attention's own ledger (my pick).**
- Also phone signals (location, motion, screen).

**F3. Who sets the price of his hour?**
- One flat number.
- **A small table he writes per situation; the system only suggests changes from what he actually answered (my pick).**
- Learned from behaviour, shown to him afterwards.
