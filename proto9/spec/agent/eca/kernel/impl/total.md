This file is the "total" branch of the standard eca kernel's implementation file: an optional limit on the memory all ecas of one eca kernel use together, off unless `limits.json` has it; where it holds, changing it, who is killed, how it is told, and when it cannot be set; details are at the end.

# kernel: the limit on all ecas together

← [implementation](readme.md)

Nothing here is required by the spec. The limit of each CLI, `"then": "kill"`, telling the agent: see the branch [mem.md](mem.md). `limits.json`, `limit set`: see [main.md](main.md) in this folder and aos-spec/impl/std/limit. Below, K is the endpoint of the eca kernel, and X the agent's endpoint in `AOS_AGENT_SELF`.

## The limit on all ecas together

Without it, which is the default, only the limit of each CLI holds, and all of them together may use more than the computer has. One more limit in `limits.json` sets it:

```
{"cost": "mem", "who": "all", "per": "now", "max": "40G", "then": "kill"}
```

- `"max"` is as in a limit on each CLI: a size, a number of bytes, or `null`: no limit. `"cli"` and `"how"` do not go with it: it counts every CLI K gave a slot. Of several, the smallest holds.
- It is a limit of the system on the CLIs and everything they start, with no swap. The limit of each CLI holds beside it; the first one reached counts.
- It never makes a caller wait and never refuses one.
- It holds for one eca kernel. Those of another K on the same computer, and CLIs without an eca kernel, are neither counted nor killed.

## Where it holds

While it is set, the scope of each CLI is made in a slice of K's own, under `aos-eca.slice`: `aos-eca-<first 10 hex digits of the sha1 of K's real path>.slice`. K gives that slice `MemoryMax=<bytes>` and `MemorySwapMax=0`; `aos-eca.slice` itself, which every eca kernel of the account shares, never gets a limit.

These CLIs stay outside of it, and are not counted:

- One started before the limit was set, such as an open screen's: a scope cannot change its slice. It comes under the limit when its CLI is next started.
- One that has no scope (see [mem.md](mem.md)): under a cap around more than its agent, in a box, or a Windows program. X's log says so, once for each reason.

An agent whose own list (aos-spec/proc/ns) has a `mem` smaller than the CLI's limit is counted: while this limit is set, its CLI leaves that cap for a scope of its own, with that `mem` and `cpu`.

## Changing it

| Change | Counts |
|---|---|
| Set where none was | For each CLI started from then on |
| Another `"max"` | At once, for every CLI under it, running or not |
| `null`, or the limit taken out of the file | At once: nothing holds them together any more |

- With `limit set`, at once is before its answer; after a change to the file by hand, at the next `take` or `queue`, at most 10 seconds later.
- Set below what is used now, the system kills the biggest programs at once until the rest fits.
- A table that is broken changes nothing here.
- When K stops, the limit stays on the CLIs that run on. When K starts, it makes the slice agree with the file again. K takes the limit off its slice when it stops and nothing runs there.

## Who is killed

When all together reach the limit, the system kills the biggest single program among all of them, whichever eca started it; the others go on. So an eca can lose a program, or its CLI, while within its own limit.

It is told as a kill of the CLI's own limit is, with the same counts and times (see "Telling the agent" in [mem.md](mem.md)), but the words name this limit and say that the agent's own was not what was reached. When the CLI itself is killed, the reason of the failed round is: `killed for memory: all ecas together reached their limit of 40G (not claude's own limit); claude was the biggest program`.

## Seeing it

The first line of `eca-kernel queue` has one more part, only while it is set: `all ecas mem <bytes now>/<max bytes>`. After it comes `, <n> outside` when n held slots run outside it, or `, not in force` when it could not be set.

## When it cannot be set

The CLIs start all the same, each with its own limit, as they would without this one. K's log says why, once for each reason, and the answer of `limit set` has the same line. K tries again once a minute, and at the next change.

## Details

### The limit on all ecas together

- Why the system and not K: K could only look every few seconds, and a runaway program takes gigabytes in one.
- Why a slice of K's own: `aos-eca.slice` holds the CLIs of every eca kernel of the account, also those of trees made for a test. A limit there would let one tree kill the programs of another.
- Why only while it is set: the slices beside each other share the cpu evenly, so a slice for each K always would give one CLI of a small tree as much as all of a big one.
- `<bytes now>` is what the system counts against the limit: `memory.current` of the slice, with file cache it can take back. So it differs a little from the sum of the lines below it.

### Changing it

For example, with the limit as the first in the file:

```
K eca-kernel limit set 1 48G
K eca-kernel limit set 1 null
```
