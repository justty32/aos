This file is the first half of main of the kernel spec: accepting requests (including its own list), exec and kill (including target exits right after start, `AOS_KERNEL`, only absolute paths), common rules, add, rm, ls, procs, and where instances live.

# kernel: main

← [kernel](readme.md)

proc, what starts it, target, state: see aos-spec/proc. Request, endpoint, exit code, end frame, `.sock`, `.in`/`.out`: see aos-spec/base/req. The base operation exec, "Order of words", "Common exit codes", `help`: see aos-spec/base. The kernel is what starts it, in the sense of aos-spec/proc. Below, X is the kernel's endpoint.

## Accepting requests

### Where it accepts requests

The kernel's domain name is `kernel`. It is called at X with words that start with `kernel`: `X kernel <subcommand>` (see "Order of words" in aos-spec/base, and "Each domain says where it accepts requests" in aos-spec/base/req).

The kernel keeps its things under `X/kernel/`. A call through that path is the same call as at X, written another way:

- Under `X/kernel/`, only `X/kernel/.sock` is opened; subcommands do not open their own sock. It takes the same subcommands, without the word `kernel`. It is one more place X takes requests, not another endpoint. When X's list names `kernel`, `X/kernel` is X's kernel aspect folder (see "Two spellings of one call" in aos-spec/base/ext).
- Specs and examples write the words: `X kernel kill <proc id>`, not `X/kernel kill <proc id>`. Forms like `X/kernel/kill <proc id>` are not accepted at all.

### Its own list

A running kernel is a proc like any object, and has the list in the instance like any object (see "The list in the instance" in aos-spec/base/ext). The top kernel and a kernel under a kernel alike.

- What X's level carries is `kernel`: registered in `X/meta.json` once `X/kernel/.sock` is open. On the first start `"ext"` and `"ext-original"` are both `["kernel"]`.
- So `X/kernel` is X's kernel aspect folder (see "What an aspect folder is" in aos-spec/base/ext).
- `X ext ls` prints `kernel`. `ext add` cannot take on anything else, and `ext rm kernel` cannot take it off: exit code 1, nothing done.

### Success and failure

The exit code indicates success or failure. Running (exec), `.sock`, and `.in`/`.out` all work the same way (see "Exit codes and frames" in aos-spec/base/req).

On failure, stdout explains the reason in English, in any number of lines.

## exec and kill

### exec

`exec <target>`: start a proc. `<target>` is not limited to unix paths.

- Exit code 0 means the start succeeded. The last line of stdout must be the proc id, used later to find this proc.
- The reply must finish within one second, measured from when the caller starts writing.
- To start it, the kernel performs one exec on `<target>` (see "exec" in aos-spec/base) with no argv and one extra env variable, `AOS_PROC_SELF`, whose value is this proc's endpoint. The target opens `.sock` there, writes `state`, and so on, and becomes a runtime instance.

Thus `kernel exec` is one request to the kernel, plus one exec on the kernel's side.

### target exits right after start

When the target exits right after start (before `exec` answers), `exec` fails:

- Return a non-zero exit code and explain in English on stdout that it exited right after start, including the exit status or signal.
- It does not count as started: no proc id is given, and it is not listed in `ls`.

### AOS_KERNEL

On exec, env gets one extra variable, `AOS_KERNEL`, whose value is this kernel's endpoint (an absolute path). A proc uses it to find the kernel that manages it, for example to start another proc.

### Only absolute paths when target is a unix path

When the `<target>` of `exec` or `add` is a unix path, only absolute paths are accepted, recognized per "How absolute paths are recognized" in aos-spec/proc.

- For a relative unix path, return a non-zero exit code and explain in English on stdout, reminding the caller to use an absolute path (for example `$(realpath x)`).
- Each kernel decides whether to accept a target that is not a unix path (for example `xxx://…`).

### kill

`kill <proc id>`: kill a proc under this kernel. Exit code 0 means success; on success, stdout is empty; failure follows "Success and failure".

### kill --if-since

`kill --if-since <since> <proc id>` kills a running exec proc only if its recorded `since` equals the given value. Check and act under the same hold so no other call can change the entry between them.

If either condition fails, change nothing and return exit code 1 under "Success and failure". Explain the refusal on stdout; if `since` is absent or different, say that it differs.

The condition uses `since` rather than `pid` because the operating system reuses process ids.

### kill lets it stop itself first

`kill <proc id>` first lets the proc stop itself, giving it at most 5 seconds to answer its pending calls (see "Answer pending calls before stopping" in aos-spec/proc). Kill it by force only if it has not ended after 5 seconds.

## Common rules

### Arguments may be added

Every kernel subcommand may take extra arguments and modifiers of its own, for example `kill --xxx <proc id> yyy`.

### Commands do not print to stderr

The kernel's commands never print anything to stderr.

### Unknown subcommands

If the subcommand after `X kernel` is unknown or missing, return exit code 2 and do nothing. stdout says in English what `kernel` accepts, or says to call `help`. This follows "Unknown calls" in aos-spec/proc.

## add, rm, ls, procs

### add and rm

`add <target>`: take an object that meets the proc interface under management. The last line of stdout is its proc id.

`<target>` must accept requests: it has `.sock`, or `.in` and `.out` (see "Two ways to send a request" in aos-spec/base/req). A `<target>` through a stand-in folder is added by its real path ("Store real paths only" in aos-spec/base).

`rm <proc id>`: take that proc out of management and do nothing else. To kill it as well, use `rm --kill <proc id>`.

### ls

`ls`: list the procs under this kernel, one proc id per line.

### procs

`procs <proc id> <argv...>`: the same as sending the request `<argv...>` with that proc's runtime instance as the endpoint. The kernel passes the request on to that proc's sock.

- The exit code is the one that proc replies with.
- If the kernel cannot find the proc, return exit code 127 and explain in English on stdout. This is the case this spec names as an exception to "Common exit codes" in aos-spec/base, where 127 is otherwise given only on the caller's side: here the kernel is the side that could not deliver the request.

## Where instances live

### Instances are in X/kernel/procs

With X as the endpoint, `X/kernel/procs/<proc id>` is that proc's runtime instance: send requests to it and read its files directly.

### An added instance is a link

For an added proc, the instance actually lives where the kernel decides, and `X/kernel/procs/<proc id>` links to it. Thus `rm` removes only this link; the instance is not affected.

The link is a symbolic link, or what the system offers in its place: on Windows a junction also counts, since a symbolic link there needs a privilege.

### An exec-started instance lives here

For a proc started by exec, `X/kernel/procs/<proc id>` is its runtime instance; it is not stored elsewhere and linked. The kernel sets `AOS_PROC_SELF` to point to this instance.

### rm does not delete exec-started procs

For a proc started by exec, `rm` without `--kill` is always refused. Return a non-zero exit code and explain in English on stdout that it was started by exec, its instance is right here, and `rm --kill <proc id>` deletes it.

An added proc follows "add and rm" and "An added instance is a link": only the link is removed; the instance is not affected.

## Fixed links are in X/kernel/srv

`X/kernel/srv` is an optional folder of symbolic links, one for each proc under X that many others call; the link's name is the role (`X/kernel/srv/eca-kernel`). A name there is not a proc id. The link of a proc's role is the kernel's: branch [srv.md](srv.md).
