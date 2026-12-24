This file covers the "srv" branch of the kernel spec: a proc is given a role, and while it runs the link of that role leads to it; a sub-tree may have its own, and a caller finds the nearest; details are at the end.

# kernel: srv

← [kernel](readme.md)

proc id, instance, state, `start`, `rename`, added procs: see main. Fixed links: see "Fixed links are in X/kernel/srv" in main. X is the kernel's endpoint. T is the top root above X: go up from X while the path is exactly `Y/kernel/procs/<id>`, taking `Y`.

## srv

`srv [--under <kernel>] <proc id> <role>`: the proc under X serves `<role>`. `srv --rm <proc id>`: it no longer does. On success, return exit code 0 with empty stdout.

S is the kernel whose tree it serves: `<kernel>`, which is X or a kernel above it, up to T. Without `--under`, S is T.

While a proc with a role runs, `S/kernel/srv/<role>` is a relative link to its instance. While it is not running, the link is not there, whatever ended the run. Its kernel makes and removes the link; a call on a running proc takes effect at once.

The role is kept on the registry list, and `ls -j` shows it as `"srv"`; when S is not T, also S as `"srv_under"`.

`<role>` is any name of 1 to 64 ASCII letters, digits, `_`, `-` and `.`, not starting with `-` or `.`.

For one S, only one proc holds a role. The same role under another S is another service.

## The nearest holder

`Y/kernel/srv/<role>` as the target of a request or a letter means the role as seen from the kernel Y: the one Y has, else the one of the kernel above Y, and so on up to T. A holder for Y hides those above it, as a local name hides an outer one.

- A caller that wants the nearest one names the kernel it runs under. `T/kernel/srv/<role>` names T's own: nothing is above it.
- A holder that is not running still hides those above: the request fails as to a stopped service. It never goes to another service in its place.

## Details

### srv

The role:

- It stays through stops, restarts of the kernel, and `rename`; the next start links the new path. `exec --like` does not copy it.
- Giving a proc the role it already has, for the same S, checks the link again, and fails if a running proc has none. Giving it another role or another S takes the old one away. Without `--under`, S is T, also for a proc that served another S.
- S is kept as its distance above X, so a sub-tree that is moved or renamed whole keeps its own roles. When nothing is at that distance (the sub-tree is its own top now), there is no link, and the log says so.
- A link that something else takes away (someone's `rm`) is not put back by itself while the proc runs. It comes back when the role is given again, or at the next start of the proc or of its kernel.

Refused, with a non-zero exit code, a reason in English on stdout, and nothing changed:

- There is no proc `<proc id>`, or it is an added one.
- The registry list is switched off (the branch [registry.md](registry.md)): the role would be forgotten.
- `<role>` is not of the form above, or `<kernel>` is not X or a kernel above it.
- Another proc holds the role for the same S, running or not; the reason names it. A `staging` entry may repeat a role, so that a proc can be moved.
- Something is at `S/kernel/srv/<role>` that is neither a link to this proc nor a link leading to no folder.
- The folder of links cannot be written. A kernel shut in cannot write to a T outside; the reason gives the call with `--under` X.
- With `--rm`: the proc has no role.

A start is never refused because of a link, nor is the end of a run. When the kernel cannot make or remove it, it says so in its log; a change that failed is tried again. A link already leading to the proc is kept, one leading to no folder is replaced, and anything else there is left as it is.

`rename` and `rm --kill` leave no link behind: they are refused while the link of that proc cannot be removed.

When the service is gone:

- A kernel that starts puts up or takes away the links of its own procs, before it wakes any. It also takes away a mark (below) that leads to one of its procs that does not hold that role.
- When a proc dies while its kernel is not running (both were killed), the top kernel removes the link within a few seconds.
- Left over: when no top kernel runs, nothing removes such a link; the top kernel does when it starts again. A link in the folder of an S below T is removed only when the kernel of that proc starts again.

The mark, for an S below T only:

- `S/kernel/srv/.<role>` is a relative link to the holder, there from the giving of the role until it is taken away or the proc is removed, running or not. It is how a caller sees a holder that is not running.
- Giving: the mark, the registry list, then the link. Taking away, also when another role is given: the link, the registry list, then the mark. Stopped half-way, a request fails; it does not go to a kernel above.
- A mark that leads to no folder still counts, until the kernel of that proc starts.

The lookup, for a target that is exactly `Y/kernel/srv/<role>` as written (made absolute, no link resolved):

- At each kernel from Y up, stop when anything is at `kernel/srv/<role>` or `kernel/srv/.<role>`; the target is `kernel/srv/<role>` there. None up to T: it fails as to any endpoint that is not there.
- "Above" is as for T, so it never leaves the tree of Y.
- A link made by hand counts, and leaves no mark.
- The caller's side does it (`aos req`, `aos call`, `aos help`, sending a letter, programs that send requests the same way). Who opens a `.sock` below the link itself gets that link only.
- A caller shut in sees what its list shows. A list should show one level of a role: when it shows two and the nearer one is stopped, the mark may be out of sight.

For callers:

- A request to a link that is not there fails as to any endpoint that is not there.
- A letter `--to` the link of a service that is down is refused, not kept; write to the real path to leave one.
- A box list that names the link's `.sock` finds nothing while the service is down.

A service for T keeps its address when it moves to another kernel. A root elsewhere, even one inside an instance, is its own top.
