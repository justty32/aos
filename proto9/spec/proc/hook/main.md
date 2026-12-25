This file contains main of the hook interface: what a hook is, which domain uses it, events; how to register, remove, and list; notify-only and blocking hooks; and what happens when a hook cannot be called.

# hook: main

← [hook](readme.md)

Request, endpoint, exit code, "Programs to run later", and "Cannot be called, and ran and failed": see aos-spec/base/req; exec: see "exec" in aos-spec/base. Below, R is the endpoint of the one that holds the hooks, and D is the domain name under which the hooks are registered: `R D hook …`.

## Hooks and events

### What a hook is

hook: when something happens, run a program (see "exec" in aos-spec/base), with the event content as JSON through stdin.

When a hook is called, env has one extra variable, `AOS_HOOK_EVENT`, whose value is the event's name. A hook registered on several events can therefore tell them apart.

A hook is called under this spec's own contract, of the kind described in "What is not called with words" in aos-spec/base: it runs with only its recorded arguments (usually none) and takes no `<domain> <action>` words.

### Which domain uses it

A domain that uses the hook interface defines in its own spec the domain name under which hooks are registered, the events, the event JSON, and what happens after a block.

A level with hooks uses the word `hook` for them: programs run when something happens at this level. Per "Shared action words" in aos-spec/base, it uses no other word for this.

### Events

An event is an id containing only English letters, digits, underscores, and `-`, with no spaces. It must be given explicitly; there is no default.

## Register, remove, list

### Register: add

```
R D hook <event> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
```

- The name is taken from target's file name. A name clash within the same event causes failure; to use another name, give `--name N`. A name that has a blank, `/`, or a control character is refused: exit code 2, nothing added. To remove a hook named `help`, write `rm -- help`.
- The path is recorded, not copied.
- `<target> [argv...]` is the program to run and the arguments passed on every run, written per "Programs to run later" in aos-spec/base/req. To pass argv, write `--` before target.
- The domain may give `add` flags of its own, named with their meaning in its spec. A flag given is kept with the hook, across restarts.

### Remove: rm

```
R D hook <event> rm <name>
```

### List the hooks of one event

```
R D hook <event> ls
```

One per line: name TAB `blockable` or `notify` TAB target. With argv, the target column is the whole string of words (target and argv).

A hook added with a flag of the domain's own has one more column after target for each such flag: the word the domain's spec gives it. A hook without them prints exactly the columns above.

### List the events

```
R D hook ls
```

Lists only the events and how many hooks each has: event TAB count.

`ls -a` or `ls --all` lists everything: event TAB name TAB `blockable` or `notify` TAB target, then the columns of the domain's own flags as in "List the hooks of one event".

An event therefore cannot be called `ls`. It cannot be called `help` either (see "help" in aos-spec/base).

## Notify and block

### Notify-only hooks

Without `-b` (`--blockable`): notify only. What it returns is ignored, and R does not wait for the hook to finish.

### Blocking hooks

With `-b` (`--blockable`): wait for the hook to finish.

- A non-zero exit code means the action is not performed. A hook crash or timeout also counts as a block.
- A blocking hook can only be registered on events starting with `before_`.
- The timeout has a default; change it with `-t S` (`--timeout S`). S is a finite number of seconds above 0: otherwise exit code 2, nothing added.

### Several blocking hooks on one event

Run them one after another, in the order of `ls`. Stop as soon as one blocks; do not run the rest.

### The reason for a block

When a hook blocks, its stdout is the reason.

### A hook cannot be called

If the program the hook points to is gone or cannot run, let the action through; this does not count as a block.

- Cannot be called = never started at all, per "Cannot be called, and ran and failed" in aos-spec/base/req.
- A hook that starts but does not end properly (crashed, killed by a signal, timed out), or finishes with a non-zero exit code, counts as a block per "Blocking hooks".
- When a hook cannot be called, R prints one English warning line on its own stderr.
