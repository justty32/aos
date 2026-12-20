Index of the alt-audit-1220 audit of proto9 (code vs spec, spec consistency, test gaps, security, quality, newcomer docs): one row per findings file, then the findings that matter most.

# alt-audit-1220 — audit of proto9

Asked by the window main on 2026-12-20 (mail topic `alt-audit-1220`). Read-only audit by Claude Code subagents (opus for judgement, sonnet for the mechanical scan); nothing in `proto9/`, `wf/`, the live tree or the install was changed. Snapshot: HEAD around `31a818a61`..`d2f4fbc15`; other lines were editing `spec/agent/mail`, `attention`, `base/home`, `base/ext` at the time, so line numbers there may have moved.

How each finding was checked is written on it ("verified by reading", "by running a snippet", "suspected"). "Spot-checked" below means the coordinator re-read the code and spec for that finding and agrees.

## Files

| File | Item | What is in it | HIGH / MED / LOW |
|---|---|---|---|
| [brief.md](brief.md) | — | The rules every auditor was given | — |
| [01-base.md](01-base.md), [-2](01-base-2.md) | 1 | base code vs spec (call, decl, cmd, req, home) | 1 / 5 / 8 |
| [01-ext.md](01-ext.md) | 1 | ext code vs spec | 0 / 3 / 3 |
| [01-proc.md](01-proc.md) | 1 | proc, kernel, hook, ns code vs spec | 1 / 4 / 6 |
| [01-agent-core.md](01-agent-core.md), [-2](01-agent-core-2.md) | 1 | agent core, compact, goal, attention | 0 / 6 / 13 |
| [01-agent-ext.md](01-agent-ext.md) | 1 | mail, timer, wca, image, aos-mcp, webchat, peer | 2 / 1 / 6 |
| [01-eca.md](01-eca.md) | 1 | eca adapter (screen, slots, guard, ledger, usage) | 0 / 3 / 6 |
| [01-eca-kernel.md](01-eca-kernel.md), [-2](01-eca-kernel-2.md) | 1 | eca kernel and eca-a2a, after the 85de59327 redesign | 0 / 1 / 8 |
| [01-llm.md](01-llm.md), [-2](01-llm-2.md) | 1 | llm and llm kernel | 0 / 6 / 7 |
| [01-tool.md](01-tool.md), [-2](01-tool-2.md) | 1 | tools (base tools, aostool, p9ft, blueprint, MCP tool calling) | 1 / 12 / 8 |
| [02-spec-consistency.md](02-spec-consistency.md) | 2 | Mechanical checks: sizes, links, citations, headings, Contents tables, `.gen` | — |
| [02-spec-contradictions.md](02-spec-contradictions.md), [-2](02-spec-contradictions-2.md), [-3](02-spec-contradictions-3.md) | 2 | Contradictions between spec pages | 4 / 20 / 20 |
| [03-test-gaps.md](03-test-gaps.md), [-2](03-test-gaps-2.md), [-3](03-test-gaps-3.md), [-4](03-test-gaps-4.md) | 3 | What is tested today (about 110 of ~2,950 checkable rules), 105 proposed test cases, none needing a real model | 1 / 1 / 2 found on the way |
| [04-security.md](04-security.md), [-2](04-security-2.md) | 4 | Security review, first pass | 1 / 4 / 8 |
| [05-quality-sizes.md](05-quality-sizes.md) | 5 | Files over 300 lines / 8 KB / 200 chars | — |
| [05-quality-dup.md](05-quality-dup.md), [-2](05-quality-dup-2.md) | 5 | Hand-rolled copies of lib/base helpers | 0 / 11 / 17 over the three |
| [05-quality-dead.md](05-quality-dead.md) | 5 | Dead code, swallowed errors | |
| [06-newcomer-docs.md](06-newcomer-docs.md), [-2](06-newcomer-docs-2.md) | 6 | What a stranger would misread in install docs and handbook | 1 / 4 / 7 |
| [07-repro.md](07-repro.md), [-2](07-repro-2.md) | 7 | 20 item-1 findings run in a scratch tree: 18 reproduced, 1 partly (01-proc H1), 1 not testable; 5 new observations | — |
| [07-ns-deep.md](07-ns-deep.md), [-2](07-ns-deep-2.md) | 7 | Second security pass: the ns sandbox, by running in a scratch tree | 2 / 5 / 2 |
| [07-crash-concurrency.md](07-crash-concurrency.md), [-2](07-crash-concurrency-2.md), [-3](07-crash-concurrency-3.md) | 7 | Second pass on item 1: table of ~45 state files (writer, atomic, lock, what a damaged file does), races | 0 / 1 / 6 |
| [07-call-contract.md](07-call-contract.md), [-2](07-call-contract-2.md), [-3](07-call-contract-3.md) | 7 | Second pass on item 1: ~120 command words against the call contract (exit codes, flags, help, streams) | 1 / 7 / 11 |
| [08-repro.md](08-repro.md), [-2](08-repro-2.md), [-3](08-repro-3.md) | 7 | 36 more findings run in a scratch tree: 34 reproduced, 1 partly, 1 not (01-proc L1); the kill‖start race made deterministic with its code lines; 5 new observations | — |
| [08-eca-deep.md](08-eca-deep.md), [-2](08-eca-deep-2.md) | 7 | eca second pass: guard, Claude Code hooks, sessions, non-claude CLIs, five spec self-contradictions | 1 / 2 / 9 |
| [08-install-boot.md](08-install-boot.md) | 7 | Installer, aos-boot, aos-shutdown | 0 / 1 / 7 |
| [08-tools-misc.md](08-tools-misc.md) | 7 | p9ft, lualib, quotes, llm-setup, README tables | 0 / 0 / 4 |
| [07-security-deep.md](07-security-deep.md), [-2](07-security-deep-2.md) | 7 | Second security pass: webchat, peer, req protocol, MCP/tools, secrets, mail injection | 0 / 3 / 8 |

Files marked "see file" may still be in progress when you read this; the last commit of the line says what landed.

## What matters most

Ranked by the coordinator across all files. R = reproduced by running in a scratch tree (07-repro, 07-ns-deep); S = the coordinator re-read code and spec and agrees; no mark = as the file says.

1. **The ns sandbox is a boundary only with `rest:"hidden"` plus `"ps":"own"`** (07-ns-deep, R). With `rest:"ro"`, `"open"` or no `fs` key, a box runs `systemd-run --user` over the session bus and gets a command run unconfined, which then reaches `K/.sock`; `net:"off"`, `ps:"own"` and a trimmed env do not stop it. The spec's mild wording (`proc/ns/main-detail.md:42`) hides that this breaks `kernel.md:30,85`.
2. **A box widens itself at its next start** (04-security H1, 07-ns-deep, R, S): it renames a folder above a listed path or its cwd and leaves a link; `lib/proc/kernel/kernfd.py:94-114` follows it and binds the target writable. Same family, all R: a `--ns` list file under a writable path rewritten to `rest:"open"`; a `hide` entry defeated by renaming its parent.
3. **`rest:"hidden"` without `"ps"` has the host's /proc**: reads other processes' command lines, can kill the kernel (R; spec `main-detail.md:56` says the box's own). A `setsid` child outlives `kernel kill` when `"ps"` is missing (R; `ns-run:106-108`).
4. **Mail delivery: spec and code describe different mechanisms** (01-agent-ext HIGH 1, R, S). `spec/agent/mail/main/main.md:44-49`: run `R/agent/mail/.exec put`, touch nothing else. `lib/agent/mail/mailput.py:118-137`: run nothing of the receiver's, write into `R/agent/mail/door/`. The spec never mentions a door. Looks like the spec left behind by mail 0.8.0; the owner decides which side moves.
5. **A message accepted but not yet taken in is lost on kill -9** and `listen` on it waits forever (01-agent-core #1, 03-test-gaps, R): `lib/agent/agentsave.py:16,49` saves the id, not the queued message.
6. **kernel: a `kill` racing a `start` leaves untracked processes on one root** (07-repro, R): both return 0, the registry says `stopped` while the target runs, later starts piled up four processes `kernel kill` cannot reach. The first-pass claim that two concurrent `start` calls run two processes (01-proc H1) did NOT reproduce in 18 tries; the coordinator's earlier agreement with it from reading was wrong.
7. **A kill in flight when the kernel stops is saved as `sleeping`** and woken at the next boot (01-proc M1, R). **A hooks file that cannot be parsed silently drops every hook**, a blocking guard included, and the next `add` overwrites it (01-proc, R).
8. **The documented command that puts an eca under an eca kernel drops `--dangerously-skip-permissions`** (06 H1, S in part). `install/docs/05-eca-kernel.md:22`, `handbook/eca-kernel.md:15`, `spec/agent/eca/impl/main.md:11`; background rounds then allow only the aos MCP tools (`lib/agent/eca/ecaargv.py:23`).
9. **decl-check does not stop at its time limit** (01-base F1, R: 6013 ms against 2000), reports a passing require as timeout when a background child holds stdout (F2, R), treats `timeout_ms: 0` as no limit (F3, R), runs the other requires after an unresolvable `$ref` (F4, R). One cause for F1-F2: it waits for the pipes, not the process (`lib/base/declrun.py:32-40`).
10. **peer: a symlink pushed to the hub** makes this machine create or replace `<me>.json` in any folder the account can write, and read-then-delete bundle-named files in a chosen folder (07-security-deep D1, run on temp files; `tool/peer/peersync.py:77`, `peerfile.py:43`, `peerunload.py:107-137`).
11. **webchat's HTTP port**: no token by default, no Host check even with a token (run: foreign Host got 200), no connection cap or timeout (04 MED, 07-security-deep). **The boot environment, keys included, reaches every proc, tool and box** (04 MED; R inside a box: 125 names); the `shell` tool's clean env is bypassed through `/proc/$PPID/environ`.
12. **Tools: `tooldef.json` vs `X tooldef`** — the spec contradicts itself (02 HIGH 1-2: `base/call-help.md:41`, `base/cmd/help.md:43` vs `llm/tooldef.md:11-13`) and the code follows the base side (01-llm MED-5, 01-tool M3, `lib/base/aosdata.py:119-126`). `json_get` / `index_view` open any path with no type check or cap: `/dev/zero`, a FIFO (07-security-deep D3).
13. **Broken 200 replies from an upstream crash the llm kernel and the direct llms** (01-llm MED-1/2, R): `internal error` without the required prefix and no ledger line; `openai-text` prints a traceback with empty stdout.
14. **A model reply's `"media"` is dropped by the agent** (01-agent-ext HIGH 2, 01-llm, 01-agent-core #2): nothing of `spec/agent/image/image-gen.md` exists in `lib/agent/agentround.py:170-202`. Not biting yet: no shipped llm returns images.
15. **Failed `ext add` leaves half a thing behind** (01-ext MED-1/2, R): after a refused `ext add kernel`, `X kernel exec` still starts a proc; after a refused `ext add attention` its two hooks stay and survive a restart.
16. **eca**: a slot is handed out while the eca kernel is stopping (01-eca-kernel 1, R in 2 of 6); `<cli>` accepts `"claude\n"` and slips past a per-cli limit (R); compact and a round can run two CLI calls at once and `eca open` then opens over one (01-agent-core #3, 01-eca MED-1).
17. **webchat exit 3 redefines base's exit 3** (02 HIGH 3: `webchat/main-send.md:97` vs `base/call.md:79,83`).
18. **`aos-blueprint build` writes and deletes outside `--src`** through a folder symlink in the base folder (01-tool H1), against its README.
19. **Tests**: about 110 of ~2,950 checkable rules have one; nothing covers restart, kill -9, two requests at once, limits, or a failure partway through a call (03-test-gaps, 105 proposed cases).
20. **77 of 363 program files are over the 8 KB limit** of `spec/impl` (05-quality-sizes); only `tool/lualib/aos.lua` is over 300 lines.
21. **Anything the user names `help` can never be acted on** (07-call-contract HIGH): the `<action> help` check runs before every dispatch, so `kernel exec --name help` then `kernel kill help` prints help, exits 0, and the proc keeps running; same for hook, tool, timer names and llm presets.
22. **A damaged carried file silently starts the thing over and is then overwritten** (07-crash-concurrency F1): `save.json` (conversation, mailbox, mail counter, goal, hooks gone, copied pictures deleted; `lib/agent/agentsave.py:53-62`, `agent.py:61-66`), the timer list, webchat `sessions.json`, attention `state.json`. Only the kernel registry refuses to start. All state writes are temp + rename, but almost none fsync.
23. **`agent ask -t nan|inf` takes the message in, then answers exit 1** (07-call-contract MED, `lib/agent/agentask.py:29-31`): by the spec a caller may send again, which duplicates it. **`agent mail send` passes 124–127 through** (`agentmail.py:282`), codes base keeps for the caller's side.
24. **The eca guard lets `rm -rf $TMPDIR/*` through when `TMPDIR` is unset** (08-eca-deep HIGH, S): bash runs it as `rm -rf /*`; `lib/agent/eca/guard/ecaguard.py:68-71,90-92` classes any `$TMPDIR…` path as scratch without resolving `..` or globs (`eca-guard-hook:118-119` leaves tmpdir None). Also: paths compared as strings, so a symlink under a scratch folder lets a delete reach a repo (run on throwaway files); `rsync --delete`, `shred -u`, `python -c` deletes and commands over 64 KiB are not judged.
25. **`X/eca/usage.jsonl` keeps every denied tool call with its full input, unmasked** (08-eca-deep MED); `spec/agent/eca/ledger.md:17` ("the CLI response unchanged") is the cause.
26. **A kernel killed while waking its sleeping procs leaves them running untracked** (01-proc M2, R: kill returned after 21 s, 27 processes left). **A killed agent's blocking hook keeps running** (08-repro N1).
27. **kill‖start race, deterministic recipe** (08-repro-2, R 8 of 8): `kernlib.py:247-253` makes `stopped` visible before `done.set()`; `kerncalls.py:165` checks the status without the lock; `c_kill` `:201-202` (and `c_sleep` `:184-186`) then writes `stopped` over `running`.
28. **Installed programs write `__pycache__` into `$AOS_HOME`** when run under another python3 than the install used (08-install-boot MED, run: 142 files), against `spec/base/home/main.md:66`. The installer's `python3 -` compile step imports from the current folder (`install-end:6`).
