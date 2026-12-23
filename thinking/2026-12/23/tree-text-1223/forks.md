No design question needs him; three things need his go-ahead, in this order, and each can stop the next.

# Forks and go-aheads

← [README](README.md)｜[agreed](agreed.md)

## Design forks: none

Each open point has a default that a caller can change and see. fable, astra and argon each say so (point K of their replies).

## Go-aheads

| # | What | Why it needs him | What it costs |
|---|---|---|---|
| 1 | Build the program-only page (rung 1) and let it run on the real tree | new work; the program opens files that also hold histories, though it prints only settings, sizes and counts | one small script; 0 model tokens |
| 2 | Let a model read real system texts, only for the nodes he marked unclear | contents of a company tree would reach a model | at most 53k-61k tokens for all |
| 3 | Let a model read the last piece of history and mail of nodes still unclear | the same, and more private | at most 91k-112k more for all |

Asking live agents is a separate yes, per agent, because it stays in their history for good. The exact question and three possible agents are written down for alt, outside the repo; nothing was sent.

For 2 and 3 the model matters: a local one keeps the text inside, but has one slot shared with a colleague.
