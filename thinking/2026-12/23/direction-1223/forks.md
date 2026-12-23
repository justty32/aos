The seven points of direction-1223 that only he can rule: options, what follows, where each designer stands, and a recommendation where at least two agree.

# Forks

← [README](README.md)｜[agreed](agreed.md)｜for him, in Chinese: [給他看](給他看.md)

Merged by the host from draft-*.md and reply-*.md; no option is the host's own.

## 1. May a forecast refuse a call before it starts?

His words pull both ways. 771: look at how much it will consume; if it cannot be opened, do not open it. 756: a kernel may judge and then choose whether to let it run. The limit spec, one implementation we ship, blocks on measured numbers only and just records estimates. fable cites this as his 12-16 ruling, from a 12-17 note (`thinking/2026-12/17/user-attention-1217/02-資源與讀數.md:30`). The host checked: that day's list of his rulings does not have it (`thinking/2026-12/16/cost-kernel-1216/04-裁定與落點.md`); it was the planner's proposal, and what he ruled was 「我們不要設限制」. So it is open.

- (a) No. The caller states a budget, the manager refuses if the budget cannot be granted; the forecast is shown and warns. Follows: fits today's spec, works without history. A call likely to fail its budget may still start.
- (b) Yes, a forecast can refuse. Follows: closest to the letter of 771; needs values with ranges (rf-plan S5-S7) and changes the spec; a bad guess refuses good work.
- (c) Each manager chooses. Follows: free, but callers meet different rules in different places.

fable (a). argon (a) as the rule plus forecast warnings. astra the same, and wants the expected spend always shown, "unknown" included. **Recommended: (a), all three.**

## 2. What may run when no cap can be enforced?

Some costs can be read but not stopped.

- (a) Nothing. Follows: safe; much cannot be tried at all.
- (b) Only trials he explicitly approved. Follows: exploring stays possible, each one costs him a decision.
- (c) Anything, with a warning and a report of the overshoot. Follows: smoothest; spending can run away before anyone looks.

astra (b). fable (c): say so and report the overshoot. argon wants an explicit cap on every unknown and overshoot disclosed, and did not address a cost with no cap at all. **No two agree; no recommendation.**

## 3. Who adopts a change when a node grows?

774 lets the agent add its own tools. All three want the outer promise kept (agreed 6).

- (a) The agent proposes, he adopts each one. Follows: he sees everything; costs attention.
- (b) Adopted without him when independent checks pass and the promise holds. Follows: grows faster; rests on the checks being good.
- (c) The optimiser may change the checks too. Follows: fastest; it can move its own goalposts.

fable, astra, argon: **(a) first, (b) later, never (c).**

## 4. Which version wins when success, cost and understandability pull apart?

- (a) One weighted score. Follows: automatic; hides bad trades.
- (b) He sets the minimum success and understandability; among those that pass, the cheapest wins. Follows: predictable; he must set the minimums.
- (c) He picks among versions every time. Follows: full control; costs attention.

astra and argon (b), with (c) used at first to find the minimums. fable: not a question, 773 already gives the order (success until enough, then the rest) and the 12-17 note that fable cites keeps each cost in its own unit, with no single score. **Recommended: (b).**

## 5. Which unit of his attention is managed first?

- (a) Interruptions. Follows: pushes agents to batch questions; a batch can hide many decisions.
- (b) Decisions asked of him. Follows: pushes agents to decide more themselves.
- (c) Minutes he is actively busy with it. Follows: closest to the real burden; hard to measure without intruding.

astra (b), showing (a) and sampling (c). argon (b) and (a) counted separately, (c) later. fable: `asks`, which attention already counts, charged to the call that caused them, then `waiting`. **Recommended: (b), with (a) shown.**

## 6. What happens when a cap is hit in the middle of a task?

- (a) Hard stop. The agent stays idle and can be resumed with more budget. Follows: simple, strictest; work near its end is left half-done.
- (b) Warned earlier, wraps up from a reserve, then the hard stop. Follows: saves work; one more setting, and part of the budget is held back.
- (c) Pause and ask. Follows: wastes nothing; paused agents pile up and he is asked more.

fable (a), with (b) added later. astra and argon (b), with (c) only when chosen. **Recommended: (b).**

## 7. What are the "two final things" of 778?

- (a) The starter set, and the network that turns loose text into an aos program. Follows: the order in [agreed](agreed.md) stands.
- (b) One of them is a maker that builds whole kits for others (776 says "or"). Follows: a third thing to build; astra and fable would do it after the starter set.
- (c) Something else. Follows: he tells us and the order is redone.

All three read it as **(a)**. astra calls it a reading, not a quotation; fable takes 776's "builder" to be that same network.

## Smaller

The other doubtful words are in [words.md](words.md). argon asks him to confirm them; fable says only the "two final things" changes what gets built.
