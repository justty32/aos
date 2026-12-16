This file contains main of the interface checker spec: role (what the interface checker is, a program or a proc, how it is called) and check and answers (`check`, the answer, waiting too long, `timeout`, checking and testing, env, the interface side).

# check: main

← [check](readme.md)

A, target, the five rules, "Executable file", "Writable file", "Comparing layouts": see aos-spec/base/iface. exec, `.aosm`, meta: see aos-spec/base. Request, endpoint, `.sock`, `.in` / `.out`: see aos-spec/base/req. proc, `state`, log, `ctl stop`: see aos-spec/proc. Below, C is the endpoint of an interface checker. Rules and `readonly` are in [main-rules.md](main-rules.md); `kind` and the promise are in [main-kind.md](main-kind.md).

## Role

### What the interface checker is

The interface checker is the thing that judges: someone asks "does target match this interface"; it judges, and it answers.

- This spec covers only what C looks like from outside: how it is called, how it answers, and what it keeps to while judging. What it is written in and how it works inside are not covered; with another implementation, the calls stay the same.
- This spec does not replace aos-spec/base/iface: how an object A judges target is still the five rules there. This spec covers the thing that runs those five rules.

### C is a program or a proc

C can be a program that is run (an executable file, or a folder with an exec metatable; see "exec" in aos-spec/base), or a proc that accepts requests (`.sock`, `.in` / `.out`; see "Two ways to send a request" in aos-spec/base/req). The caller must say whether it runs C or sends C a request.

- One that accepts requests is a proc: `state`, log, and `ctl stop` follow aos-spec/proc, and when it stops it cleans up per "Cleanup" in aos-spec/base/req.
- A program that is run has none of these.

### How C is called

`C iface <subcommand>`: when C is run, this is its argv; when a request is sent to C, this is the request's argv.

C keeps all its own files under `C/iface/` (see "Wrap the endpoint's top level" in aos-spec/base/req).

`C/iface/` belongs to the program C. The iface domain's meta that an interface folder's `.aosm` points to (see "Comparing layouts" in aos-spec/base/iface) is a setting of the interface side. The two are not the same thing.

## check and answers

### check

`check [-t|--timeout S] <interface> <target>`: judge whether target matches `<interface>`.

- `<interface>` is an object A: C judges by the five rules of aos-spec/base/iface. A's entries follow that spec (an executable file: A itself, `A/.iface`, `A/.exec`); `.sock` and `.in` / `.out` are not accepted as entries.
- An executable entry given the single word `help` in place of a target prints how it is called and judges nothing (see "What is not called with words" in aos-spec/base). C always passes target as an absolute path, so target is never taken for that word.
- `<interface>` and `<target>` accept only absolute paths (recognized per "How absolute paths are recognized" in aos-spec/proc). C may be one that accepts requests, where a relative path would be resolved from C's cwd (see "Only argv and stdin go with a request" in aos-spec/base/req).
- An implementation may add arguments and modifiers of its own, for example `--run=no`: compare layouts only and run nothing on the interface side. What it adds, it must explain.

### The answer

The answer follows "Executable file" in aos-spec/base/iface and is read from the first line of stdout:

| First line | Meaning | Exit code |
|---|---|---|
| `ok` | target matches | 0 |
| `error: <explanation in English>` | Cannot tell, or the interface is written wrong | 2 |
| Anything else | target does not match; one reason per line, suggested form `path: reason` | 1 |

- C's first line is always the answer; it is never left empty. Lines after the first do not affect the answer.
- A wrong call (a missing argument, a relative path, an unknown flag) also answers `error: …` with exit code 2.
- Commands of the iface domain never print to stderr.

### Waiting too long is cannot tell

Waiting too long counts as "cannot tell", not as a mismatch.

- One `check`, from its start to its answer, waits at most T seconds in all. T defaults to 3 seconds and can be changed (see "timeout").
- Running the interface side's checker, waiting for the answer of "Writable file" in aos-spec/base/iface, and C's own calls on target (see "kind") all count within these T seconds.
- `check -t S`: use S seconds for this one check; the default is not changed.
- When the time is up, C stops (whatever is still running is ended) and answers `error: …`, saying what it was waiting for and for how many seconds.

### timeout

`timeout`: see and change the default of T.

- `C iface timeout`: one line on stdout, the current default in seconds.
- `C iface timeout S`: change it to S; from then on every `check` without `-t` uses it. On success, exit code 0 and nothing on stdout.
- After C stops and starts again, or the next time it is run, the changed value still holds; how it is stored is implementation. Anyone who can call C can change it.
- S is a number of seconds greater than 0 and may have decimals. Anything else: non-zero exit code, stdout explains in English, and nothing is changed.

### Checking and testing

What can only be judged with calls that change things (for example, whether `ctl stop` really stops it) is not checking; it is testing.

- Testing is done only on one you started yourself, never on a target someone else hands over.
- `check` does no testing, and there is no subcommand that tests.
- So the `ok` of `check` only means: the part that can be seen without changing anything is right.

### env when running the interface side

When C runs the interface side's checker, the env does not carry `AOS_PROC_SELF` and `AOS_AGENT_SELF` (the variables aos-spec/proc/kernel and aos-spec/agent add). These two tell about C itself, not about the thing being checked.

### The interface side is not restricted

aos-spec/base/iface still does not say which calls may be made while judging: interface authors are not restricted by this spec. What this spec restricts is C itself (see "The promise").
