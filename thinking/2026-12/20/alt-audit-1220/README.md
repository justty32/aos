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
| 07-repro*.md | 7 | Top item-1 findings reproduced by running in a scratch tree | see file |
| 07-ns-deep*.md | 7 | Second security pass: the ns sandbox, by running | see file |
| 07-crash-concurrency*.md | 7 | Second pass on item 1: every state file, atomic writes, locks, races | see file |
| 07-call-contract*.md | 7 | Second pass on item 1: every command word against the call contract (exit codes, flags, help, -j) | see file |
| 07-security-deep*.md | 7 | Second security pass: webchat, peer, req protocol, MCP/tools, secrets, mail injection | see file |

Files marked "see file" may still be in progress when you read this; the last commit of the line says what landed.

## What matters most

Ranked by the coordinator across all files. S = spot-checked.

1. **ns sandbox escape by a planted symlink** (04-security H1, S). A confined proc replaces a listed path or its cwd, lying inside a folder it may write, with a link; `lib/proc/kernel/kernfd.py:94-114` follows links outside the procs' roots, and the next start binds the target writable.
2. **Two `kernel start`/`wake` at once run two processes on one proc** (01-proc H1, S). `kerncalls.py:165` checks the status outside the lock, `hold()` only counts, `kernlib.py:154-212` `launch()` does not re-check.
3. **Mail delivery: spec and code describe different mechanisms** (01-agent-ext HIGH 1, S). `spec/agent/mail/main/main.md:44-49`: run `R/agent/mail/.exec put`, touch nothing else. `lib/agent/mail/mailput.py:118-137`: run nothing of the receiver's, write into `R/agent/mail/door/`. The spec never mentions a door. Looks like the spec left behind by mail 0.8.0; the owner decides which side moves.
4. **The documented command that puts an eca under an eca kernel drops `--dangerously-skip-permissions`** (06 H1, S in part). `install/docs/05-eca-kernel.md:22`, `handbook/eca-kernel.md:15`, `spec/agent/eca/impl/main.md:11`; background rounds then allow only the aos MCP tools (`lib/agent/eca/ecaargv.py:23`).
5. **decl-check does not stop at its time limit** (01-base F1, measured 6 s against 2 s) and reports a passing require as timeout when a background child holds stdout (F2): it waits for the pipes, not the process (`lib/base/declrun.py:32-40`).
6. **Tools: `tooldef.json` vs `X tooldef`** — the spec contradicts itself (02 HIGH 1-2: `base/call-help.md:41`, `base/cmd/help.md:43` vs `llm/tooldef.md:11-13`) and the code follows the base side (01-llm MED-5, `lib/base/aosdata.py:119-126`).
7. **A model reply's `"media"` is dropped by the agent** (01-agent-ext HIGH 2, 01-llm lead, 01-agent-core #2): nothing of `spec/agent/image/image-gen.md` exists in `lib/agent/agentround.py:170-202`; the llm kernel never reads `media_out`. Not biting yet: no shipped llm returns images.
8. **webchat's HTTP port: no token by default, no Host check** (04 MED) and **the boot environment, keys included, reaches every proc, tool and box** (04 MED).
9. **A message accepted but not yet taken in is lost on kill -9** and `listen` on it waits forever (01-agent-core #1, found again by 03-test-gaps with `lib/agent/agentsave.py:16,49`): the inbox is not in `save.json`, its id is.
10. **Overlapping CLI calls**: compact skips the wait when a pause was requested but not reached (01-agent-core #3), and `eca open` can then open while a CLI still runs (01-eca MED-1). Found independently by two auditors.
11. **webchat exit 3 redefines base's exit 3** (02 HIGH 3: `webchat/main-send.md:97` vs `base/call.md:79,83`).
12. **77 of 363 program files are over the 8 KB limit** of `spec/impl` (05-quality-sizes); only `tool/lualib/aos.lua` is over 300 lines.
13. **`aos-blueprint build` writes and deletes outside `--src`** through a folder symlink in the base folder (01-tool H1), against its README.
14. **No test covers restart, kill -9, two requests at once, limits, or a failure partway through a call** (03-test-gaps): webchat, peer, attention, wca, aos-mcp have none at all.
