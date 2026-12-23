# proto9/test

Regression harnesses: `decl/` (the internal checker `checker/`, used by `fit`), `ns/` (namespace start), `eca/`, `llm/` (llm client, hook seal, `help`), `base/` (spec points the code had missed), `fit/` (spec x object cross table), `mail/` (letters), `tidy/` (moving procs). Not installed (install copies lib, src, tool only).

## Run

```
proto9/test/run <home> [--work <dir>] [--only NAME...] [--verbose]
```

- `<home>`: an installed scratch home (`proto9/install/install <home>`); it and `--work` must be under `~/aos/scratch/`.
- `--work`: default `<home>/../test-work`; each harness gets `<work>/<name>/` (wiped first), full output in `<work>/<name>.log`.
- `--only`: harness names from the tables.
- `--verbose`: print every harness line, not only FAIL lines.
- Environment: every `AOS_*` is removed and `~/aos/home/bin` is taken off PATH; then `<home>/bin` goes first and `AOS_HOME=<home>`.
  The harnesses never touch the live tree. `check` needs no aos-boot; those in `ns/`, `eca/`, `fit/` boot a kernel of their own under `--work`, shut down by a trap.

## Output contract

Each harness prints `PASS name` / `FAIL name` lines (a failure then has indented `want`/`got` or `diff` lines) and a last line
`<harness>: P pass, F fail`. The runner prints only FAIL and `SLOW` lines and each count line, then
`test: P pass, F fail, S skipped` (S = harnesses skipped: without bwrap, the `ns-*` ones, each named on a `SKIP` line). Exit 0 all pass, 1 any fail, 2 usage. No count line = one fail.

## Harnesses in `decl/`

| Name | Files | What |
|---|---|---|
| check | check.sh, check-more.sh, check-exec.sh, check-build.sh | `checker/decl-check`, offline (X a plain folder or missing, no aos running): shell and stdin ways, exit code only, the four places (executables, subfolders), bad files, `use`, `$ref`, cycle, the 2000 ms limit, signal death, `--test`, `-v`, optional, exit codes 0/1/2, the reserved names; `aos-inst` itself. Time columns blanked. Fixtures are built by check-build.sh under `<work>/check/f` |

`lib.sh` holds the shared helpers (`init`, `t`, `finish`), sourced by every harness.

## Harnesses in `ns/`

| Name | Files | What |
|---|---|---|
| ns-exec-link | exec-link.sh | `kernel exec --ns` of a source folder whose `.exec` is a link, a link to a link, or goes through a folder link: it must start, and the folder the link leads out of must not be given. Boots `<work>/ns-exec-link/r` |
| ns-sock | sock.sh | A namespace list that names a socket inside another proc's instance under the same kernel gives that proc the socket (`sock-given`: it connects and gets the reply); the whole instance (`instance-refused`) and a FIFO in it (`fifo-refused`) are still refused. Boots `<work>/ns-sock/r` |
| ns-nest-ro | nest-ro.sh | A kernel started under a kernel shut in with `{"fs":{"rest":"ro"}}` (`nest-ro`; `/proc` must stay writable for the uid map) can still `exec --ns` a program; control `nest-hidden`: the same under `"rest":"hidden"` given `/usr` and the work folder. Boots `<work>/ns-nest-ro/r` |
| ns-widen | widen.sh | A proc shut in cannot widen its own namespace: its `--ns` list file under an `rw` path or under its cwd is refused at `exec`; a folder on the way to its cwd, under its `rw` path, swapped for a link is refused at the next `start`; controls: a plain `rw` list, and a link above the cwd outside every writable path, start. Boots `<work>/r` |
| ns-proc | proc.sh | `rest` `"hidden"` without `"ps"` has its own `/proc` (few pids, cannot signal outside); a `setsid` child dies with `kernel kill`, also when the program ignores SIGTERM and the kill ends in SIGKILL (lists `{"fs":{…}}`, `rest` `"open"`, `"ro"`, `{}`); `rest` `"ro"` cannot reach the session bus (`systemd-run --user` writes no marker; skipped without `/run/user/<uid>/bus`). Boots `<work>/r` |
| ns-hide | hide.sh | A proc shut in cannot rename a folder on the way to a hidden path, so `hide` still holds at the next start: with `rest` `"hidden"` and `rw` (`mv` of the folder above the hidden file fails, `cat` fails, after `kill` and `start` no name shows the secret and `ls` still shows the folder; control: a folder not on the way is renamed) and with `rest` `"open"` and no `rw` (neither of two folders above fails to move; a sibling does). Boots `<work>/r` |
| ns-shell | shell.sh | The shell tool of an agent that is itself shut in runs in an inner box (only cwd and a fresh /tmp writable; no instance, socket, door, home, network). Boots `<work>/r` on the fake llm |

## Harnesses in `eca/`

`eca-*`: see [eca/README.md](eca/README.md).

## Add a test

- A case: add a `t NAME RC STDOUT STDERR CMD...` line to a harness file (spec folders are built in `check-build.sh`). STDOUT/STDERR are compared without the last newline.
- A harness: a script that sources `lib.sh`, calls `init <name> <home> <work>`, ends with `finish`; list it in `HARNESSES` in `run`.
- Keep files within 300 lines, 8 KB, 200 chars a line; kill any helper you start by its recorded pid.

## Harnesses in `llm/`

| Name | Files | What |
|---|---|---|
| llm-edge | edge.sh, edge.py | `oaicli.body_text`: a key escaped in a UTF-16 JSON body never shows; `hook_seal` returns when a hook's lookup stalls. No kernel |
| llm-from | from.sh | An agent's llm line without `--from`: the ledger "from" is its endpoint (round and compact); `--from` wins; a bad `"agent"` in stdin is 2; a `"who"` limit matches it; the model behind is handed `"agent"`; `--from` with a blank is 2 and not booked; a button without `--from` records `-`; stdin nested too deep is 2 |
| llm-stat | stat.sh | `llm readings`: projection, one call's diff, epoch kept and renewed |
| llm-help | help.sh | Every llm we ship (`fake-llm`, `openai-text`, `openai-image`, `human-llm`, `eca-llm`, `webchat-llm`) answers `help`: exit 0, lines with a TAB, nothing on stderr, stdin not read (`/dev/null`, closed, endless); `--model help` is a model name. No kernel |

## Harnesses in `base/`

| Name | Files | What |
|---|---|---|
| base-fixes | fixes.sh | `bin/` holds only `aos` and `aos-*`; a bare proclib proc has `X/state` and `X state` prints it; a proc hook takes `-b` only on `before_` events (1 otherwise, nothing added); `aos stat` with no path is `aos stat .`; `aos-eca-usage` usage errors (no X, `-t` not a number or not > 0, unknown flag, extra word) are one `error: ` line, exit 2, empty stdout. Boots `<work>/base-fixes/r` |
| kernel-race | kernel-race.sh, kernel-race.py | `kill` racing `start` on one proc (never `stopped` with a live process, never two); a `kill` in flight when the kernel stops is saved `stopped` and not woken; a proc id cannot be `help` (`--name help` refused, a target named `help` gets `help-2`); a stop asked while the kernel wakes its procs at start stops at once. Boots `<work>/r` |
| hook-robust | hook-robust.sh | A proc's hooks file that is there and cannot be read: no start, the file unchanged; `hook <ev> rm -- help` on the llm kernel and an agent; a blocking hook's processes end when the agent is killed or stopped, and when the llm kernel is killed; `llm call -- help` reaches a preset named help. Boots `<work>/r` |
| agent-cli | agent-cli.sh | A refused `ext add kernel` / `ext add attention` leaves nothing (no `kernel exec`, no hooks); `ask -t nan|inf` is exit 2 and takes nothing in; `mail send` to nothing is 1, never 124-127; `tools get|rm -- help`. Boots `<work>/r` |
| agent-save | agent-save.sh | A message said with `--queue` while a round runs, not yet taken in, survives `kill -9`: in `save.json`, answered after `kernel start`, `listen` returns. Boots `<work>/r` |
| blueprint-link | blueprint-link.sh | `aos-blueprint` make() on a base whose `agent/` is a link to an outside folder: the outside folder is unchanged, the copy is a real folder with the edits, a second build only compares. No kernel |
| blueprint-cli | blueprint-cli.sh | `aos-blueprint show` with vars prints the exact plan; exit 2 for a bad, missing or repeated var, a bad timer, a goal without its ext, destroy of a `src()` without `--src` (28 checks). No kernel |
| blueprint-tree | blueprint-tree.sh | `aos-blueprint` build and destroy on a scratch root: build twice is all `there`, destroy removes only what build made (63 checks). Boots its own root; no model |
| peer-link | peer-link.sh | A hub commit holding `tree -> <victim>` and `mail/me/peer -> <outside>` (a bare repo in the work folder, no network): after `peergit.ready`, the list write and `unload`, victim and outside are untouched, for a new clone and one made before the fix; no link left in the clone. No kernel |
| webchat-http | webchat-http.sh | webchat's HTTP port (wcpage's Server with a stub W, no token): a `Host` other than `127.0.0.1:<port>` / `localhost:<port>` is 403; a negative `Content-Length` is 400; one connection over the cap is closed at once; an idle connection ends (idle limit set to 1 s). No kernel |
| stub-view | stub-view.sh | A folder's `.exec` stub (aos_mt.place_stub) gives its install program the folder: `aos exec F eca help x` with meta.json, and with none: through a view of links (`aos exec V eca`, `aos call eca` with cwd V, as aos-mount shows it), the stub run alone in a copy without meta.json; `obj_of_self` of mail-exec the same; another program's stub and `AOS_OP` not exec give none. No kernel |
| history-clear | history-clear.sh | Ranges on `history ls\|rm\|set\|summarize` (negative, bad forms exit 2 and change nothing); `rm --all`; `agent clear` empties history and keeps goal, tools, totals, ids and inbox, refused with 1 while a round is stalled or running. Boots `<work>/r` |
| listen-next | listen-next.sh | `agent listen` with no id: earliest unheard reply first, one per call; replies returned by `ask` or `listen <id>` count as heard; waits for the earliest pending message; a cancelled answer is a reply; exit 2 with nothing to listen for, also after a restart. Boots `<work>/r` |
| compact-hold | compact-hold.sh | `agent compact` holds the agent itself: `ctl resume`/`pause` during it start no second model call; a second compact and one from inside the round are refused; the time limit before the model call leaves history unchanged; `ctl stop` in each phase; the `compacting:` line; wca's warnings and `cut`. Boots `<work>/r` |

## Harnesses in `fit/`

`fit` and `fit-test` cross every spec folder with decl files against live objects; see [fit/README.md](fit/README.md) for builders, tables and how to add a row.


## Harnesses in `portable/`

| Name | Files | What |
|---|---|---|
| portable-move | move.sh | Copies the home to `<work>/h1`, boots `<work>/t1/r` (agents with a timer and a hook, a kernel with a proc, an llm kernel, human; one agent slept, one stopped), shuts it down, `mv`s h1 to h2 and t1 to t2, boots with `AOS_HOME` = h2: `ls -l` as it was with targets in h2; the woken agent's tools, timer, hook, llm and `ask`; a letter put by path into the stopped agent; no old path in kept files or links; a `cp -r` of `src/human` and `src/fsm-text` outside the home runs; with `AOS_HOME` unset a kernel refuses and the registry is byte-identical |

## Harnesses in `updatable/`

| Name | Files | What |
|---|---|---|
| updatable-follow | follow.sh, follow-more.sh | Boots `<work>/r`; agents from copies of `src/fsm-text` (fake llm): `src diff` / `src merge` for each row of the three-way rule (`keep` of the admin's llm, `take` of a changed system text, a new tool and an added ext name, `conflict` and the base moved after a merge, a removed tool staying removed, the same change on both sides = no line), an agent with no base (`conflict`, merge writes it), an unreadable `save.json` (the agent does not start, the log names the file, the file is byte-identical), flags are exit 2, a kernel and an llm kernel print nothing; then a tree is shut down, the home replaced by a fresh copy at the same path and booted again: same `kernel ls`, history length, `ask`, the slept agent wakes |

## Harnesses in `tidy/`

They test `wf/tools/` programs, taken from the repo this folder is in.

| Name | Files | What |
|---|---|---|
| aos-refs | refs.sh, refs.py | `wf/tools/aos-refs`: each class on a made-up tree and outside places (fake crontab, watch policies, a git repo), look-alike ids not hit, env values never printed, nothing changed without `--do`, links repointed and put back; then on a root at `<work>/r` an agent's llm line repointed and put back with its odd words, a stopped holder left and named |

## Harnesses in `misc/`

| Name | Files | What |
|---|---|---|
| audit-misc | misc.sh, p-*.sh | Runs every part file `p-<area>.sh` (one per area fixed by line audit-fix-misc-1220; each file's first line says what it checks) with `<work>/<area>`; a part with no count line is one fail. Parts boot roots of their own under their work folder where they need one |

## Harnesses in `mail/`

`mail`, `mail-pointer`: see [mail/README.md](mail/README.md).
