This file contains main of the interface checker spec: role, program or proc, calls, answers, timeouts, checking versus testing, env, and the interface side.

# check: main

← [check](readme.md)

A, target, the five rules, "Executable file", "Writable file", "Comparing layouts": see aos-spec/base/iface. exec, `.aosm`, meta: see aos-spec/base. Request, endpoint, `.sock`, `.in` / `.out`: see aos-spec/base/req. proc, `state`, log, `ctl stop`: see aos-spec/proc. Below, C is an interface checker's endpoint. Rules and `readonly` are in [main-rules.md](main-rules.md); `kind` and the promise are in [main-kind.md](main-kind.md).

## Role

### What the interface checker is

An interface checker judges whether target matches a given interface and returns an answer.

- This spec defines only C's external behavior: calls, answers, and constraints while judging. Language and internals are unspecified; implementations may differ without changing calls.
- This does not replace aos-spec/base/iface, whose five rules still define how A judges target. It defines the program applying those rules.

### C is a program or a proc

C may be a runnable program (executable file or folder with an exec metatable; see "exec" in aos-spec/base) or a proc accepting requests (`.sock`, `.in` / `.out`; see "Two ways to send a request" in aos-spec/base/req). The caller must say whether it runs C or sends a request.

- A request-accepting C is a proc: `state`, log, and `ctl stop` follow aos-spec/proc; stopping follows "Cleanup" in aos-spec/base/req.
- A runnable program has none of these.

### How C is called

`C iface <subcommand>`: use these words as argv when running C or sending it a request.

Keep C's files under `C/iface/` (see "Wrap the endpoint's top level" in aos-spec/base/req).

`C/iface/` belongs to program C. The iface meta referenced by an interface folder's `.aosm` is an interface-side setting (see "Comparing layouts" in aos-spec/base/iface), not the same thing.

## check and answers

### check

`check [-t|--timeout S] <interface> <target>`: judge whether target matches `<interface>`.

- An `<interface>` given as a path is object A, judged by the five rules of aos-spec/base/iface. Its entries follow that spec (executable file A itself, `A/.iface`, or `A/.exec`); `.sock` and `.in` / `.out` cannot be entries.
- An executable entry given only `help` instead of a target prints its usage without judging (see "What is not called with words" in aos-spec/base). C always passes an absolute target path, avoiding confusion with that word.
- `<interface>` is an absolute path, or a name listed by `kind ls` (see [main-kind.md](main-kind.md)). `<target>` accepts only an absolute path. Absolute paths are recognized per "How absolute paths are recognized" in aos-spec/proc. For C accepting requests, relative paths would resolve against C's cwd (see "Only argv and stdin go with a request" in aos-spec/base/req).
- Implementations may add arguments and modifiers, for example `--run=no` to compare layouts without running interface-side programs. Explain all additions.

### The answer

Read the first stdout line per "Executable file" in aos-spec/base/iface:

| First line | Meaning | Exit code |
|---|---|---|
| `ok` | target matches | 0 |
| `error: <explanation in English>` | Cannot tell, or the interface is invalid | 2 |
| Anything else | target does not match; one reason per line, preferably `path: reason` | 1 |

- Always put the answer on the first line; never leave it empty. Later lines do not affect the answer.
- Invalid calls (missing argument, relative path, unknown flag) also return `error: …` with exit code 2.
- iface commands never print to stderr.

### Waiting too long is cannot tell

A timeout means "cannot tell", not a mismatch.

- Limit the entire `check`, from start to answer, to T seconds. T has a changeable default (see "timeout").
- Include interface-side checkers, waits for "Writable file" answers in aos-spec/base/iface, and C's target calls (see "kind") within T.
- `check -t S` uses S seconds for this check without changing the default.
- On timeout, stop the check and end anything still running. Answer `error: …`, naming what it awaited and for how many seconds.

### timeout

`timeout`: inspect or change T's default.

- `C iface timeout`: print the current default in seconds on one stdout line.
- `C iface timeout S`: set it to S for subsequent `check` calls without `-t`. On success, return 0 with empty stdout.
- Persist changes across restarts or subsequent runs; storage is up to the implementation. Anyone able to call C can change it.
- S is a positive number of seconds, optionally fractional. Otherwise, return a non-zero exit code, explain in English on stdout, and change nothing.

### Checking and testing

Judging behavior that requires changes (for example whether `ctl stop` stops the target) is testing, not checking.

- Test only instances you started, never targets others supply.
- `check` does no testing; no testing subcommand exists.
- `check` answering `ok` therefore covers only behavior observable without changes.

### env when running the interface side

When running interface-side checkers, omit `AOS_PROC_SELF` and `AOS_AGENT_SELF` from env (added by aos-spec/proc/kernel and aos-spec/agent). They identify C, not the target.

### The interface side is not restricted

aos-spec/base/iface still does not restrict calls made while judging. This spec restricts C itself, not interface authors (see "The promise").
