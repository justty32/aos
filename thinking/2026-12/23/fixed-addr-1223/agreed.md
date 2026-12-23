What fable, astra and argon agree on in fixed-addr-1223: fixed addresses have legs only for the few things many callers look for, by link; the agreed rules, the repairs, and what nobody proved.

# Agreed

← [README](README.md)｜[forks](forks.md)｜for him, in Chinese: [給他看](給他看.md)

Merged by the host from draft-*.md and reply-*.md. P=`proto9`. "Read" = seen in the code, not run.

## The answer

**Only this far.** A fixed address pays when many stores name one thing and the callers want the job done, whoever does it. There a link is enough. As a layer over every agent it does not pay: two spellings per agent, a second tree to keep right, and the short view for a person already exists as `~/aos/mnt`.

| | Link | Mount |
|---|---|---|
| Good for | programs, llm lines, letters to a service | a person looking around (`~/aos/mnt`, computed, flat) |
| Survives restart, version swap | yes, it is a file in the tree | no, must be made again |
| Needs | someone to repoint it | root for a bind all shells see, or a running FUSE server |
| Two trees on one machine | each has its own | one place for all serves one tree |
| Windows | junctions, when needed | no bind there; only its own browsing mount |

**The one thing only a mount can do**: the same absolute path leading to different things for two programs (a bind per proc). Nobody needs that today.

## Rules they converge on

1. **Call by role, sign by place.** Llm lines and `--to` may hold `kernel/srv/<role>`. `from` and `who` stay the path the agent's kernel started it at, as today, never a role. All three say they differ here only in words. So "address = place" holds for identity; a role is where to ask now.
2. **Never read an old ledger through today's link.**
3. **A missing role fails at once**, naming the link and the command that makes it. Never fall back to another tree.
4. **`aos-boot` stays as it is.** The recipe that sets up the services sets the links (fork 2).
5. **Boxes**: "paths do not change" stays; a box lists the link and restarts after a repoint. A link is not a way out: an unbound target dangles. Fable withdrew "show A at B later".
6. **Who may write `kernel/srv`**: the tree's keeper only; boxes see it read-only. One `ln -sfn` there reroutes everybody's model calls. Agents outside boxes share one account, so for them this is a rule, not a lock.
7. **A dead or wrong link**: something must look at it regularly and before a recipe starts. `state` alone accepts the wrong service (astra, argon: probe the interface too; fable: that still cannot tell two services of one kind apart, so also report a target that changed). Where the report appears is left to the builder: `aos-top`, the `chores` page, or `aos-watch` (fable: not the watchdog).
8. **Windows**: nothing until a caller there needs it; then the same role names, and a written exception to "a link is relative".
9. **The name `srv` stays.** It is his word (「剛剛那個srv」). The difference from plan9 is one sentence in the spec: ours leads to a place and is kept by hand; plan9's is posted by the running service. If he wants another name, it should be said before the 27 llm lines are rewritten.

## Repairs that need no ruling

- **`aos-top` can miss "waits for the user"**: `P/lib/proc/top/aos-top:212` compares real paths, `:214` plain text. It misses when `aos-top` is given the root in another spelling, or for a proc added by `kernel add`. Read by all three and the host.
- **`aos-srv` and `aos-refs` without `--root` take the live tree** (`wf/tools/aos_refs_scan.py:52-59`), also from a scratch shell. `check` and `ls` then answer for the wrong tree. Found by fable, read by the host.
- Not a defect today, but a trap: **do not put `butler` behind a link yet.** Attention compares the butler's address with the letter's `from` as text (`P/lib/agent/attention/attention_fwd.py:180-187`). With a link in its settings, the butler's own note is not recognised and is held back. Found by astra, read by the host. Argon had proposed `butler`, then moved it to "later".

## Seen on the way, another matter

- **A move changes `who`** (fable): the day's count starts again, and a limit row naming the old path matches nobody, silently. A link does not cure it. The host looked at the live limit tables of api-proxy and eca-kernel: every row says `all`, so nothing is hit today.
- **12-17 rulings not built**: short mount addresses in print, `mail send --to <mount path>`. They belong to the browsing mount, not to this idea.

## Not proven

- Nobody ran aos for this line. Trials cited are those of tree-tidy-1223 and tree-links-1223, in scratch trees.
- No live move behind a link yet; no real CLI or open screen tried through one.
- The home machine and the Windows tree were not looked at; junction behaviour is from documents.
- `~/repo/llm_proxy` and the cost code were not read for how they treat paths.
