Part 3 of 3: This table lists refusals and closed choices in the llm, webchat, cost and limit areas of proto9 where a legitimate user would have to edit the program (rows marked HELD are about cost, limits, prices or the ledger).

| id | rule in one plain sentence (what you cannot do) | spec page#section | code file:line + quote | protects what | who hits it with a legitimate need | mechanism that could decide instead | way around today | guess |
|--|--|--|--|--|--|--|--|--|
| L27 HELD | Money can only be computed from input and output token prices (no cache price), `basis` may only be `api` or absent, and nothing produces a price or hourly rate. | llm/costs/price.md, tokens/readme.md#Convert; cost/money/readme.md#Fields; cost/hourly.md | costs/tokens/.convert (formula as in spec; not re-read) [U for code] | comparable money, API price never added to cash (known: a3, a28) | cached-prompt pricing; subscription quota as its own unit | a new price/type format | hand-made price reading, cache ignored | default |
| L28 HELD | A webchat conversation and one message share one character cap for all models, a full one gives 6, and named callers are capped at `max_sessions` (cannot be unlimited). | webchat/main-queue.md#limit ("do not vary by model"), #Limit on conversations; main-send.md#Too long | wcsend.py:46-48, :150-154 `max_sessions {cap} reached`; wcconf.py:188 `_num(d,'max_sessions',1,intonly=True)` (no null) | page input box; runaway opening of chats | a site whose long-context model takes more; many agents each with its own name | conf.json (already sets both numbers; per-model is missing) | raise the numbers in conf.json and restart | default |

## Not read

- Code of the cost types (`.convert`, `.scalar`, decl checkers) and `lib/base/aos_stat*.py` beyond a grep (only closed field kinds and the 5 s program timeout, known a26, seen).
- `lib/llm/kernel` parts: llmkline, llmkhold, llmkdom, llmkstat, llmkledger, llmknote, llmknmix, llmktell, llmkwatch, llmkwords, llmkquiet, llmkused, llmklimit (relied on facts/a and grep); `llm-kernel` entry, llmkhost.
- `lib/llm`: oaimask beyond its head, oaistep's upstream use only skimmed; userstate.py (states are only `afk|back`; not judged a row).
- spec: llm/kernel tokens.md, notify.md, decl and test folders; cost/concept; cost/type/main-detail.md and stat.md; impl/std/limit ways.md; webchat decl.json.
- `webchat-llm` and `wca` (outside the area). `tool/llm/prompt*.md`.
