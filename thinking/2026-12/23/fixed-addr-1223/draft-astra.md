Astra's independent first draft (stage 2) on whether fixed addresses by link or mount have legs: fix where to ask, not who is asking.

# draft-astra

## Q1. What would become fixed?

Give callers a predictable place to ask for a job, relative to their tree. Let whoever runs that tree decide what does the job.

His words support paths (§745), different views (§386), and agreement at the interface (§504). They don't require a machine-wide address book.

| Pain | Does a fixed address help? |
|---|---|
| Moving things | Yes for references to roles. Moving llms cost 26 edits; moving ports cost repointing links. State and supervision still need moving. |
| Long paths | Helps typing and copying. Linux socket length already has a solution (`proto9/lib/base/req/aos_sock.py:20`). |
| Agents hard-code places | Only if setup and examples give them the role path. Saving `realpath` puts the problem back. |
| Finding things | A small board of jobs helps. The flat mount answers another question: what lives under what? (§234, §705.) |
| Scratch trees | Strong yes: same recipe, fake providers behind the same relative names. A global link to the company tree would be dangerous. |
| Two layouts | Share the tail, not the absolute prefix. Home supplies its own providers. Missing roles must not select another tree. |
| Windows | The convention travels; Unix links, mounts and sockets don't. Supply the job locally. |

## Q2. Link, mount or both?

A bind puts an existing folder somewhere else. FUSE can invent a different tree.

| Who | Link | Mount or both | Cost and failure |
|---|---|---|---|
| Programs | Relative role link; ordinary lookup works (`proto9/lib/base/req/aos_req.py:18`). | Bind for programs refusing links or requiring one absolute path. | Rename breaks link until repaired. Bind follows rename but not replacement. Rebuild after reboot. |
| Agents' llm lines | Store link, not provider. Survives install swaps and tree restart. | Private binds could give identical lines different models. | Fresh tree needs setup. Version swaps still need compatible interfaces. |
| His shell | Link for frequent destinations; beware `cd ..` versus `ls ..`. | FUSE for browsing, links for work. | Read-only view isn't the body; `@real` leads out. Old mount code can outlive a swap while a shell sits there. |
| Boxed proc | Name the link and grant only the needed endpoint. | Link outside, private bindings at launch. | Restart after repoint. Bare link to hidden target dangles. |
| Other machine | Local links on each; peer link for transport. | Remote import needs a server and permissions, not a bind. | Neither gives remote calls. Windows junctions are local folders; don't assume atomic replacement. |

A bind visible to all his shells needs privileges here; a private one needs a launcher. FUSE needs a server. A link needs someone responsible for its target. Plan9 `/srv` posts a channel; our link can outlive the service.

## Q3. How far?

**Shared jobs first.** Include a long-lived agent when others should find its job regardless of the occupant. A project could have one place to submit work while its worker changes.

**Every agent a short address:** attractive for mail, but a flat board needs unique names, reuse rules and cleanup on every birth, move and death. Two projects can both have an `alt`. A derived browsing path avoids that work but changes on a move.

**Private layouts:** worth trying when the same unmodified program must see different inputs at the same absolute path. Plan9's common conventions matter more than its mount mechanism. `proto9/spec/proc/ns/main.md:75` promises unchanged visible paths except temp. Changing that means translating private paths in letters, diagnostics and saved settings. §504 cautions against doing namespaces too early.

Keep **address = place within a view**. Give up **one spelling per object**, already false. A role is a place to ask now, not an enduring individual.

1. This week: two scratch trees, different fake providers behind the same role. Run one setup recipe with two explicit roots. Remove one link; prove the caller fails rather than reaching the other tree.
2. Try one non-model job with two actual callers. Repoint it; count edits, restarts and misdirected work. No new folder or kernel call.
3. Let new-tree setup declare and check required roles before starting dependent callers. Keep bare boot possible.
4. If a caller needs an invariant absolute path, compare a private bind against passing the root. Check what becomes unreadable outside.

## Q4. Where it breaks

- **Dead or moved:** `wf/tools/aos-srv` checks containment and `state`, not the expected interface. Probe that too. Drain waiters: `tree-tidy-1223/03-plan.md:16` reports exit 75. Atomic replacement affects new lookups, not open calls, cwd or watches.
- **Two trees:** explicit root wins. No upward search or fallback to a personal tree. Relative links survive moving the whole tree; stored absolute prefixes still need attention.
- **Box:** a link alone grants no escape. A launcher resolving an untrusted link outside can grant too much. Check the target at binding, protect against replacement, expose the narrowest door. Even read-only socket access permits requests (`proto9/spec/proc/ns/main-detail.md:42`).
- **Watch and top:** supervise actual kernel and proc id, not a role's next occupant (`proto9/lib/proc/watch/aos-watch:122`). Show roles as annotations, not extra rows. `proto9/lib/proc/top/aos-top:212` matches slot waits by real path but attention by text; use launch addresses consistently.
- **Costs:** the successful limit trial doesn't prove caller aliases interchangeable. `proto9/lib/llm/kernel/llmkbase.py:61` accepts caller text; `proto9/lib/agent/eca/agentecaslot.py:85` sends the proc path. Keep the kernel's launch path for `who` and limits. Never resolve yesterday's ledger through today's link. Not all limit matchers verified.
- **Mail:** `proto9/lib/agent/mail/mailput.py:82` follows receiver root, not links below it. Address a role only when its current occupant is intended. Preserve actual sender for replies and authority. Convert browsing stand-ins before storage per `proto9/spec/base/real.md:29`; keep ordinary role links. Don't assume conversion is implemented.
- **Home and Windows:** retain the 12-17 ruling: machine, root, normal mount spelling across ports; WSL and Windows separate. Try junctions or explicit provider paths on Windows. Platform and trial results from the pack, not rerun.

## Q5. Does it have legs?

**Yes, for shared jobs and interchangeable trees.** The best gain beyond moving three services is running the same work against another tree without rewriting it or spending on the original one. Universal aliases add another tree to maintain. A private mount earns its keep when two views must disagree, not merely because a path is long.

**What gets a public place?** (a) Infrastructure only: small board, project moves still cost edits. (b) Also selected project jobs: callers follow a replacement, so the owner must say when replacement is safe. (c) Every agent: easy lookup, permanent naming and reuse rules. Recommend (b), with his approval of each public name initially.

**How much sameness between trees?** (a) Same relative names, explicit root: easy side-by-side work. (b) Same absolute names inside selected launchers: unchanged programs, translation outside. (c) One current tree per account: shortest commands, concurrent scratch work can hit the wrong tree. Recommend (a); try (b) only for a demonstrated need.
