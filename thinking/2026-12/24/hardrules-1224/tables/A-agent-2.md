Part 2 of 2: Area A (agent body, decl/compact/goal/timer/image/tools-call/aos-mcp/llm-self, src/ agent folders): refusals and closed choices, read from today's working tree (nothing was run).

| id | rule (what you cannot do) | spec page#section | code file:line + quote | protects what | who hits it | mechanism that could decide | way around today | guess |
|---|---|---|---|---|---|---|---|---|
|A14|On a declared eca `history rm`, `set`, `summarize` are refused.|S/eca/main.md#history rm, set and summarize are refused|L/agenthist.py:28-29 (known: c27)|history must not pretend to change the CLI's conversation|Cleaning a record or dropping one bad entry/picture|declaration (`ext rm eca`)|`X ext rm eca`, edit, `X ext add eca` (the CLI's own memory is unchanged); `clear`, `compact`, `ctl cancel`|keep (promise: history mirrors the CLI)|
|A15|An agent cannot `clear` or `compact` itself from inside its own round, and there is no "do it after this round".|S/main/ctl.md#clear; S/compact/main.md#compact pauses first|L/agenthist.py:175-177 `not answered yet`; L/compact/agentcompact.py:135-137 `OWN_ROUND`|no deadlock, no half round|An agent that decides its context is full|a "when idle" flag|`done` notify hook or a timer calls it later|keep (promise: a round stays whole)|
|A16|A forked child never gets the parent's goal, one-shot timers, mail or log, with no option.|S/fork.md#What the child keeps, #Timers|L/fork/agentfork.py:23 `OMIT = ('goal', 'mail', 'forked', 'log')`, :87-89|the child is a new worker (not stated)|Splitting a half-done job with a goal check and a pending reminder|aos-fork flag|`goal set` and `timer add` again on the child|keep|

## Checked, nothing to list
No who-restriction was found on `system set`, `llm set`, `tools add/rm`, `hook add/rm`, `ext add/rm`: whoever reaches the endpoint may do it, the agent itself included (the opposite problem, not listed). Only `ext rm agent` is refused. No rule forbids combining eca with wca or other extensions. Already in unfix-1223 and left out: no step/token cap per round (c2), failed-round merge and no retry (c3, c4), image caps (D23), goal progress = any tool call (c18).

## Not read
L/eca/** (except greps), mail, attention, wca, butler (other areas); spec/agent/eca pages other than main/as-eca and claude/compact; S/aos-mcp and llm-self code beyond the MCP server's request path; S/test/, decl/*.json (skimmed by grep only); agenthelp*; agentfollow.py (`src merge` refusals); extdom.py (base); tool ids/`from` checks beyond agentcalls. Rows rest on code reading only; A2's race is marked [U].
