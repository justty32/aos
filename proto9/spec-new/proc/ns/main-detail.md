This file contains the details of the namespace spec: edge cases of some rules in main; each section uses the corresponding rule's heading from main.

# ns: details

← [ns](readme.md)

X is a proc's endpoint.

## Shutting in

- This spec needs a system that can set, for one tree of processes, what it sees and how much it may use, without administrator rights. What each component relies on is in that component's section below.
- An implementation may do only some components. A component it does not do counts, per "Not started when it cannot be done", as one this machine cannot do.
- The list is read by what starts it, and paths are recognized as that one sees them.
- What is not a proc has no endpoint and gets no record; whoever runs it decides where its temp folder is.

## The list

- The list is a JSON object in UTF-8. `{}` is a list too: shut in, with nothing controlled.
- A list cannot refer to another list. To combine lists, what starts it merges them per "Merging".
- When `env` is not written, which environment variables the target gets follows the spec of what starts it.

## fs: which paths can be seen

How paths are written:

- Absolute paths are recognized per "How absolute paths are recognized" in aos-spec/proc. No `..`; `~` and `$NAME` are not expanded.
- A path may be a folder or a single file.
- A path listed in `ro` or `rw` must exist; one listed in `hide` need not.
- The same path in both `ro` and `rw`: writable. Also in `hide`: not seen.
- When a path is a link, what it points to is given; both the path as written and the real path are there inside.
- When `/a/b/c` is given, the names `/a` and `/a/b` can be seen inside, holding only the way to `c`.

Names of places:

- `sys`. On unix: `/usr`, `/etc`, and `/bin`, `/sbin`, `/lib`, `/lib64`. On Windows: the system folder and the folders programs are installed in (`%SystemRoot%`, `%ProgramFiles%`).
- `home`: the home folder of the account that runs it. On unix: `$HOME`. On Windows: `%USERPROFILE%`.

`rest`:

- `"ro"`: everything not listed is read only; other people's files and the home folder can be read too. Hide what it must not read with `hide`.
- `"open"`: what is not listed is as outside; what could be written can still be written. Use it to hide only a few places, for example `{"fs": {"rest": "open", "hide": ["home"]}}`.
- `"ro"` and `"open"` do not stop requests: a request can still be sent to any sock it can see. To keep it from reaching other procs, use `"hidden"`.

What "not seen" looks like differs by system; all of these count:

- On Linux: a hidden path that lies under something it can see shows as an empty folder or file that cannot be opened or listed; any other path not seen does not exist. It relies on a user namespace plus a mount namespace, for example bwrap; it cannot be done where the system turns off unprivileged user namespaces.
- On Windows: no permission. It relies on permissions, for example AppContainer.
- Other unix systems (for example macOS): no permission. It relies on the system's sandbox to block reads and writes.

## What fs always gives

- The temp folder is `X/ns/tmp`, emptied before each start. On unix: `/tmp` inside is this folder. On Windows: `TEMP` and `TMP` point to it.
- When `rest` is `"open"`, no separate temp folder is given; it is as outside.
- The cwd is the one what starts it gives this time. If the home folder is given as cwd, the home folder is writable, and `hide` cannot hide it.
- On unix, when `rest` is `"hidden"`: `/dev` is a copy made for it, with only the likes of `null`, `zero`, `random`, `tty`; `/proc` is its own; `/sys` is not given. These three cannot be listed.
- On unix, when `rest` is `"ro"` or `"open"`: `/proc` and `/sys` are as outside; `/dev` is such a copy for `"ro"` and the outside one for `"open"`. `/proc` becomes its own only with `"ps": "own"`.

## net: network

- The only value is `"off"`. Nothing outside this machine can be reached, and no port opened by others on this machine.
- A sock that is a unix socket is a file: `fs` controls it, and `net` does not affect it.
- On systems where a sock is a pointer file (Windows), requests go over local TCP. `"off"` must keep the addresses written in the pointer files it can see; where that cannot be kept, "Not started when it cannot be done" applies.
- On Linux: it relies on a network namespace. On Windows: it relies on the system's sandbox giving no network, for example AppContainer.

## ps: processes

- The only value is `"own"`.
- Other processes cannot be listed or signalled, and their memory and env cannot be read.
- On Linux: it relies on a pid namespace, and `/proc` holds only its own.

## mem and cpu: usage limits

- `mem`: a positive integer (bytes), or a string of a number followed by `K`, `M` or `G`, in multiples of 1024. `"2G"` is 2147483648.
- `cpu`: a number greater than 0. `2` is two CPUs' worth, `0.5` is half of one.
- A proc killed by the system for going past `mem` counts as a proc that ended; what starts it records it per its own spec.
- Only memory and CPU are controlled. Model usage is outside this spec.
- On Linux: it relies on cgroup v2 and needs a cgroup handed to this account (for example a systemd user session); without one it cannot be done. On Windows: it relies on a job object.

## env: environment variables

- The value is a JSON array; each item is one name. A name accepts only English letters, digits, and `_`, and the first character cannot be a digit. For a name that does not fit, "Not started when it cannot be done" applies.
- Names are written in full; there are no wildcards.
- A name listed but missing from the env of what starts it: there is nothing to pass, and it is not an error.
- Reminder: the likes of `PATH` and `AOS_HOME` are there only if listed.
- Only what is passed down at the moment of start is controlled. What the target sets later is not.
- Every system can do it. On Windows: names ignore letter case.

## Merging

The order does not affect the result. Example:

```
{"fs": {"ro": ["/data"]}, "net": "off", "mem": "4G"}
{"fs": {"rest": "ro", "rw": ["/data/out"], "hide": ["home"]}, "mem": "2G"}
```

Merged:

```
{"fs": {"rest": "hidden", "ro": ["/data"], "rw": ["/data/out"], "hide": ["home"]}, "net": "off", "mem": "2G"}
```

## Only narrower

- In a list written inside, paths are recognized as seen inside. A path it cannot see is a path that does not exist: "Not started when it cannot be done" applies.
- `rest` written as `"open"` inside follows its own namespace, not the outermost one.
- Where the system does not let a proc shut in add another layer, "Not started when it cannot be done" applies.
- `mem` and `cpu`: whether an outer limit also covers a proc shut in again inside depends on the system. On Linux with a systemd user session: a proc inside that reaches the session gets a cgroup beside the outer one, not under it, so the outer limit does not count it; one that cannot reach the session cannot do `mem` or `cpu` at all. To keep the outer limit whole, keep the session out of reach (hide `/run/user/<uid>`).

## Not started when it cannot be done

- Everything is checked before the start. If a check fails, nothing is started and nothing is left half done.
- A component not written is not checked: on a machine that cannot do `mem`, a list without `mem` still starts.
- The explanation gives only keys and paths, nothing else.

## A proc shut in is still a proc

- The notice that lets it stop itself must reach the target itself, as when it is not shut in; it must not stop at the layer wrapped around it. For example SIGTERM.
- The target's exit code (or signal) still comes out.
- The log is as before: stdout and stderr are opened outside and connected by what starts it (see log in aos-spec/proc).
- To send it a request, one outside must be able to see X.

## The record is at X/ns/list.json

- The content is the merged list, one JSON object. Names of places are written as they are, not replaced by paths.
- It is written again before every start. To know how a proc is shut in, read this file.
- `X/ns/` holds two things: `list.json` and `tmp/`.
