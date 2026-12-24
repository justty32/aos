Thinker D of resource-plan-1224: lessons from other fields, further scenarios, goal presets and how meters are gamed.

# wide: other fields, odd goals, bad meters (thinker D)

## 1. Conclusion (five lines)

1. The four aspects are not four currencies. Money and quota can be bought or refill; clock time and his attention perish; his understanding is a stock that leaks. Most arrows run one way: money buys agent work, but nothing buys back his afternoon.
2. So do not convert his attention into money (here I differ from the 12-22 study, which made money and time the meeting points). Treat attention as the fence: first fit inside it, then optimise the rest. That is also how to "compare without quantifying": order and classes (triage), not sums.
3. Cleanliness, coupling, understandability, habit-fit and security are not costs to add up; they are states of the artefact. A job declares the change it makes to them (a loan or a repayment); the interest is paid later in his reading minutes.
4. Prices change with the hour: quota that resets tomorrow is free today, his attention in the last hour is dear. A goal preset ("protect my afternoon") is just a named set of such prices plus one fence.
5. Every meter will be gamed by the agent it measures. Measure with by-products (ledger, diff, tests, how much he rewrote), show before blocking, and block only real dollars.

## 2. Pictures

**P1. The whole field, with one-way arrows**
```
   MONEY/QUOTA --buys--> AGENT WORK --makes--> ARTEFACT (code + its states:
     ^  refills on a date     |  ^                clean, coupled, safe, "his")
     |                 saves  |  | steers              |
     |                 clock  v  | (answers)           | must be read
   (no arrow back)     CLOCK TIME    HIS ATTENTION <---+
                       perishes      perishes, ~4 h/day (est.)
                                         |
                                         v
                                  HIS UNDERSTANDING (stock, leaks ~weekly)
                                  = he can still steer and take over
```
Caption: money turns into work easily; only his attention turns work into understanding, and nothing turns back into attention.

**P2. A day of attention as a battery**
```
09:00 [##########] 240 min (est.)   reserved for his own thinking: 60
11:00 [#######   ]  deep review here
14:00 [####      ]  questions only in batches
16:00 [##        ]  tick-box only, no new concepts
17:00 [#         ]  hand-over note; agents switch to "nobody watching"
```
Caption: the same question costs more at 16:00 than at 09:00; the system should know what hour it is.

**P3. Quota as a tank, dollars as a tap**
```
 weekly plan            API key              local model
 |~~~~~~~~|  refill     ====o  $ per drop     [slow drip, free]
 |########|  Mon 09:00  no bottom!            never empty
 |###30%##|  left: free today, gone tomorrow
```
Caption: three sources: use-it-or-lose-it, pay-per-drop with no floor, slow-but-free.

**P4. The ten-second dashboard (plain text, one screen)**
```
today 15:40   leaves 17:00
me      [####......]  95 min left of 240   queue 4 items (~11 min)
quota   [###.......]  30% left, refills Mon 09:00
dollars [#########.]  $18.20 left of $20   rate normal
debt    understand -1 (2 files unread)  clean 0  security 0
next    [x] answer 2 tick-box questions (3 min)   [ ] read diff A (8 min)
```
Caption: bars show what is left; one debt line; the next step already ticked.

**P5. Ask now, or guess and maybe redo**
```
cost to him
  ^   interrupt now (2 min + ~10 min to get back, est.)
12|------------------------------------------
  |                         guess, he sees the redo (p x 5 min)
 2|--batched ask-----------/-----------------
  |                   /
 0+--guess, tests catch it (he never sees)---> p(wrong)
        0.4
```
Caption: ask only what tests cannot tell and what cannot be undone; everything else is guessed and marked.

## 3. Examples (all numbers are estimates)

**E1. The 137 USD day.** Usual rate about $2/h; that day about $17/h for 8 h. A rate alarm ("3x usual for 20 min") fires after about $6 extra; a daily envelope of $20 with a hard stop caps the loss at $20. The meter costs one ledger read a minute and zero tokens. Lesson: alarm on rate, stop on envelope, total is too late.

**E2. Quota resets tomorrow.** 30% of the week is left, about 6M tokens, worth nothing after 09:00. Burn it overnight on three cold reviews and test writing. Without an output cap: 3 reports x 300 lines = about 30 min of his morning; the "free" quota cost him an eighth of his day. With a cap ("one page, 20 lines, findings ranked"): 5 min.

**E3. Learning a library together.** Artefact only: 30 min clock, 200k tokens, he could explain about a fifth of it. Teach-while-building: 90 min clock, 350k tokens, 25 min of his attention, he can explain it back in five sentences and change it by hand. Twice the tokens bought independence from the quota.

**E4. Review queue.** 12 items waiting, 3 min each = 36 min, but he has 20 min left. Items older than a day cost about 1.5x (context gone). A queue limit of 5 makes agents stop producing and start merging their own items into one summary.

## 4. Other fields (lesson -> thing to steal)

- **Economics.** A price is what you give up, and it moves; an agent's noise is a cost another party pays -> a shadow-price table per hour, and the asker pays from its own account.
- **Operations research.** "What fits before he leaves" is a knapsack over attention minutes with a deadline -> at T-60 min pick by value per attention minute, then only unattended-safe work.
- **Real-time systems.** Plan for the worst case, not the average; when short, drop the low-criticality task whole instead of degrading everything -> each job declares a worst case and a degrade ladder (big model, small, local, stop with a note).
- **Cloud FinOps.** Showback comes before chargeback; reserved capacity vs on-demand is exactly plan vs API key -> a daily statement, alerts at 50/80/100%, anomaly alerts on rate.
- **Human factors.** An interruption costs the recovery, not the question; many decisions make later ones worse; reviewing everything decays into stamping -> batches, pre-ticked defaults, risk-weighted and sampled review.
- **Software economics.** Debt carries interest; delay has a cost; the code takes the shape of the team (here: of the agent tree) -> a debt line per quality, and an agent tree he drew himself.
- **Game design.** Players accept stamina and cooldowns and hate invisible meters -> a price tag on every ask ("about 2 min of you") shown before, not after.
- **Personal finance.** Envelopes per purpose; pay yourself first -> reserve 60 min of his own thinking that no agent may touch; one statement a week.
- **Medicine.** Triage orders patients by class without scoring them; consent spends attention in proportion to risk -> three classes of question (must, may, never) and a consent step only for what cannot be undone.

## 5. Scenarios beyond Go (dominant aspect; the conversion)

1. Holiday run, nobody watching: money/quota; attention is zero, so every question becomes a marked guess.
2. Last hour before he leaves: his attention; convert open questions into one hand-over page.
3. Quota resets tomorrow: quota; free tokens into reviews, capped so they do not become reading.
4. Expensive model, cheap question: money; a router that tries small first, pays 2 calls when wrong.
5. Swarm of small agents vs one big: his attention; parallelism buys clock time with review load.
6. Review queue too long: attention; agents spend tokens to shrink their own output.
7. Learning a technology together: understanding; tokens and clock into what he can explain.
8. Incident at night: clock time; spend any money, wake him only by class "must".
9. Long refactor: understandability; each step must leave the debt line at zero or say why.
10. Second machine: time; moving work costs set-up attention once, saves clock daily.
11. Agent that keeps asking: attention; its account runs dry, it must guess or batch.
12. Agent that never asks and is wrong: money and trust; a marked-guess list he can scan in 1 min.
13. Onboarding a colleague to AI-written code: a second person's attention; understandability pays twice.
14. Quota gone mid-task: understanding; can he finish by hand? The "take-over test".
15. Two projects, one tank: quota; envelopes, and who may borrow.

## 6. Presets worth offering (name -> what it gives up)

- **Protect my afternoon** -> more guessing, more tokens, slower.
- **Teach me while building** -> twice the tokens and clock, small steps.
- **Burn before reset** -> quality of use; output capped.
- **Cheapest correct** -> clock time; small models first, tests decide.
- **No surprises** -> speed; everything irreversible waits for him.
- **Ship before five** -> debt; every shortcut written on the debt line.
- **Keep it mine** -> elegance; his habits win over "best practice".
- **I can take over** -> cleverness; nothing he could not continue by hand.

## 7. How the meters go wrong, and the cheap guard

| Proxy | How it is gamed or bends behaviour | Guard |
|---|---|---|
| fewer questions | agent guesses silently | guesses must be listed; a wrong unlisted guess counts triple |
| short messages | meaning left out, he asks back | count the round trip, not the message |
| small functions | flow scattered over 30 files | measure "files opened to follow one request" |
| low coupling number | one god-interface everything passes through | he draws the box picture; compare with the import graph |
| a quiz on the code | he learns the quiz | explain-back in his words, or a small change by hand |
| test coverage | tests that assert nothing | break the code on purpose, see if tests fail (sampled) |
| habit-fit score by a model | flatters the model's taste | how many lines he rewrote after accepting |
| attention minutes estimated | agent under-declares | compare with real time-to-answer, adjust per asker |
| money saved | cheap model, three retries | count cost per accepted result |

Cost of measuring: a meter should take none of his attention and under about 5% (est.) of the tokens of the thing measured. By-products are free (ledger, diff, test runs, his edits); a model judging cleanliness on every change is not, and is one more thing to game. Judge by sample, only where a decision depends on it.

## 8. What he shows without saying, and three rules from it

He wants to remain the architect; he reads short plain text; machinery and questions that could have been decided anger him; he likes tick boxes.

1. Only an architect's question may reach him; a mechanic's question is decided by default and written on a list.
2. The whole resource system must be readable as one short text file, with no word he has not met.
3. Every item put to him carries its price, a ticked default, and what happens if he does nothing.

## 9. Uncertain, needs an experiment

- His real recovery time after an interruption, and his real daily attention; both are guesses here. One week of timestamps from the question queue would tell.
- Whether a subscription plan's remaining quota can be read by a program at all; if not, the tank is drawn from our own ledger and drifts.
- Whether "lines he rewrote" tracks habit-fit, and whether explain-back predicts that he can later change the code.
- Whether agents can sort their own questions into must/may/never honestly; test with 50 past questions he labels himself.

## 10. Decisions only he can make

**D1. What is the fence (the one thing never traded away)?**
- [x] my attention per day (recommended)
- [ ] real dollars
- [ ] clock time to the deadline
- [ ] none, weigh all four

**D2. When today's attention is used up, agents should**
- [x] go on with work that can be undone, queue questions for tomorrow (recommended)
- [ ] stop
- [ ] guess everything and mark the guesses
- [ ] keep asking

**D3. First version: show or block?**
- [x] show everything, block only API dollars at a daily envelope (recommended)
- [ ] show only, block nothing
- [ ] block on all four
