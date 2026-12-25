This file lists the five open questions of 12-24 with their answers as branches, the three whole ways, and what we would not do.

# Branches

"Recommended" is fable's word; the choice is his. "On" = the steps an answer switches on ([steps.md](steps.md), [steps-lua.md](steps-lua.md)). An answer that closes something says so; the others can be changed later. **[C]** = corrected after the probe or the code check. Numbers: [measured.md](measured.md).

## Q1. What is the first step?

| Answer | You get | Cost | On |
|---|---|---|---|
| One tiny object, three backings. *Recommended* | the wish in small, proven by one check | about 330 lines beside aos, aos unchanged | T1-T3 |
| **[C]** Lua now, today's agents as functions (his 496) | `llm()` and `agent()` in a Lua script, then in a running world | about 200 lines for the script, 400-500 more for the world (inferred); LuaJIT on both machines | L0, L1, L2 |
| Fast client (12-24's choice) | 17 ms down to 0.34 (C, a build step) or 4.8 (Python) | nobody will feel it: a round costs aos 64-190 ms beside a model's seconds; tests are 80% waiting | none |
| Describe one domain in a file | arguments a machine can read | a scheme fixed in advance; each generated tool costs prompt every turn | none |
| Move one subsystem now | memory: about 250-370 MB of 1423 | **[C]** folding the timer into the agent loses a wall and breaks a timer rule; starting it only when needed does not | P1 |
| Nothing now | nothing spent; the two worlds can coexist today anyway | the memory stays | none |

The rows do not exclude each other. P1 stands alone. The Lua row does not need the first row ([steps-lua.md](steps-lua.md)).

## Q2. Where is the truth?

| Answer | You get | Cost | On |
|---|---|---|---|
| Files for what must survive. *Recommended* | restart; true `cat`; a dead host loses nothing answered | 0.01 ms a write | all |
| Each object declares it | freedom per object | a format fixed in advance. "What need not survive has no file" gives the same without one | L1 |
| The heap; files are drawn | no file layout to design; any view | a dead host loses all since the last drawing; plain `cat` goes blind, which forces Q4; no speed gain. Closes his reasons 1 and 3 (744) for those objects | way C |

**[C]** The proc spec already asks for one real file in each case: "`X/state` is a readable file." The heap answer needs that sentence changed, or a mount under every such object.

## Q3. Where may Lua come in?

| Answer | You get | Cost | On |
|---|---|---|---|
| Nowhere yet. *Recommended* | no new dependency | the from-zero world stays untried | way A |
| A fenced language for hooks and rules | small rules in-process under caps | a C host and a compile step; stops loops and memory eaters, not one long C call; no user today | none |
| A world beside (his 496) | `llm()`, `agent()` in a running place; about 1.3 MB; no old module touched | LuaJIT on both machines; sockets and JSON by hand; a second language to keep; no code rules for Lua yet | L0-L4 |
| The new base, rewrite accepted | one world | the 300 modules, reasons 1 and 3; no number asks for it | way C |

**[C]** The third row is cheaper to try than the design said. L0 is a plain script, no proc, no host. If he drops it, one folder goes.

## Q4. What may the mount do?

| Answer | You get | Cost |
|---|---|---|
| Show only. *Recommended* | with truth on disk plain `cat` already sees values | none |
| Commands written into `ctl` | `echo inc >ctl` from any shell | no output and no exit code comes back; the base spec: "If exec cannot run, it fails; it does not turn into writing to that object" |
| Full read-write | an editor's save becomes `set --if-version` | the mount becomes a write path, and he enters the live tree through it daily |

**[C]** `ctl` as a file name belongs to the proc spec ("Other domains add nothing of their own to them"). A `ctl` that takes `inc` would need another place, for example under the domain's folder.

## Q5. When a person and a live object change the same value?

| Answer | You get | Cost |
|---|---|---|
| One writer per value; others ask. *Recommended* | nothing lost, nobody locks | no editor on object-written values; about 5 retries a round on a busy value |
| Both write, a stale write is refused | editors keep working | about 180 of 200 edits went to a side file; done well it needs the read-write mount |
| Last writer wins | simplest; right where only people write | on object-written values 200 of 200 edits, or about 380 of 475 object changes, lost in silence. Closes trust in `cat` |

**[C]** The claim spec has words for this already: a variable's `write_mode` is `owner` (the default), `compare` or `merge`, and "One variable has one mode." Row 1 is `owner`, row 2 is `compare`, row 3 is none of them. `inc` fits `owner`. `set --if-version` works like `compare`. A value that takes both needs one sentence more ([checks.md](checks.md)).

## Whole ways

- **A. Python in place.** The tiny object, files as truth, no Lua, mount shows only, one writer. End: today's aos, the contract checked, a host for a few trusted small objects, the timer cheaper. No crowd of small objects exists today, so the host may stay unused.
- **B. A Lua world beside.** As A, with "a world beside" in Q3. End: two worlds with the request as border; ordered programs over agents live in W, perhaps light agents too. If it fails, one folder is deleted.
- **C. Lua as the base.** The heap, the new base, a read-write mount, stale writes refused. End: the from-zero system of 744, its folders drawn by the mount. Sensible once reasons 1 and 3 have faded. B is its first third, and A closes nothing, so C needs no decision now.

Fable recommends A. B is not wrong, it is unforced: choose it for the reason of 744, not for a number.

The lead's order, smaller than fable's: T1, then L0, then stop and let him use both. T1 shows his sentence (code or folder, the caller need not know) and L0 gives something usable today. T2, T3 and L1 wait, because the host has no user yet (H5 in [checks.md](checks.md)). This order keeps A and B both open.

**[C]** B can start without A. The Python host (T3) is no part of B. What B does take from A is the check of T1, which L1 can carry itself.

## What we would not do

- A fast client as the first step: nobody would feel it.
- A description file as master or as the wire: it fixes things in advance.
- Heap snapshots or a journal: a write costs 0.01 ms.
- A fenced hook language now: a build step, no user, and the fence leaks.
- Untrusted code in a host: neither language fences it.
- A heap shared by the two languages: it saves 0.03 ms.
- **[C]** Folding the timer into the agent as it was probed: it leaves a target running after `kill -9`.
- aos-C: out of scope, he does it himself.
