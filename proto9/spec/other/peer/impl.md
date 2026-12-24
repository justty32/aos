This file is the implementation file of the peer spec: git as the hub, the schedule, where the program and its files are, the settings and their numbers.

# peer: implementation

← [peer](readme.md)

Nothing in this file is required by the spec: another implementation may use another store, another schedule, and other numbers. The program is `proto9/tool/peer`; the install puts it in `$AOS_HOME/lib/peer/`, and a port runs that copy.

## The hub

The hub is a private git repo named `aos-hub`, branch `main`. A port pushes with the key the user's own git pushes use. Fetch is `git fetch`; a push refused because the hub changed is followed by `git fetch`, `git rebase`, and another push, three times in all.

`N/peer/repo/` is the port's working copy. It is a cache: every `sync` first makes it equal to the hub's branch and throws away what was not pushed. What must survive is in `N/peer/state.json` and in the stubs.

## Port

The port's agent is named `peer-<M>` under the root's top kernel unless the setup is told another kernel or name; `root` in `conf.json` is still the tree's root. Any agent serves: the program needs only its say, its `mail send`, and its timer. `N` is the address `<folder of ports>/<M>`, a link to that agent's endpoint; the folder of ports is beside the tree, outside `$AOS_HOME`.

Our port's agent is an eca: a Claude Code CLI on a small model, a new conversation each round, with its mail tools and a shell. `aos-peer-setup` sets a port up from the files in
`$AOS_HOME/lib/peer/eca-peer`: it puts the agent's source together in `<folder of ports>/.src/eca-peer-<M>`, starts the agent, and makes the link, `N/peer`, and the
timer. In the source, `.exec` is a small program with a mapping in `meta.json`, and each tool and hook is a small program: all run the install's file through `$AOS_HOME` ("Links into the install" in aos-spec/proc/portable). The source holds no link. `aos-peer-setup` writes nothing into `$AOS_HOME`, and nothing it makes points into a repo. An old link in the source or in `N/peer` is made a small program again when it runs again.

- The shell runs six lines and nothing else: `<aos> exec N/peer` followed by `status`, `ls`, `sync`, `go`, `hold`, or `hold <words>`. Each is one allow rule of the CLI, written on the
  agent's llm line. `<aos>` is the full path of the install's `aos`; the message before a ship writes its lines the same way.
- This makes the port's agent the caller "whose shell runs nothing but this program" in the details of hold. The wall is the CLI's own permission check: it was tried with Claude Code 2.1.351
  and is tried again when the CLI changes.
- When the model cannot be called, loading and unloading go on: the message stays with the agent and the ship sails.

`N/peer/` holds:

| File | What it is |
|---|---|
| `.exec`, `meta.json` | A small program that runs `$AOS_HOME/lib/peer/peer` for this folder, and the mapping of `.exec` to it; no link |
| `conf.json` | The settings below; written by whoever sets the port up, and by `expose add` and `expose rm` |
| `state.json` | What one `sync` leaves for the next: the bundle number, settled letters of bundles still in the hub, failures in a row, what is kept for the port's agent |
| `hold.json` | The hold and when the first hold of the chain was placed |
| `lock`, `phase` | The lock of a `sync` (flock) and whether it is waiting or loading |
| `log` | One line a thing worth knowing; renamed to `log.1` at 1 MiB |
| `repo/` | The working copy |

## Settings

`conf.json` is one JSON object.

| Key | What it is | Default |
|---|---|---|
| `self` | This machine's name | required |
| `addr` | The port's address, an absolute path; its last part is M's name | required |
| `root` | This machine's root, an absolute path | required |
| `repo` | The hub: a git URL or path | required |
| `branch` | The hub's branch | `main` |
| `window` | The endpoint reports are mailed to | none |
| `wait` | Seconds between the message and loading, in a `sync` run by a timer | 120 |
| `hold_max` | The limit of a hold, in seconds | 86400 |
| `tell_after` | Failures in a row before the port's agent is told | 3 |
| `stuck_after` | Seconds a letter may stay not settled before the port's agent is told | 21600 |
| `expose` | The agents this port shows: a list of agent roots, absolute paths `<root>/kernel/procs/<name>[/kernel/procs/<name>...]` | none |

`aos-peer-setup` writes an empty `expose` and prints how to add to it. Edit the file, or use `aos exec N/peer expose add <agent root>`, `expose rm`, `expose ls`; the allow rules of the port's agent do not have these. The ports that share a list are those in the folder of ports whose `conf.json` has the same `self`, `root`, `repo` (the same text), and `branch`. A change counts from the next `sync`. Names already published stay in the history of the hub's git repo.

## sync

The schedule is a timer of the port's agent, named `peer-clock`, every half hour:

```
N agent timer add --name peer-clock --every 30m -t 600 -- $AOS_HOME/bin/aos exec N/peer sync
```

To change the interval, remove the timer and add it again. One bundle holds at most 500 letters or 16 MiB; a bundle over 64 MiB is not read.

## Addresses

The program works an address out by the rule in details (`kernel/procs` between the names). It does not read a mount, so a proc taken in from outside the root has no address.

## Stubs

The delivery program in a stub is a small program that runs the install's own (`mail-exec`) for the folder `agent/mail`, with `meta.json` mapping `.exec` to it; the install's `aos_mt.place_stub` writes both, as for the mailbox of an agent. The next sync makes them right again if they differ: an old link becomes the small program, and one for an install that has moved is rewritten. Taking a stub away removes both files. To put a letter into a mailbox and learn whether it surely went in, the program calls the install's `mailput.put_to` and checks letters with `mailspool.check_letter`, both found through `$AOS_HOME/lib/base/aos_path.py`. These belong to the install, not to a spec: a new version of aos may require changes here.
