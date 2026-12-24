astra's text of round 2 of judging the sort of hardrules-1224 (ids: the list as it stood then; the final sort is in ../findings.md).

**Host’s list**

1. Agree.
2. Object. A boxed proc writes `x/.exec`. On unboxing, `kernns.py:69` drops the record before `kernlib.py:263` opens the log. Log opening fails; the agent never runs unboxed, yet an outside call runs its file. Keep protection through failed starts. Require explicit authorization to unbox retained state; after successful authorized unboxing, no permanent mark needed. Agree on B9.
3. Object. A model command edits a listed writable source hook; another agent executes it on restart. A runtime grant is not necessarily a shell grant. Make files B too: cwd by default, explicit additional paths bounded by outer grants. Exclude instances and kernels through aliases. A directory grant must not implicitly grant sockets created inside it later.
4. Object on A5: a single host `/proc` or `/sys` control file can defeat isolation. Allow explicitly named device nodes under `/dev`; retain private `/proc` and `/sys`. Agree on A6/A8.
5. Object. Existing lists containing formerly ignored exceptions silently widen on upgrade. Require explicit adoption of deeper-wins semantics; preserve cross-file hides through aliases.
6. Object. A stranger writes instructions; the configured translator is an ordinary agent with potentially active tools (`mailtranslate.py:66`). `any` requires a tool-free translator and verified forwarding node.
7. Agree.
8. Per asker. Otherwise an agent asks as its sibling and directs user replies there. Node-issued endpoint determines sender; reject caller-supplied origin. Restrict `listen` and replacement to that endpoint’s items. Same UID proves nothing.
9. Object. Redacting display leaves literal secrets in argv and saved configuration. Use references for secrets; otherwise agree.
10. Agree.
11. Agree.
12. Object. An agent-controlled file can name its answerer “the user.” Require a trusted designation outside the answering agent’s writable state. Label delegated answers distinctly; they never authorize owner-only actions.
13. D1 agree. D2: retain global uniqueness as C; add explicitly scoped local addresses when needed. Invisibility does not require changing existing names’ meaning.
14. Agree.
15. Agree. Own-kernel helpers cover the stated case. B4 still needs a child-destination fork mechanism: `aos-fork:86` stages a sibling through the parent kernel.

**Other judges**

Take argon’s A11 and B6 defaults. Reject fable’s C7 reclassification: raw pipes already provide an alternative. Reject argon’s C19/C21 relaxation absent a demonstrated need and replacement safety mechanism.

**Final first five**

1. B2 — Per-asker door.
2. B1 — Trusted tree-local routing.
3. A12 — Reproducible shut-in trees.
4. B4 — Completed-history child fork.
5. A2 — Explicit shell delegation.
