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
- A list cannot reference another list. What starts it combines lists per "Merging".
- Without `env`, pass only the default names per "env: environment variables" below.

## net: network

- The only value is `"off"`. Nothing outside this machine is reachable. On unix, ports opened by others on this machine are also unreachable.
- A unix socket is a file controlled by `fs`; `net` does not affect it. An abstract unix socket is no file: only `"off"` blocks it.
- On Windows, local connections remain available. Socks are pointer files, so requests and stop notifications use local TCP. Other local services therefore remain reachable too; `"off"` blocks only connections outside this machine. It also blocks only the program's own connections: the program can still ask Windows to open a URL in the user's browser and send data out in that URL; Windows has no setting to turn this off.

## ps: processes

- The only value is `"own"`.
- Other processes cannot be listed or signalled; their memory and env cannot be read.

## mem and cpu: usage limits

- `mem`: a positive integer in bytes, or a string containing a number followed by `K`, `M`, or `G`, in multiples of 1024. `"2G"` is 2147483648.
- `cpu`: a number greater than 0. `2` means two CPUs' worth; `0.5` means half of one.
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

## A proc shut in is still a proc

- The stop notification must reach the target, not stop at a wrapper layer, just as without shutting in. For example SIGTERM.
- Return the target's exit code or signal as usual.
- Logging stays unchanged: what starts it opens and connects stdout and stderr outside (see log in aos-spec/proc).
- To send a request from outside, X must be visible there.

## The record is at X/ns/list.json

- Store the merged list as one JSON object, without the entries a `hide` beat. Keep place names and `home/<rest>` unchanged; do not replace them with paths.
- Rewrite it at each start. Read it to see which list the proc got.
- `X/ns/` holds `list.json` and `tmp/`.
