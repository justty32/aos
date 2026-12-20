This file is the "queue" branch of the llm kernel spec: call numbers, the lines of `llm queue`, the buttons that act on the queue (`hold`, `go`, `drop`, `move_to`), the hold across a restart, and who pressed; details are at the end.

# kernel: queue

← [kernel](readme.md)

"Queue", "llm queue", "When the llm kernel stops", "llm call --from", exit codes: see main. Exit code 5: see "Blocked" in the branch [hook.md](hook.md). Ledger: see the branch [tokens.md](tokens.md). "Common exit codes": see aos-spec/base. Below, L is the endpoint of the llm kernel; when an object carries llm (see [as-llm.md](as-llm.md)), L is that object.

## Call numbers

L gives each call it lets into the queue a number, counting up from 1. A call answered before the queue (a wrong call, `stopping`, a block) gets none.

- Numbers start from 1 again each time L starts, including each `ext add llm` on an object that carries it.
- The buttons below name a call by its number.

## llm queue lines

The first line:

```
running <being sent>/<limit> waiting <waiting>[; <more>][; held by <who> since <time> until <time>|go[: <reason>]]
```

- It always starts with `running …/… waiting …`. Each further part follows after `; `.
- The hold part is there only while L is held, and it is last: its reason runs to the end of the line. `until go` means held until `go`.
- An implementation may add parts before the hold part.
- Times are UTC, `YYYY-MM-DDTHH:MM:SSZ`.

Then one call per line, calls being sent first, then waiting calls in their order:

```
number TAB running|waiting TAB seconds so far TAB model name TAB given name TAB stdin bytes TAB history messages
```

- stdin bytes: the size of the call's stdin as L received it. history messages: how many entries its `"history"` has.
- These are the envelope only. Include no conversation content.

## hold

`llm hold [<duration>] [<reason>...] [--from <name>]`: stop sending onward.

- Calls being sent finish and answer. Waiting calls and new calls stay in the queue; a caller that disconnects leaves it, as in "Queue" in main.
- Letting calls in does not change: a wrong call still gets 2, and a call that a limit or a hook blocks still gets 5 at once.
- With a duration (`90s`, `10m`, `2h`, `1d`; a bare number is seconds), the hold ends by itself at that clock time. Without one, it lasts until `go`. There is no maximum, except that it must end by the year 9999 (UTC). A duration of 0, or one ending later, is a wrong call (2), and nothing changes.
- Holding while held replaces who, until, and reason; since stays.
- Return 0 and say on stdout until when.

## go

`llm go [--from <name>]`: end the hold. Waiting calls are sent in their order.

When not held, say so on stdout and return 0; nothing changes.

## The hold across a restart

L keeps the hold across its restarts; it does not keep the queue. Keep the hold under `L/llm/`; how is up to the implementation.

- When L stops, waiting calls get `stopping` with exit code 1 as in "When the llm kernel stops" in main, held or not.
- When L starts while held, it stays held and writes one log line saying who held it and since when.
- A hold whose time came while L was down is over when L starts; L writes one log line.

## drop

`llm drop <number> [<reason>...] [--from <name>]`: that call does not go on.

- A waiting call leaves the queue. A call being sent is cut from the called endpoint; the upstream may already have counted it.
- Its caller gets exit code 5 and the first stdout line `llm kernel <L's endpoint>: dropped by <who>: <reason>` (without `: <reason>` when none is given). One ledger line with `rc` 5, `in` and `out` null.
- If the call's answer is already in hand, the call is not dropped: its caller gets that answer, and `drop` says so and returns 1.
- If the number is not in the queue (the call ended, or the number was never given), return 1 and say so.
- Otherwise return 0.

## move_to

`llm move_to <number> [<position>] [--from <name>]`: move a waiting call to `<position>` among the waiting calls.

- The position counts from 0 among the waiting calls after the move; the default is 0, the first. A negative one counts from the end: `-1` is last. Out of range means the nearest end.
- `-1` and other negative numbers are positions, not flags.
- Only waiting calls move. A call being sent cannot: return 1 and say so. A moved call does not take the place of one being sent.
- Return 0 and say where the call is now.

## Who pressed

Each button takes `--from <name>`, self-reported like the caller's name of `llm call` (`--from`); `-` when absent. A name equal to L's endpoint, or a path under it, is L itself: its own agent, a program it runs, or its own act (`<L>/llm`). Any other name is outside.

- L writes one log line for each press, saying who pressed. A hold also records who held it.
- A hold pressed by L itself is released by L itself; one pressed from outside, from outside. Nothing enforces this: `go` always works, and its log line says who held and who released.
- A reason reaches the caller's model unchanged. Make it a fixed short sentence and quote no content.

## Details

### llm queue lines

For example, held, with two calls:

```
running 1/2 waiting 1; held by window since 2026-12-18T05:00:00Z until go: fixing the upstream
7	running	12	smart-good	sol	48211	36
8	waiting	3	smart-good	-	2048	4
```

### drop

For example:

```
llm kernel /home/u/aos/run/root/kernel/procs/llm-proxy: dropped by window: too big for now
```

### Who pressed

With L at `/r/procs/p`, `--from /r/procs/p/agent` is L itself (its agent); `--from /r/procs/p/llm` is L's own act, such as a timed hold ending; `--from alice` is outside.
