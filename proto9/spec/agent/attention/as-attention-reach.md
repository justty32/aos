This file covers how other agents reach the user node: finding it, a door per asker, and the two tools; a part of the "as-attention" branch.

# attention: reaching the user node

← [attention](readme.md)

The calls: see [main.md](main.md). Carrying attention, stop and start: see [as-attention.md](as-attention.md). Below, U is the node that carries attention.

## Finding the user node

Other agents reach the user node through the env name `AOS_USER_KERNEL`: the root of the whole user node (not of the extension), or a door to it. The call is written `aos req "$AOS_USER_KERNEL" attention ask --from "$AOS_AGENT_SELF" ...`, never a fixed path.

- The kernel that starts a proc gives the name, from `kernel/user.json`: see aos-spec/proc/kernel/user. `kernel exec --env AOS_USER_KERNEL=...` gives it too.
- Which wins: the file's entry for that proc id, then `--env`, then the file's `node`, then what the kernel itself inherited.
- An agent with none of these: its tools take the nearest `kernel/procs/user` above it.
- `X agent status` has a line `user-node <path> (AOS_USER_KERNEL)` or `user-node <path> (nearest kernel/procs/user)`. No line when there is none or it is X itself.

## A door per asker

A door is a socket of U's for one asker: it takes only the asking calls, and everything through it is that asker's. The asker's own root, R, is fixed when the door is made.

- The folder is `U/attention/door/<name>/`, its socket `.sock` inside. The record of the doors is `U/attention/doors.json`, `{name: {"from": R, "made": time}}`; the sockets are made from it.
- `U attention door add --from R [--name N]` makes one and prints its path on the last line. R is an absolute path on one line. N is 1 to 64 of letters, digits, `_`, `.`, `-`, not starting with `.` or `-`; without it, the name is R's last part and a short digest of R.
- The same name and R again is the same door. The same name with another R makes it ask as the new R, and says so: the asker was moved. The items of the old R are no longer reached through it.
- `door ls` prints name, R and path, tab-separated. `door rm <name>` closes the socket and removes the folder (one holding anything else is left, and the line says so); the items stay. An unknown name exits 1.
- A link where the folder should be is refused (exit 1) and never followed. `door` is a call of U itself, not of a door.

### Through a door

- Only `ask`, `notify`, `check`, `listen`, `status`, `rm` and `help`, with or without the leading word `attention`. `help` lists only these. Anything else exits 2 with one line saying what the door takes, and nothing is done; the log records it at most once a minute per door and word.
- `--from` may be left out and is then R. It may be R or a path below R; anything else exits 2 and nothing is queued or counted. The account is always R: an item from below R has R as its origin, and `--origin` may only be R. The item records the door's name.
- The letter about an item goes to its `--from`; when a link on the way there leads out of R, to R itself. Below the root of a proc shut in, the mail follows no link that leads out of it.
- An option's `key` is one line of at most 200 characters.
- `detail` is taken as it is written: whether the file is there is not looked at or said.
- One call waits at most an hour for an answer (`listen -t`, `ask -t`): listen again.
- `listen` and `rm` reach only items whose `--from` is R or below. Any other id gets the same output and exit code as an id that does not exist.
- `status` shows R's numbers, leaves out the line about parked rounds (it names other people's), and adds `this door asks as R`.
- A request larger than the limit exits 2 (sizes and times: [impl.md](impl.md)). A caller that is slow to send or to read, or whose mailbox hangs when an expiry letter goes out, holds up only its own door.
- A removed door is gone: a call to its path fails as to any proc that is not running. A door made again under the same name is a new folder: an asker shut in with the old one must be started again.

### Stop, start and shut-in askers

A stop and `ext rm` remove only the sockets; a start and `ext add` make them again from the record. The folder is never deleted and made again, so what binds it stays bound.

A namespace list (aos-spec/proc/ns) gives the asker the door and nothing else of U: `U/attention/door/<name>` in `ro`. The asker's `AOS_USER_KERNEL` may be the door's path. The door must be made before the asker starts, since a listed path must exist.

### What is not promised

- A user node inside the asker's own box is the asker's: its code can edit the node's files, restart it, and forge a letter. Run the node outside the box.
- A letter's `from` is the sender's own word. An asker who needs to be certain listens through the door.
- None of this holds against code that is not shut in.
- The user's own `answer` or `drop` waits for the asker's mailbox (up to about 20 seconds when it hangs), and the queue with it.

## Tools

Agents with no shell use two tools, `user_ask` and `user_notify`. Their arguments are the flags of `ask` and `notify` (`kind`, `level`, `by`, `topic`, `replace`), `item` (the item), and `check` (judge only). The tool finds the user node by `AOS_USER_KERNEL`, and without it by the nearest `kernel/procs/user` above the agent; `--from` is always the agent itself.

A tool prints what the call printed. Its exit code is the call's, with one change: where `ask` exits 3 (taken), the tool exits 0, because an agent shows every non-zero exit of a tool to its model as a failure. So 0 from `user_ask` says taken, not answered: the answer comes later, as a letter. Every other exit code passes unchanged and is the tool's failure, with the same lines.
