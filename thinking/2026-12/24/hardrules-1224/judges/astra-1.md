astra's text of round 1 of judging the sort of hardrules-1224 (ids: the list as it stood then; the final sort is in ../findings.md).

**1. C — Choices disguised as promises**

- **C9** — A parent agent needs to launch children without acquiring the right to kill siblings or replace services. Keep the full socket’s meaning; let the kernel issue a separate launch-only door bounded by the parent’s delegated namespace and targets. This use already exists.
- **C6** — Enforcing the requested isolation is the promise; systemd is a backend. A machine with delegated cgroups but no systemd is legitimate. Select a verified backend or refuse.
- **C11** — A non-agent supervisor could host workers. Require the kernel host lifecycle, not the agent type. Likewise **C13/C14** should follow demonstrated adapter capabilities, not CLI names. No second implementation needed yet.

**2. A/B — 必改 before adopting as worded**

- **A1** — A net-off proc writes `agent/mail/.exec`; an outside sender runs it with network access. `lib/proc/ns/kernmailguard.py:2` describes exactly this boundary. Separate resource enforcement from caller protection. Retain outside execution, mail and terminal protections independently of `fs.rest`.
- **A2** — The model writes a shell command; the tool runs it against the agent’s granted user or kernel socket. It can answer as the user or administer siblings. Default to today’s inner box; allow explicit shell grants bounded by outer grants, excluding the instance through every alias. Delegate sockets and network separately.
- **A4** — A restricted agent writes a hook; the kernel restarts that same instance after restrictions are removed; the hook runs with wider rights. Require a fresh root or explicit trusted reauthorization for widening. Recheck all launch invariants.
- **A7** — A local list repeats a shared hide and adds a child grant. First-origin deduplication loses the distinction (`lib/proc/ns/nslist.py:165`). Evaluate every file’s hides against both written and resolved paths before merging. Require explicit adoption before activating formerly ignored grants.
- **A8** — Fix the mount order, but keep `/tmp` itself private. Mount only authorized descendants over it, preserving covers and pinned sources; reject unsafe destination traversal. Do not restore host `/tmp` wholesale.
- **B2** — An asker supplies another proc’s `--from` or `--origin`; the node accepts absolute paths, not identities (`lib/agent/attention/attention_calls.py:51`). Bind identity to a per-asker capability, not UID; restrict verbs and replies to that identity. Keep the full socket unreachable.
- **B5** — The setter puts credentials in argv; anyone reading `agent llm` gets them (`lib/agent/agentcalls.py:179`). Use secret references; apply overrides only to the CLI, never agent identity or guard plumbing.
- **B9** — A boxed proc leaves `.exec`; moving its folder outside `kernel/procs/<id>` defeats box recognition (`lib/base/aos_box.py:12`). An outside caller then runs it. Preserve enforced provenance or archive inertly.
- **B1/B4/A11** — Designate the tree’s user node rather than trusting self-declaration. Fork a consistent completed-history snapshot, not merely an empty inbox. Keep authenticated letter copies and isolate stranger-facing translators; an ordinary agent prompt cannot enforce “only translates.”

**3. Owner decisions**

**D1** needs the owner to withdraw the explicit approval requirement (`lib/base/aos_srv.py:5`). **D2** is already settled: preserve global uniqueness (`spec/proc/kernel/srv.md:17`); introduce explicitly qualified local roles only on demand. No A/B needs an owner ruling if existing trust boundaries remain defaults. Automatically transferring authority in A1/A2 would require one.

**4. 可改 — Defer and correct**

Defer **B20, B16, B15** until an actual setup needs them. **C5** overstates the ceiling: grants and environment names accumulate (`lib/proc/ns/nslist.py:166`). **B5** wrappers defeat automatic detection, not necessarily slot handling: the underlying adapter reads its own kernel flag (`lib/agent/eca/eca-llm:75`). **B4** open entries already enter history (`lib/agent/agentround.py:90`).

**5. First five**

1. **B2** — Safe questions without impersonation.
2. **B1** — Correct user routing per tree.
3. **C9** — Delegated child creation without sibling administration.
4. **B4** — Self-fork from completed history.
5. **A2** — Explicit working grants for children’s shell commands.
