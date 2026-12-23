Fable's independent first draft (stage 2) on whether fixed addresses by link or mount have legs: yes for the few things many callers name, by link; a mount only for his browsing and inside boxes; no as a second address for every agent.

# draft-fable

← [README](README.md)｜facts: [pack](pack.md). P=`proto9`. [NV] = I did not verify. Nothing run.

## Q1. The idea, and which pains it cures

A fixed address is a name that says what a thing is for, kept apart from where the thing sits. Callers store the name; one small record (a link or a mount) says where it leads today. "N stores name one place" becomes "N stores name one name, one record names the place". That was this morning's cost: 0.76 s to move, 26 agents to change (pack a).

| Pain | Does it help |
|---|---|
| Moving things | Yes, for what many name: a move is one repoint. Not for callers already connected or waiting (ended 75), cwd holders, boxed procs (restart). Nothing for procs nobody gave a role. |
| Long paths | Little. `<root>/kernel/srv/x` still starts at the root. His §705 `root/aaa/bbb` is the flat mount view, computed, not kept by hand: short-addr-1217, ruled, not built. |
| Agents hard-coding places | Half. They still hard-code, but a better thing. Real paths leak back through `from` fields, `ls -l`, error text; `aos-refs` must keep watching. |
| A person finding things | `ls kernel/srv` answers "what is shared here". But `~/aos/mnt`, where he walks, does not show `srv` (pack a). |
| Scratch trees | Worse today: a fresh tree has no links, yet `spec-zh` now stops without one and `aos-top -q` prints a hint (tree-links README). |
| Two machines | Yes, the best case: the same role name under each root while layouts differ. Fits his 12-17 「一律從root開始算起」. |
| Windows | Open: junctions are absolute and folder-only, so "a link is relative" (`P/spec/proc/kernel/main-detail.md:82`) cannot hold there [NV]. |

Where I disagree. (1) "R1 stays: an address is a place" (planners' text) is no longer true: a `srv` address is a role. (2) The window's reading is wider than his words; he spoke of 「那個srv」. I answer both readings. (3) The pack's `who` row is true but concerns the caller's own name, which comes from its kernel (`P/lib/agent/agent.py:62`); calling a service through a link does not touch it.

## Q2. Link, mount, or both

| Who needs it | Link | Mount | Use |
|---|---|---|---|
| Programs, llm lines | all they need; sits in the tree through restart and version swap; atomic repoint | a bind for all needs root, FUSE needs a server; redone each boot; scanners meet a proc twice | link |
| His shell | `cd` works; `cd ..` and `ls ..` disagree | `~/aos/mnt`: flat, short, read-only, exists | mount, to look |
| Boxed procs | list must name the link; repoint needs a restart; dangles if the target is not bound | a bind at the role name costs nothing more (a box is already a namespace; `nsbwrap.py` can, the list format cannot); follows the folder through a `rename(2)` move, stays on the old one after a version swap (inferred from pack c) | bind, later |
| Other machine | text, read in the reader's tree: right for a role name | nothing crosses | link per tree; letters by port |

What breaks. Link: a fresh tree (none made); a target gone (dangles, nobody watches); Windows. Mount: every restart; a shell inside blocks unmount, so the 07:59 mount still runs the old version; the read-only view carries no mail. Upkeep: links need one checker (`aos-srv check`) and someone to run it; a mount needs a process kept alive.

So: links for calling, mounts for views; here I agree with the tree-links README.

## Q3. How far

- **Shared services only**: yes. It is the spec's own line, "each proc under X that many others call" (`P/spec/proc/kernel/main.md:139`).
- **Every agent a fixed address, by link**: no. A second tree kept by hand, two spellings per agent. The mount already computes that view; build short-addr-1217 instead.
- **Per-agent view by namespace**: not now. Only boxed procs have a namespace, none runs today, and §504 「namespace應該要晚一點了」. Letters carry paths between agents: a path meaning two things to sender and receiver breaks `from`, `to`, `who`. plan9 kept "global conventions" for the same reason. Safe use: role names only, inside a box.
- **Address = place**: given up for calling, kept for identity. Proposed rule: **call by role, sign by place**. `to` and llm lines may hold a role, kept as given (`P/spec/base/real.md:33`); `from` and `who` are always the real place.

This week: move one service for real behind its link on the live tree (say api-local), run `aos-refs` before and after, count what had to change. The tree-links README waits for this before the spec may say "can move". Then:
1. Fresh trees get their links (Q5 B), so scratch trees and the home machine do not start without them.
2. A dead link gets noticed: `aos-srv check` run by `aos-top -q` or the watchdog.
3. The mount half, for him: `srv` shown in `~/aos/mnt`; build short-addr-1217.

## Q4. Edge cases

- **Moved or died**: a stopped target still resolves; letters land, calls fail as without a link. A gone target dangles and nothing reports it until a caller fails.
- **Two trees**: links are relative inside each root, so each tree has its own. A machine-wide place (`~/aos/srv`, a mount for all) would serve one tree only.
- **In a box**: see Q2. Not a way out: a link to something not bound dangles [H, pack]. The danger runs the other way: whoever can write `kernel/srv` reroutes 27 agents' model calls with one `ln -sfn`. Boxes must see it read-only; unboxed agents share one account, so only rules stop them.
- **Watchdog, aos-top**: the watchdog goes by ids under a kernel, not affected. Every lister should walk `procs/` only, or a proc counts twice. aos-top compares slot waiters by real path, attention items by text (`P/lib/proc/top/aos-top:212-214`, read): mixed.
- **Ledgers, limits**: `who` is plain text and limits compare it literally (`P/lib/llm/kernel/llmkbase.py:61`, `llmklimit.py:102`, read). Harmless for `srv`; it splits callers the day agents get roles, unless "sign by place".
- **Mail**: sent to a role, answered `from` the real place: two spellings in one thread, and the model may store the real one. Below a receiver's root mail already refuses links (`P/lib/agent/mail/mailput.py:70-75`): keep that.
- **Home, Windows**: home links point into its own layout. Windows: Q1; swapping a junction is not atomic [U].

## Q5. Does it have legs

**Only this far.** Fixed addresses pay where many stores name one thing: shared services, later perhaps a few agents everyone writes to. There a link is enough: every caller that matters follows it, and it lives in the tree. As a general layer it does not pay: for every agent it doubles the spellings and the upkeep, and the short view he wants already exists as a computed mount. A kernel mount earns its place only inside boxes.

- **A. How far.** (a) services only; (b) also a few agents many write to (the windows, `chores`); (c) every agent. (b) needs "sign by place" built first; (c) is the mount's job. Recommend (a); (b) at the first real pain.
- **B. Who makes the links on a fresh tree.** (a) the keeper, by runbook: today; scratch trees have none. (b) a list read at boot (`aos-boot`, `scratch up`): no kernel change. (c) the service posts its own name when it starts, as plan9's `/srv`: a dead service has no name, but it needs kernel code and reverses "the kernel neither makes…" (`main-detail.md:83`). Recommend (b); (c) if he wants the plan9 meaning of the word.
- **C. What stores keep.** (a) call by role, sign by place; (b) everything real: a move costs N rewrites again; (c) everything as given: ledgers split. Recommend (a).
- **D. Boxes.** (a) keep "paths do not change", list the link; (b) let the list say "show A at B" for role names; (c) a private layout per agent. Recommend (a) now, (b) when the first boxed agent needs a service.
