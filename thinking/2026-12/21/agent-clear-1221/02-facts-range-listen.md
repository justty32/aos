Facts for fable, part 2: the range forms (with negative indexes) and listen with no id, two scope additions the user made the same day.

# Facts 2: ranges and listen

## Ranges

The user (12-21): 「rm的操作說明也沒有說可以用x-y的方式。也沒說可以用負數」. Wanted: help for `ls`, `rm`, `summarize` and the handbook spell out the range forms with examples; negative indexes counted from the end (e.g. `-1` = last, `-3-` = last three, `A--1`), the same for `ls`, `rm`, `summarize`, `set`. If the syntax is really ambiguous with flags such as `-n`, ask the user (options), don't guess.

- `parse_range` (`proto9/lib/agent/agentbasecheck.py:49`): regex `(\d+)(?:(-)(\d*))?` → `N`, `A-B`, `A-`, 1-based; errors `bad range "X": use N, A-B or A-`, `range "X" is outside 1-N`. Used by ls, rm, set (one line only), summarize.
- Help today: `rm <range>`, `summarize <range>`, `set <n>`, `ls [range] [-a|-n N] ...`; spec lists the forms only under ls (detail.md).
- Parsing: `rm` and `set` take `rest[0]` raw (no flags), so `rm -3-` reaches parse_range fine. `ls` and `summarize` use Python argparse: `-1` alone is taken as a positional (argparse treats `^-\d+$` as a number when no option looks like a number), but `-3-` and `-3--1` start with `-` and do not match argparse's number pattern, so argparse reads them as unknown options (usage error) unless written after `--`. `ls` has `-n K` (last K); `-n` takes a number, so `ls -n -3` would set n=-3 (today clamped to 0).
- Forms like `2--1` (start positive) do not start with `-`, no flag problem.

## listen

The user (12-21): 「agent listen這塊，如果後面沒接東西，那就是默認從最早的回覆開始」. Today `X agent listen <id>` requires an id (usage error `usage: agent listen <id>`).

- Spec `proto9/spec/agent/main/main.md` "### listen": "get the answer to a message sent with say; if there is no answer yet, wait. Optional." `chat` = a loop of say and listen.
- Impl `proto9/lib/agent/agenttalk.py:50`: `known` = every id ever taken (`m1`, `m2`, ... from counter `n`); `answers` = dict id → (code, text), kept forever and saved in save.json (survives restart). listen just waits until `answers[mid]` exists; unknown id → exit 1; agent stopped → exit 1 "agent stopped". Nothing records that an answer has been fetched; listening twice returns the same answer. Several say'ers share one agent; nothing ties an id to who said it except `--from` on the message.
- Answers can be: the model's reply (exit 0), `(1,'cancelled')` from ctl cancel, `(1,'withdrawn: ...')` when an ask times out before take-in, failures. Parked/stalled messages have no answer yet (listen keeps waiting; `ctl retry` may later answer; cancel answers "cancelled"). Messages taken into one round share one answer.
- Exit 3 elsewhere means "accepted, not done; last stdout line is the id".
- So "the earliest reply" has several readings: the oldest message that has an answer at all (always m1 after it is answered — static), the oldest message still waiting, the oldest answer not yet fetched by a listen (needs a new per-agent or per-caller cursor; several say'ers would steal each other's answers), or a stream of all answers from the first on (like `tail -f` from the start). None is defined today.
