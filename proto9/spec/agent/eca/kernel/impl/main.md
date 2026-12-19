This file is the main part of the standard eca kernel's implementation file: its source folder, files, the key and the scope line, stopping, limits, readings, judging, measuring, no hard limit, the ledger, and what it does not do; details are at the end.

# kernel: implementation (limits, measuring, ledger)

← [implementation](readme.md)

Nothing here is required by the spec. Another eca kernel may choose differently or have no limits (see aos-spec/impl/std). eca-run, the program in front of every CLI start: see the branch [run.md](run.md).

Reading, the three kinds, `limit`, `limits.json`, "Judging", "Blocked by a limit", "A broken table lets nothing through": see aos-spec/impl/std/limit. `take`, `adopt`, orphan, "When no slot is free", "When the eca kernel stops": see the spec's main; queue lines, `move_to`: see the branch queue. Below, K is the endpoint of the standard eca kernel.

## The source folder and command

K is started once with `kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel`, normally under the root kernel. `src/eca-kernel/.exec` is the program `eca-kernel`, also installed as `bin/aos-eca-kernel`; it is a proc in the way the llm kernel is.

When it starts, it writes `K/.decl/x.json` and `K/.decl/eca-kernel.json` (see aos-spec/base/decl) from the rows its help prints. `take` declares `"cost": {"sec": null}`.

## Files under K

| File | What it is |
|---|---|
| `K/eca-kernel/limits.json` | The limit table (see "eca-kernel limit") |
| `K/eca-kernel/status` | `idle`, `busy`, or `stopping` (see "eca-kernel status" in main) |
| `K/eca-kernel/ledger/<UTC date>` | The ledger (see "The ledger") |
| `K/meta.json` | K's own list, as the llm kernel's |
| `K/.decl/x.json`, `K/.decl/eca-kernel.json` | The declaration |

## take

- The key is 16 lowercase hex digits.
- The scope line names the cgroup folder of the systemd scope its CLI runs in (see "Measuring").

## When the eca kernel stops

K waits at most 3 seconds for its `take` and `adopt` calls to answer, then stops. When it ends, each orphan gets its ledger line as it is; its CLI runs on, no longer counted.

## eca-kernel limit

The standard eca kernel provides limits under its `eca-kernel` domain: `K eca-kernel limit ls`, with the file `K/eca-kernel/limits.json`.

- Without this file, there are no limits: every `take` is given at once; slots are still measured and booked.
- `K eca-kernel limit set <number> <max>` changes one limit's `"max"` (see "limit" in aos-spec/impl/std/limit); it takes `--from` like the buttons of the branch queue. The waiting callers are judged again at once.
- A limit on `running` has a `max` of at least 1: a table with less there is broken, and `limit set` refuses it with 2.
- The limit in the first line of `eca-kernel queue` is the smallest `max` of the `running` limits for everyone together (`"who": "all"`, no `"cli"`, no `"how"`, not `warn`). Each other such limit with `"cli"` or `"how"` adds a part `<cli> <how> <held>/<max>`. A broken table adds the part `limit table broken`, last.

## Readings of the eca kernel

| Reading | Kind | From |
|---|---|---|
| `running` | held | Slots held now, orphans included, plus this caller |
| `mem` | held | Memory of the measured slots held, in bytes, from the last reading |
| `cpu` | held | Cores the measured slots held used over the last reading |

- `"per"` is only `"now"`. `running` takes `wait`, `refuse`, `warn`; `mem` and `cpu` take only `wait` and `warn`, and `"who"` only `"all"`.
- Two more keys: `"cli"` counts only that kind; `"how"` (`turn` or `screen`) only turns or only screens.

## When the eca kernel judges

Every waiting caller is judged again, in line order, whenever that may change: a caller comes or leaves, a slot is returned, a limit is set, the line moves, and every 10 seconds with the new readings. A change to `limits.json` by hand counts from the next of these, at most 10 seconds later.

- A refusing limit over: 5 at once, one log line, one ledger line.
- A waiting limit over: the caller waits, and so do the callers behind it that the same limit judges.
- A warning limit over: one log line, once for each caller and limit.
- A broken table: every new and waiting caller gets 1.
- `take --again` is not judged: it is given even over a limit or on a broken table.

## Measuring

eca-run puts each CLI in a systemd scope of its own, under `aos-eca.slice` (see the branch [run.md](run.md)), and sends its cgroup folder in the scope line.

- K reads `memory.current`, `memory.peak`, and `usage_usec` of `cpu.stat` there: when the scope line comes, then every 10 seconds on one clock for all slots, and once more when the slot ends, only if the scope is still there; it seldom is, since a scope ends with its CLI. So the last seconds of a CLI are not counted, and a CLI shorter than 10 seconds shows little more than its first reading.
- An orphan's `cgroup.procs` is looked at every second; when it is empty, the slot is returned.
- `mem` and `cpu` add up K's own slots, not the whole slice: another eca kernel on the computer may use the same slice.
- K only reads there. It never writes into a cgroup or signals a process.

## No hard limit

No CPU or memory limit is set on `aos-eca.slice` or on a scope. No CLI is slowed or killed for its cpu or memory: limits on `mem` and `cpu` only make new callers wait, or write a log line.

## The ledger

`K/eca-kernel/ledger/<UTC date>`: one JSON line for each slot returned and for each caller gone without one. Append only; no content.

| Key | What it is |
|---|---|
| `"t"` | When the line was written, UTC, `YYYY-MM-DDTHH:MM:SSZ` |
| `"from"`, `"cli"`, `"how"` | As the `take` gave them |
| `"wait"` | Seconds in line |
| `"sec"` | Seconds held; null when no slot was given |
| `"mem_peak"`, `"cpu_sec"` | Highest memory in bytes, and cpu seconds used; null when not measured |
| `"rc"` | null for a slot returned (K never learns how its CLI ended) or a caller that left the line; else K's exit code (1, 5) |
| `"measured"` | `false`, only on a slot given and never measured |

`"cpu_sec"` is the slot's: for a slot taken with `take --again` it counts from K's first reading of the scope (as do its cpu seconds in `eca-kernel queue`), so the lines of one CLI add up to at most what it used, and what it used while no K ran is in none. `"mem_peak"` is the scope's, over the CLI's whole life.

## What the standard eca kernel does not do

- It tells nobody when a caller waits long; eca-run writes one line in the agent's log (see the branch run.md).
- No priorities or reserved slots: the order is the line's, changed only by `move_to`.
- No limits per account or by a CLI's own quota: a slot counts a process on this computer, whichever account it uses.
- No measuring of a program that runs on Windows.

## Details

### eca-kernel limit

For example, at most 5 claude at once, and a log line when all slots together use more than 40 GB:

```
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
```

### When the eca kernel judges

- A caller held up by an earlier one waits on that one; a `--nowait` caller then gets the reason `take <number> waits before it on the same limit`. With `"who": "each"`, only callers with the same `--from` hold each other up.
- A caller no waiting limit counts goes past those that wait: a limit on claude does not hold up agy.
- `mem` and `cpu` count unmeasured slots as 0, and a new caller as 0: it has no reading yet.

### The ledger

For example:

```
{"t": "2026-12-19T09:30:00Z", "from": "/home/u/aos/run/root/kernel/procs/opus", "cli": "claude", "how": "turn", "wait": 48.2, "sec": 612.0, "mem_peak": 913000000, "cpu_sec": 88.1, "rc": null}
```
