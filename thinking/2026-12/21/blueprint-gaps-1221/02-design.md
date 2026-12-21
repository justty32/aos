Fable's design for blueprint-gaps-1221: destroy, `--var`, wiring and tests for `aos-blueprint`, every added name marked.

# 02 design

← [README](README.md)｜brief: [01-summary](01-summary.md)

## 1. Decisions

**Q1 destroy.** No record is added. "The blueprint's" = what build calls `there` with no `differs`: same id, `kind=exec`, same target, cwd and env names. In reverse build order (last listed first, children before their holder), remove each proc that is the blueprint's and holds nothing, then each `src()` folder identical to what the blueprint writes. Anything else is kept and reported; destroy goes on. Static problems (blueprint, vars, `--src`, silent root kernel): exit 2, nothing done. Why: no request can delete a folder holding something the blueprint does not list.
Left out: undoing `ext_add` on kept procs; a preview; a record of what build made.

**Q2 `--var`.** Repeatable, on show, build, destroy (not read). The blueprint reads `var('name')`: the value, a str, used literally. Name: `NAME_RE`; split at the first `=`. Exit 2: read but not given; given but never read; given twice; no `=`. All three take the same vars (same tree). Why: a typo fails on either side.
Left out: defaults, types, var files.

**Q3 wiring.** Three existing mechanisms:
- Task = mail. `proc(mail=[letter])`: letters *to* this proc, sent by the letter's `from`, an agent's endpoint (absolute path, e.g. the caller's own root, or `ref()`). `mail_notify` tells the recipient, so it starts; its report, `mail send --re N`, goes to `from`.
- `proc(goal='text')`: `agent goal set`. The same proc must say `ext_add={'agent': ['goal']}`.
- `src(timers={...})` writes `agent/timer/timers.json`; the agent applies it at every start.

Idempotence: goal and mail go out once, right after this run exec'd the proc (after its ext lines), never for a proc that was `there`. Timers ride on the src folder compare. Why: a sent letter leaves nothing to compare; "with the exec" needs no record.
Left out: `timer add` per proc, `reply_to`, `say`, goal `-n/-m`, wiring in `read`.

## 2. Surface

```
aos-blueprint show    <blueprint.py> <root> [--src <dir>] [--var name=value]...
aos-blueprint build   <blueprint.py> <root> [--src <dir>] [--var name=value]...
aos-blueprint destroy <blueprint.py> <root> [--src <dir>] [--var name=value]...
aos-blueprint read    <root>
```

| Name | Signature | Mark |
|---|---|---|
| `destroy`, `--var` | above | (a) |
| `var` | `var(name) -> str` | (a), the read side of `--var`; open point 1 |
| `mail` | `proc(mail=[{'from': '/abs' or ref(), 'title': str, 'text': str, 'topic': str}])`; `from`, `title` required | (b) request word `agent mail`; a letter's own keys |
| `goal` | `proc(goal=str)` | (b) request word `agent goal` |
| `timers` | `src(timers={name: {'run': str or [str], 'every'/'after'/'at': str, 'missed', 'timeout', 'stdin'}})` | (b) the file `timers.json` and its keys |
| `not there` | output word of destroy | (b) `there`, negated; open point 2 |

`ref()` gains one place (`from`); no new name.

(c): none.

Call-time checks (exit 2). Letter: only those keys; title one nonempty line, not starting with `-`; topic one line. Timers: name `NAME_RE`; only those keys; `run` and one of every/after/at (`at` may come with `every`); values written as given.

## 3. Behaviour

**show** adds after a proc's ext lines: `aos req <x> agent goal set ...`, then `aos req <from> agent mail send --to <x> [--topic T] <title>` per letter; a src line gains `timers a,b`.

**build** check adds (exit 2, nothing done): a path `from` answers `agent status`; a proc with mail or goal has `agent/` in its target. Then per proc:
- exec'd by this run: wait until `aos req <x> agent status` answers (30 s at most), then `done <line>` for goal and each letter.
- `there`, or not the blueprint's: no line, nothing sent.
- A request fails: stop, exit 1; stderr lists the lines not sent; a re-run will not send them (run them by hand, or destroy and build again).

**destroy**, per listed proc `<x>` under `<k>` (rm line = `aos req <k> kernel rm --kill <id>`):

| State | Prints | Does |
|---|---|---|
| not in the list, no folder | `not there <rm line>` | nothing |
| not in the list, folder exists | `differs <x>: not in the kernel's list` | kept |
| `kind=add`; or other target, cwd, env names | `differs <x>: <what>` | kept; nothing under it looked at |
| ours (any status), `<x>/kernel/procs/` empty or absent after its listed children | `done <rm line>` | removed |
| ours, running, still holds entries (unlisted, link, kept child) | `differs <x>: holds a, b` | kept |
| ours, stopped or sleeping, holds entries | `differs <x>: stopped with procs under it` | kept |
| the caller (`AOS_PROC_SELF`) is under it | `differs <x>: the caller runs under it` | kept |
| `ls` or `rm` fails | stderr | stop, exit 1 |

Src folders, only when no proc was kept: missing: `not there rm -r <dir>`; identical: `done rm -r <dir>`; else `differs <dir>` and the paths, kept.
Exit 0: everything listed is gone; 1: something kept or a request failed; 2: bad use or check failed. A second destroy prints only `not there` lines, exit 0; a second build only `there`.

## 4. Safety of destroy

1. The only deleting calls: `kernel rm --kill <id>` for an id the blueprint lists, sent to the kernel it is listed under, and rmtree of `<--src>/<name>`. Never `<root>`; never a `kind=add` entry (that would stop someone else's proc). A wrong blueprint or `--var` makes target or cwd differ: kept.
2. Empty only: right before `rm`, `os.listdir(<x>/kernel/procs)` must be empty; a proc the user added, a link or a leftover keeps `<x>` and every holder above it.
3. A src folder goes only if identical to what the blueprint writes (build makes it again) and no proc was kept. Other roots are not looked at: one `--src` dir, one tree.
4. Limits: a hand-made proc with the same id, target, cwd and env names under the same kernel cannot be told apart and is removed; a proc exec'd between the listdir and the `rm` is lost. A shared kernel is passed as `<root>`, not listed.

## 5. Tests

Sources: `$H/src/kernel`, `$H/src/human`; no model. Both in `proto9/test/base/`; a line each in `test/run` and `test/README.md` when free.

- `blueprint-cli` (`blueprint-cli.sh`, no kernel): show with vars prints the exact plan; exit 2 for a var not given, not read, twice, no `=`, on read, a bad letter, goal without the ext, bad timers, destroy with `src()` and no `--src`; a value starting with `-` is taken.
- `blueprint-tree` (`blueprint-tree.sh`, scratch root; the harness execs `boss`, a human, as sender). Build: `done` lines, the worker has 1 letter, `agent goal` prints, `timer ls -j` has the name. Build again: all `there`, still 1 letter. With `mine` exec'd under the team kernel: destroy removes the leaves, keeps the kernel, exit 1. After `rm --kill mine`: destroy 0, folders and src folder gone, `boss` intact. Again: only `not there`. Also: id taken by `kernel add` (kept, target alive); other cwd by `--var` (kept); stopped leaf (removed); stopped kernel with a child (kept); src folder edited (kept).

## 6. Files (each stays under 400 lines / 20 KB)

`aos-blueprint` +50 lines (left-to-right options, `--var`, destroy, help); `aos_blueprint.py` +100 (`var()`, `load(path, vars)`, argument checks); `aos_blueprint_run.py` +75 (show, check, goal and mail after exec); `aos_blueprint_src.py` +30 (`timers.json`, `compare()` split from `make()`); new `aos_blueprint_destroy.py` ~140; README, `docs/01`, `docs/02`, one example; two test files ~120 each.

## 7. Open points

1. `var()`: I read it as covered by the approved `--var`. Without it: vars as globals of the blueprint file; cost: names from nowhere.
2. `not there` avoids a new word; `gone` reads better but is (c). Or no line; cost: destroy on a wrong root prints nothing.
3. Proving "built by this blueprint" needs a mark on the proc, a new name; not proposed.
4. To try in scratch: `goal set` with text starting with `-`; whether an agent carrying eca answers `agent status` before its first attach; whether `rm --kill` returns after the folder is gone.
