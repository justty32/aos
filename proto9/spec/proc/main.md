This file contains main of the proc spec: start and stop (what starts it, `ctl stop`, answer pending calls before stopping), state and source (`state`, `src`, the requests a proc with a sock accepts), and common rules (unknown calls, who owns `ctl` and `state`, how absolute paths are recognized, write little, nothing that grows forever).

# proc: main

← [proc](readme.md)

Request, endpoint, exit code, end frame, `.sock`, `.in`/`.out`: see aos-spec/base/req. `help`, "Common exit codes": see aos-spec/base. A proc is a runtime instance. Below, X is the endpoint of a proc.

## Start and stop

### What starts it

When a proc is started by something else, this spec calls that something "what starts it". The thing it runs, which becomes this proc, is the target.

- The spec of what starts it defines how to start, kill, and start again after a stop.
- Some procs are not started by anything else; rules that concern these procs say so.

### ctl stop

`ctl stop`: stop itself. Exit code 0 means success.

### Answer pending calls before stopping

On `ctl stop`, or when what starts it tells it to stop itself, answer the pending calls before stopping. Send the end frame for each (see "Exit codes and frames" in aos-spec/base/req), so no caller gets a 125 without an end frame.

- A call that is still waiting and cannot be answered now gets a result right away, as specified by its domain, and then the proc stops.
- Once it starts stopping, it accepts no new calls; where a domain's spec says otherwise, follow it.
- How long answering takes is up to the implementation. The spec of what starts it defines how long it waits at most.

## State and source

### state

`X/state` is a readable file. Read it directly; its content is the current state.

- The first line holds one word only: `running` or `stopping`; once the proc starts stopping, it is `stopping`. What follows is not specified.
- The file is named `X/state`. `status` is another name for the `state` request: `X status` is the same as `X state`.
- When the proc ends (stops or is killed), it removes its own `X/state` and does not leave an old file saying `stopping`.

### src

`src`: the last line of stdout is the location of the source or source definition used to start this proc.

- The location is not limited to unix paths; it may also be empty.
- This call is optional. If it is not implemented, there is no source.

### A proc with a sock also accepts state and log

A proc with a sock also accepts the two requests `state` (`status`) and `log`. Having a sock means X accepts requests: it has `.sock`, or `.in`/`.out` (see "Two ways to send a request" in aos-spec/base/req).

- The stdout of `X state` is the content of `X/state`.
- The stdout of `X log` is the last part of X's log.

### A proc with a sock also accepts help

A proc with a sock also accepts `help`, per "help" in aos-spec/base: `X help` prints what X's level accepts and changes nothing. Exit code 0.

- One line per word: proc's own words (`ctl`, `state`, `status`, `log`, and `src` when it has one) and each domain X carries.
- To see inside a domain, call `X <domain> help`.
- X should also answer `X help <word>…` and `X <action> help`, which look deeper and explain one action, per "help followed by words" in aos-spec/base.

## Common rules

### Unknown calls

For an unknown call, return exit code 2 and do nothing. stdout says in English what this level accepts, or says to call `help` (see "Common exit codes" and "help" in aos-spec/base). A call with no argv, or an unimplemented optional item, also counts as unknown.

Anyone may therefore send a read-only call of another domain (for example `X <domain> status`) to an X known to be a proc, to ask whether it belongs to that domain. A proc that does not belong to it does nothing, per this rule.

### ctl and state belong to proc

`ctl` and `state` (including the alias `status`) belong to the proc spec: `X ctl …`, `X state`, and, as a file or folder, `X/ctl`, `X/state`, `X/status`.

Other domains add nothing of their own to them:

- No `ctl` subcommands are added.
- The meaning of existing `ctl` subcommands is not changed.
- They do not define what `state` contains; its content follows the rule "state" above.

A domain's own state and control go under that domain, for example `X <domain> status`, `X <domain> ctl`.

### How absolute paths are recognized

Wherever a spec says "only absolute paths are accepted", recognize them by this rule. First check how the path starts:

| Form | What it is | Example |
|---|---|---|
| On unix: starts with `/` | A unix path and an absolute path, even if it contains `://` | `/data/a://b` |
| On Windows: starts with a drive letter and `:\` or `:/`, or with `\\` | A unix path and an absolute path, even if it contains `://` | `C:\data\a`, `\\host\share\a` |
| Starts with neither, and contains `://` | Not a unix path | `xxx://…` |
| Anything else | A relative path | `./x`, `../x`, `x` |

### Write little, and nothing that grows forever

Recommended: a subdomain writes files under the endpoint only when needed, and minds how often it writes. Its files should not keep growing the longer it runs while nothing cleans them up.

- For a file that is only ever appended to (a running record and the like), set a limit; when it is reached, cut the old part or switch to a new file. The subdomain's own spec states the limit, who cuts, and when.
