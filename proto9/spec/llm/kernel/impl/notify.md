This file is the "notify" branch of the llm kernel's implementation file, the standard llm kernel's notices: who is told, the conditions it watches and their thresholds, the notification, quiet, the letters to the window, `notify.json` and `window.json`; details are at the end.

# kernel: implementation (notify)

← [implementation](readme.md)

The spec requires none of this: another llm kernel may tell no one. The queue, `--from`, hooks, the ledger, hold: see aos-spec/llm/kernel. Saying a line, letters: see aos-spec/agent and aos-spec/agent/mail. Below, L is the standard llm kernel and X the object carrying it; for a stand-alone L, X is L.

## Who is told

Every call passes through L, so L watches its own line. It tells two parties, both in X's own name.

- The worker is X's agent. When X also has agent, L says one line to X in X's own name (`agent say`, `--from <X>/llm`), queued: it never joins a round that runs, and an idle agent starts one on it. Otherwise the notification goes to L's log only.
- A notification lands in the agent's conversation like any other line. Whether each round is a new conversation is a property of X's own llm (for example `aos-eca-llm claude --fresh`), not of L.
- The window is the root named in `window.json`. L mails it from X's mailbox. With no window or no mailbox, the letter goes to the log only.

## Conditions

Each condition is normal or bad. It turns bad at its threshold and good again only a notch below it, so a reading at the edge does not flap. Defaults are in parentheses.

| Condition | Bad when | Good again when |
|---|---|---|
| backlog | `backlog_count` (5) calls wait, or the first has waited `backlog_wait` (180 s) | at most `backlog_ok_count` (3) wait and the first has waited at most `backlog_ok_wait` (120 s) |
| unreachable, per model | the first call that cannot reach its upstream | a call to that model reaches it |
| failing, per model | `failed_count` (5) failures in `failed_window` (600 s) | at most `failed_ok` (2) in the window |
| timeout, per model | `timeout_count` (3) in `timeout_window` (600 s) | at most `timeout_ok` (1) in the window |
| hook crashed or timed out, per hook | the first time | the hook ends by itself, or is removed |
| hook cannot be run, per hook | the first time | the hook runs, or is removed |
| hook blocks often, per hook | `blocks_count` (10) blocks in `blocks_window` (600 s) | at most `blocks_ok` (5) in the window |
| limit table broken | it cannot be read | it is read |
| held long | the line has been held `hold_first` | the hold ends |
| entries skipped at start | at start | told once, then forgotten |
| ledger not written | a line cannot be written | a line is written |
| settings wrong | `notify.json` or `window.json` is wrong | it is right again or gone |

While the line is held, backlog is not counted: a hold has its own letters.

## The notification

L tells the worker only at the moment a condition turns bad. While it stays bad, nothing more is said. There is no shortest gap and no daily cap.

- Conditions turning bad together go in one notification.
- While X's agent is not idle (a round, paused, stopping), or a turn runs in its eca screen, notifications wait and are merged into one, said when it is free.
- A condition that turns good is one log line, and one sentence in the next notification.
- A notification lists only conditions still bad when it is said.
- A notification the agent does not take is tried again a second later.

### What a notification holds

The first line is `[llm line] <n> new since <time>`. Then one line per condition, the ones told before that are still bad, the ones recovered meanwhile, one line of usage per button, and: "You may ignore this; the line keeps running. If this is not better in 30 min, the window gets a letter."

It holds only envelope facts: the kind, since when, counts, seconds, model names, hook names, call numbers. It never holds a call's content, an upstream's error text, or a hook's printed reason. A failure is given by class only: unreachable, timeout, too fast, `HTTP <status>`, other.

A self-reported name (`--from`) keeps only ASCII letters, digits and `. _ / -`, at most 40 characters; any other character becomes `?`. Of a longer name the end stays, with `...` in front. Letters to the window show names the same way; the log has them whole (see "Who pressed" in [main.md](main.md)).

## quiet

```
L llm quiet <duration> [reason] [--from <name>]
L llm quiet [reason] [--from <name>]
L llm quiet off [--from <name>]
```

While quiet, notifications wait. When it ends, one notification is said if a condition that turned bad meanwhile is still bad; otherwise nothing.

- A duration is `90`, `90s`, `10m`, `2h` or `1d`, more than 0 and ending by the year 9999 (UTC); else a wrong call (2), and nothing changes. Without one, quiet lasts until `quiet off`.
- It is kept in memory only: a restart ends it. Each switch is one log line with who, until and reason. It is not mailed.
- While quiet, the first line of `llm queue` has one more part, `quiet until <time>` or `quiet`: after `running … waiting …`, before the hold part (last when not held; "llm queue lines" in [queue.md](../queue.md)).

## Letters to the window

Each letter's first line starts with `[llm line]`. Quiet does not hold them back.

| When | What it says |
|---|---|
| A hold is pressed | Who, until when or none, the reason, how many wait and how many are sent |
| Still held `hold_first` (600 s) after it was pressed, then every `hold_every` (21600 s) | The same, with since when |
| L starts and the line is still held | The same |
| A condition bad for `bad_first` (1800 s), then every `bad_every` (7200 s) | Its lines as in a notification, and whether the worker was told |
| A hook given the calls' content is added | Its name, event and program, and who added it |

Releasing a hold (`go`, or its time running out) sends no letter: one log line.

A letter that cannot be sent is kept in `L/llm/outbox.json`, at most 50 (the oldest dropped), and tried again every 60 s, also after a restart. A letter the receiver refuses is dropped with a log line. An `outbox.json` that is there and cannot be read stops the start, naming the file and leaving it as it is ("Carrying on after a new install" in aos-spec/proc/updatable).

## notify.json

`L/llm/notify.json` holds the thresholds named in "Conditions". The worker may change it.

- A missing file or key means the default.
- It is read again at the next judgement after it changes; each change is one log line.
- An unreadable file, an unknown key, a value that is not a number above 0 (a "good again" value may be 0), or a "good again" value not below its "bad" value: all defaults are used, and "settings wrong" turns bad.

## window.json

```
{"window": "<root>", "hold_first": 600, "hold_every": 21600, "bad_first": 1800, "bad_every": 7200}
```

The window and the four numbers of its letters. The worker does not change this file; the setup and the window do.

- A missing file or key means the default above. Without `"window"`, letters go to the log only.
- Wrong as for `notify.json`: all defaults, no window is known, and "settings wrong" turns bad.

## Details

### What a notification holds

```
[llm line] 2 new since 14:03Z
- upstream unreachable: model smart-good, 4 times since 14:03Z; calls 31, 32, 35, 36
- backlog: 7 waiting, the first for 212 s; sending 2/2 (since 14:05Z)
"llm queue" shows the line now. Buttons (aos req <X> ...):
  llm hold [<duration>] [reason]         stop sending; waiting calls stay; no duration = until "go"
  ...
You may ignore this; the line keeps running. If this is not better in 30 min, the window gets a letter.
```

### Letters to the window

- The letter at start stands for a "still held" letter due then; the next one is `hold_every` later.
- A hold whose time ran out while L was down is released at start with one log line and no letter.
- When X itself is down, nobody is told: the root kernel and the window see its state.
