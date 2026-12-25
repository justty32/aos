Details of the namespace rules in main, except those on paths (main-detail-fs.md); sections use its headings.

# ns: details

← [ns](readme.md)

X is a proc's endpoint.

## Shutting in

- This spec needs a system that can control one process tree's visibility and usage without administrator rights. See impl.md for the standard implementation's requirements for each component.
- An implementation may support only some components. Treat an unsupported component as unavailable on this machine per "Not started when it cannot be done".
- What starts it reads the list and resolves paths as seen from its side.
- A non-proc has no endpoint or record; whoever runs it chooses its temp folder.

## The list

- The list is a UTF-8 JSON object. `{}` also shuts in, with nothing controlled. Merged with lists that only limit use, the merged list says so with `"fs": {"rest": "open"}`.
- Refused: a list file that is not a regular file (without waiting on a FIFO) or is over 1 MiB; a key written twice in one object; a path not writable in UTF-8 or longer than the system takes.
- A list cannot reference another list. What starts it combines lists per "Merging".
- Without `env`, pass only the default names per "env: environment variables" below.

## net: network

- The only value is `"off"`. Nothing outside this machine is reachable. On unix, ports opened by others on this machine are also unreachable.
- A unix socket is a file controlled by `fs`; `net` does not affect it. An abstract unix socket is no file: only `"off"` blocks it.
- On Windows, local connections remain available. Socks are pointer files, so requests and stop notifications use local TCP. Other local services therefore remain reachable too; `"off"` blocks only connections outside this machine. It also blocks only the program's own connections: the program can still ask Windows to open a URL in the user's browser and send data out in that URL; Windows has no setting to turn this off.

## ps: processes

- The only value is `"own"`.
- Other processes cannot be listed or signalled; their memory and env cannot be read.

## ipc: shared memory outside files

- It is System V shared memory, semaphores and message queues, and POSIX message queues.
- The values are `"own"` and `"shared"`. In merging, a list with `rest` `"hidden"` and no `ipc` counts as `"own"`; one without `fs` or with another `rest`, and no `ipc`, does not count.
- To open it with `rest` `"hidden"`, every list with that `rest` has to say `"shared"`: a list that adds paths cannot open what the shared list closes.
- An abstract unix socket is closed off only by `"net": "off"`, not by `ipc`.
- POSIX shared memory is files in `/dev/shm`: `fs` controls it.
- Linux kernel keyrings too. `"own"`: the key calls fail (`ENOSYS`) inside. `"shared"`: the account's user keyrings are as outside.
- Every proc shut in starts with a new empty session keyring: keys do not pass, as env. `/proc/keys` may still list their numbers and names.

## mem and cpu: usage limits

- `mem`: a positive integer in bytes, or a string containing a number followed by `K`, `M`, or `G`, in multiples of 1024. `"2G"` is 2147483648.
- `cpu`: a number of at least 0.01 (less would not start in time), applied in steps of 0.0001. `2` means two CPUs' worth; `0.5` means half of one. `1e999` is refused.
- If the system kills a proc for exceeding `mem`, what starts it records its end per its own spec.
- Only memory and CPU are controlled. Model usage is outside this spec.

## env: environment variables

- Use a JSON array of names. Names contain only English letters, digits, and `_`, and cannot start with a digit. Invalid names follow "Not started when it cannot be done".
- Write names in full; no wildcards.
- A listed name absent from the env of what starts it has nothing to pass; this is not an error.
- With `env` written (even `[]`), only listed names pass; variables such as `PATH` and `AOS_HOME` are passed only if listed.
- Default names, for a proc shut in when no list writes `env`: `PATH`, `HOME`, `USER`, `LOGNAME`, `SHELL`, `LANG`, `LANGUAGE`, `TERM`, `TZ`, every name starting with `LC_`, and every name starting with `AOS_`. On Windows also `SYSTEMROOT`, `WINDIR`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`.
- Nothing else passes by default: keys and tokens in the env of what starts it stay out unless listed (as sudo's env_reset and the env systemd gives a service).
- Control only variables passed at start, not those the target sets later.
- Every system supports this. Windows names are case-insensitive.

## shell: the shell tool

A model writes the command, so it gets less than the agent it runs in. It gets, at the same paths:

- The cwd, and the paths the merged list names in `ro` and `rw`, as the agent sees them. What `rest` leaves visible but no entry names is not given: with `rest` `"ro"` or `"open"`, list what commands need.
- `$AOS_HOME` and `sys`, read only; a fresh empty temp folder.

Not given, also inside a folder it gets:

- Its own instance: never.
- A kernel's folder (a `kernel` folder holding `procs`, so every proc instance under it): only if an entry of the list or of `sock` names it, or a path in it (then that path).
- Socks and request pipes (`.in`, `.out`): only if `sock` names them, or a folder above them.
- `/`, `/dev`, `/proc`, `/sys`, and the temp path itself, listed or not.

The keys:

- `sock`: absolute paths, `home`, `home/<rest>`; they need not exist at start. A sock is given by itself. A folder is given only where the list gives it; all in it is then given as the agent sees it, except the agent's own instance. The agent must see it too: naming a path here does not add it to `fs`. A sock lets the command do all that its owner takes requests for.
- `net` `"on"`: the agent's own network. If any list has `"net": "off"`, the record says `"off"`.

A folder too big to look through is left out, unless `sock` names it; the cwd is given all the same, without that promise for what is deep in it. A path reached through a link that lies where a command may write is left out: a command could point it elsewhere; name the real path. The tool says in its output which named path the command does not get, and why, except for a sock that only `fs` names.

`shell` does not limit the agent or its other tools. A list with only this key shuts in.

## Merging

Order does not affect the result. Example:

```
{"fs": {"ro": ["/data"]}, "net": "off", "mem": "4G"}
{"fs": {"rest": "ro", "rw": ["/data/out"], "hide": ["home"]}, "mem": "2G"}
```

Merged:

```
{"fs": {"rest": "hidden", "ro": ["/data"], "rw": ["/data/out"], "hide": ["home"]}, "net": "off", "mem": "2G"}
```

## Only narrower

- Resolve paths in an inside list as seen inside. An invisible path counts as missing; follow "Not started when it cannot be done".
- Inside, `rest` `"open"` uses its own namespace, not the outermost one.
- If the system cannot add another layer from inside, follow "Not started when it cannot be done".
- Whether outer `mem` and `cpu` limits cover a proc shut in again inside depends on the system and implementation.

## Not started when it cannot be done

- Check everything before starting. On failure, start nothing and leave nothing half done.
- Do not check absent components: a machine without `mem` support can still start a list without `mem`.
- The explanation gives only keys and paths, nothing else.
- Any error while one proc's list is worked out, also an unforeseen one, keeps only that proc from starting.

## A proc shut in is still a proc

- The stop notification must reach the target, not stop at a wrapper layer, just as without shutting in. For example SIGTERM.
- Return the target's exit code or signal as usual.
- Logging stays unchanged: what starts it opens and connects stdout and stderr outside (see log in aos-spec/proc).
- To send a request from outside, X must be visible there.

## The record is at X/ns/list.json

- Store the merged list as one JSON object, without the entries a `hide` beat. Keep place names and `home/<rest>` unchanged; do not replace them with paths.
- Rewrite it at each start. Read it to see which list the proc got.
- `X/ns/` holds `list.json` and `tmp/`.
