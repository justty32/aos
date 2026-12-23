How a refused ask_agent(), or any refused paid step, looks to the process: five kinds, the fields, what the text does next, and where his system-call comparison holds and breaks.

# Refusal

← [agreed](agreed.md)｜what happens today, with sources: [facts/refusals](facts/refusals.md)

His words: 「…要是被擋下來了的話？這有點類似系統呼叫被拒絕(因為你要求太多記憶體了)」 The full sentence is W2 in the [pack](pack.md).

## Five kinds (format)

Two kinds are separate only when the right next move differs.

| Kind | Like | Who and why today | Next move |
|---|---|---|---|
| `busy` | EAGAIN | eca kernel: no slot; upstream says 429 | wait, or take the cheaper step |
| `limit` | ENOMEM | llm or eca kernel: a count or quota used up; input too big; the caller's own grant | ask for less, wait for the reset, or whoever pays raises it |
| `denied` | EPERM | a hook, a dropped call, a kind that may not be asked | ask who set the rule |
| `down` | ENXIO | target stopped or unreachable; a limit table its owner broke; paused (today an ask to a paused agent just waits, so `ask_agent()` looks at its state first) | its owner starts or repairs it |
| `invalid` | EINVAL | unknown model, bad target | correct the call |

Fields: `kind, by, limit, asked, left, unit, retry_at, sent, guessed, raw`. Unknown is `null`. `sent: false` means nothing was spent. `guessed: true` means the kind was read out of an English message.

**Not refusals:**

- Waiting in a queue. The caller sees nothing until its own time runs out: outcome `stopped`.
- An upstream error other than 429, or a lost reply: `failed`.
- "Taken, not answered" (`agent ask` exit 3): `stopped` plus `left_behind`, the message id. Listen for it later; never resend. It can hold a refusal inside: the agent took the question, then got no slot. A throwaway agent (`S agent ask`) gives 124 on a timeout even if it already worked: also `stopped`, and asking again may do the work twice.

## What the text does next (default, changeable)

The text carries one line for it, so anyone reading the program sees it.

| Choice | When |
|---|---|
| **skip, mark, go on** (default; retries 0) | the step only adds depth |
| fail the whole | the list of nodes or the output is refused |
| cheaper step | the text names one: history digest in place of a live ask |
| wait and retry | the text says how often and how long; only `busy` with `sent: false` |
| ask for more | the run prints the grant to add and how to redo only the missing nodes; it never raises its own cap |
| ask him | only if the text says so; it costs his time |

- Chooser: whoever writes or calls the text. Seen: the header and the call rows. Test: a scratch kernel with a tiny limit, once with retries 0 and once with 1.
- Cheap steps come first, so a refused dear step loses depth, never the node.
- The mark, in the header and on the node: `partial: 12 of 45 not asked: busy, eca kernel, slots, 0 left`. If the questions were taken in: `12 taken, answers pending`, never "not asked".

## Asking beforehand

- **Looking** (limits, queues, slots): true for that moment. Promises nothing; the call can still be refused.
- **Reserving:** only the eca kernel's `take` does it today. It holds one slot while connected. It promises no tokens and no answer, and it keeps others waiting.
- So the process looks once for the estimate, then calls, and treats a no as normal. The refusal, not the forecast, is what it relies on.

## In the record

Every try is its own row, refused ones too. `seconds` is the time it waited. Tokens are 0 only if `sent` is false; otherwise `null` or measured. Retries are rows with the same input hash. Three extra keys on aos-C's call row: `refusal`, `left_behind`, `spent_max` (the high end of a forecast row). The asked agent's own spending is a child row; it and the row above it are marked estimated.

## Where the comparison breaks

| A refused malloc | A refused agent call |
|---|---|
| instant, free | may have waited in a queue and used up the caller's time |
| nothing happened | the question may already sit in the agent's history |
| yes or no | also a third state: taken, not answered |
| the kernel, one fixed rule | several kernels in a row, each with rules its owner chose; perhaps a person |
| ask again freely | asking again may do the work twice |

## Gaps in aos today

1. No refusal is structured; all are English sentences.
2. `agent ask` turns a refused model call into exit 3, "taken, do not resend".
3. The llm kernel's exit 5 mixes limit, hook and drop; exit 1 mixes outage and broken table. Every eca kernel refusal reaches the agent as exit 1.
4. How much was asked, and when waiting helps, are mostly missing.
5. An `ask` cannot be tied to its ledger rows.

Until that changes, an adapter reads the text and sets `guessed`. Changing proto9 is a separate piece of work, not started here.
