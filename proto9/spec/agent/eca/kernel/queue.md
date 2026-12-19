This file is the "queue" branch of the eca kernel spec: slot numbers, the lines of `eca-kernel queue`, the buttons that act on the line (`drop`, `move_to`), and who pressed; details are at the end.

# kernel: queue

← [kernel](readme.md)

"take", "orphan", "When no slot is free", "When the eca kernel starts again", exit codes: see main. Below, K is the endpoint of the eca kernel.

## Slot numbers

K gives each `take` a number when it comes, counting up from 1; a wrong call gets none. A waiting caller has its number already, and keeps it once its slot is given.

- Numbers start from 1 again each time K starts.
- `adopt` and the buttons below name a slot or a waiting caller by its number.

## eca-kernel queue lines

`eca-kernel queue`: a first line with the totals, then one line per slot: held slots and orphans first, then waiting callers in their order.

The first line:

```
running <held>[/<limit>] waiting <waiting>; <part>; <part>…
```

- `<held>` counts orphans too. `/<limit>` is there when a limit on how many run at once holds for everyone.
- Two parts are always there: `mem <bytes>`, the memory of the measured slots now, and `cpu <cores>`, how many cores they used over the last reading; `-` when no slot is measured. An implementation may add other parts.

Then one slot per line:

```
number TAB held|orphan|waiting TAB seconds TAB cli TAB turn|screen TAB from TAB memory bytes TAB cpu seconds
```

- seconds: since the slot was given; for a waiting caller, since it came.
- memory bytes: now; cpu seconds: used so far. `-` when the slot is not measured, and for a waiting caller.
- These are the envelope only. Include no conversation content.

## drop

`eca-kernel drop <number> [<reason>...] [--from <name>]`: that waiting caller leaves the line.

- Its caller gets exit code 5 and the first stdout line `eca kernel <K's endpoint>: dropped by <who>: <reason>` (without `: <reason>` when none is given).
- A held slot or an orphan is not dropped: K never stops a CLI. Return 1 and say to stop it at its agent (`X agent ctl cancel`, or `X eca close` for a screen).
- If the number is not in the line (it ended, or was never given), return 1 and say so.
- Otherwise return 0.

## move_to

`eca-kernel move_to <number> [<position>] [--from <name>]`: move a waiting caller to `<position>` among the waiting callers.

- The position counts from 0 among the waiting callers after the move; the default is 0, the first. A negative one counts from the end: `-1` is last. Out of range means the nearest end.
- `-1` and other negative numbers are positions, not flags.
- Only waiting callers move. A held slot or an orphan cannot: return 1 and say so.
- The waiting callers are judged again in their new order. Return 0 and say where the caller is now.

## Who pressed

Each button takes `--from <name>`, self-reported like `--from` of `take`; `-` when absent.

- K writes one log line for each press, saying who pressed.
- A reason reaches the dropped caller unchanged. Make it a fixed short sentence and quote no content.

## Details

### eca-kernel queue lines

For example, with a limit of 4 for everyone and one of 3 for claude, three slots held and one caller waiting:

```
running 3/4 waiting 1; claude 3/3; mem 1233000000; cpu 1.3
12	held	3605	claude	screen	/home/u/aos/run/root/kernel/procs/main	812000000	41.2
15	held	12	claude	turn	/home/u/aos/run/root/kernel/procs/opus	301000000	3.0
16	orphan	950	claude	turn	/home/u/aos/run/root/kernel/procs/astra	120000000	7.7
17	waiting	48	claude	turn	/home/u/aos/run/root/kernel/procs/fable	-	-
```

### drop

For example:

```
eca kernel /home/u/aos/run/root/kernel/procs/eca-kernel: dropped by window: the screens come first today
```
