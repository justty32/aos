argon's text of round 2 of judging the sort of hardrules-1224 (ids: the list as it stood then; the final sort is in ../findings.md).

1. Agree.
2. Object: a boxed agent plants `P/.exec`, `P/.aosm`, or `agent/hooks`; after A4 removes `--ns`, restarting unboxed or calling `aos exec` runs its code with full account rights. Wording: require `--allow-unbox` (or refuse if `P` holds `.exec`/`.aosm`/agent-written hooks) when loosening `fs` on an instance that ever ran shut in.
3. Object on one gap: if a list grants `rw` on the agent's source folder `S`, model-written shell code can rewrite `S` and hijack restarts (`nsinner.py:5`). Wording: minus every proc instance, kernel folder, and source folder unless named.
4. Agree.
5. Object on one gap: if a covered `hide` lies inside a writable parent, the proc can rename the parent to bypass the cover (`kernnsplace.py:50`). Wording: also pin ancestors of exposed subfolders in `pin_ways`.
6. Agree.
7. Agree.
8. Agree on the five verbs; take per-asker sockets (not too heavy). Abuse: on a shared socket, a boxed agent spoofs `--from` sibling so the user's confirmed reply lands in sibling's mailbox as user instruction. Wording: per-asker sockets bind identity and ignore `--from`; keep the plain socket for unboxed callers.
9. Object: when guard is not `block`, `agent llm set` with `--env LD_PRELOAD`, `PATH`, `BASH_ENV`, or `NODE_OPTIONS` still gives arbitrary code execution. Wording: reject loader, shell, and `AOS_*` injection vars unless an explicit unsafe flag is set.
10. Agree.
11. Agree.
12. Agree.
13. Agree.
14. Agree.
15. Agree keeping C for now, noting one uncovered case: a worker under a shared kernel `K` needing to launch helpers under `K` without rights to kill sibling user or lead procs (a nested kernel cannot exceed the worker's own box). Revisit when hit.

Others (sort changes only):
- Take Fable on A10 (narrow to inbox only; `agentctl.py:106` already cancels stopped rounds) and Astra on C5 (limit promise to `rest`/`hide`/`net`/`ps`/`mem`/`cpu`; `ro`/`rw`/`env` add up, `nslist.py:166`).
- Take Astra on B1: designate the sub-tree's user node from kernel/tree config rather than letting any boxed sibling hijack `user_ask` by adding `attention`.
- Reject Fable moving C7 to B (`| cat` already gives raw) and Astra putting C9 in the top five (agent-owned kernels cover most growth today).

Final first five:
1. **B2** (per-asker socket, five verbs only) -- safe user questions without impersonation.
2. **B1** (designated sub-tree user node + B11/C15 signer name) -- sub-tree user routing.
3. **A1** (`mem`/`cpu`-only exemption + B9 kept-folder mark) -- fixes the owner's bug safely.
4. **A2 + A3** (split shell grants + `write_file` `rw`) -- boxed agents can work in granted folders.
5. **A12** (blueprint `ns=`/`log=`) -- reproducible shut-in trees (then D2 ruling and B4).
