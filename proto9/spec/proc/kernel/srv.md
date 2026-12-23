This file covers the "srv" branch of the kernel spec: a proc is given a role, and while it runs the link of that role leads to it; details are at the end.

# kernel: srv

← [kernel](readme.md)

proc id, instance, state, `start`, `rename`, added procs: see main. Fixed links: see "Fixed links are in X/kernel/srv" in main. X is the kernel's endpoint. T is the top root above X: go up from X while the path is exactly `Y/kernel/procs/<id>`, taking `Y`.

## srv

`srv <proc id> <role>`: the proc under X serves `<role>`. `srv --rm <proc id>`: it no longer does. On success, return exit code 0 with empty stdout.

While a proc with a role runs, `T/kernel/srv/<role>` is a relative link to its instance. While it is not running, the link is not there, whatever ended the run. Its kernel makes and removes the link; a call on a running proc takes effect at once.

The role is kept on the registry list, and `ls -j` shows it as `"srv"`.

Only one proc in the tree holds a role.

## Details

### srv

The role:

- It stays through stops, restarts of the kernel, and `rename`; the next start links the new path. `exec --like` does not copy it.
- Which names are accepted is up to the implementation.
- Giving a proc the role it already has checks the link again, and fails if a running proc has none. Giving it another one removes the old link first.
- A link that something else takes away (someone's `rm`) is not put back by itself while the proc runs. It comes back when the role is given again, or at the next start of the proc or of its kernel.

Refused, with a non-zero exit code, a reason in English on stdout, and nothing changed:

- There is no proc `<proc id>`, or it is an added one.
- The registry list is switched off (the branch [registry.md](registry.md)): the role would be forgotten.
- `<role>` is not an accepted name.
- Another proc in the tree holds the role, running or not; the reason names it. A `staging` entry may repeat a role, so that a proc can be moved.
- Something is at `T/kernel/srv/<role>` that is neither a link to this proc nor a link leading to no folder.
- The folder of links cannot be written.
- With `--rm`: the proc has no role.

A start is never refused because of a link, nor is the end of a run. When the kernel cannot make or remove it, it says so in its log; a change that failed is tried again. A link already leading to the proc is kept, one leading to no folder is replaced, and anything else there is left as it is.

`rename` and `rm --kill` leave no link behind: they are refused while the link of that proc cannot be removed.

When the service is gone:

- A kernel that starts puts up or takes away the links of its own procs, before it wakes any.
- When a proc dies while its kernel is not running (both were killed), the top kernel removes the link within a few seconds.
- Left over: when no top kernel runs, nothing removes such a link; the top kernel does when it starts again.

For callers:

- A request to a link that is not there fails as to any endpoint that is not there.
- A letter `--to` the link of a service that is down is refused, not kept; write to the real path to leave one.
- A box list that names the link's `.sock` finds nothing while the service is down.

Every kernel of a tree uses the links of T alone, so a service keeps its address when it moves to another kernel. A root elsewhere, even one inside an instance, is its own top.
