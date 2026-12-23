Index of the alt-audit-1220 audit of proto9 (code vs spec, spec consistency, test gaps, security, quality, newcomer docs): one row per findings file, then the findings that matter most.

# alt-audit-1220 — audit of proto9

Asked by the window main on 2026-12-20 (mail topic `alt-audit-1220`). Read-only audit by Claude Code subagents (opus for judgement, sonnet for the mechanical scan); nothing in `proto9/`, `wf/`, the live tree or the install was changed. Snapshot: HEAD around `31a818a61`..`d2f4fbc15`; other lines were editing `spec/agent/mail`, `attention`, `base/home`, `base/ext` at the time, so line numbers there may have moved.

How each finding was checked is written on it ("verified by reading", "by running a snippet", "suspected"). "Spot-checked" below means the coordinator re-read the code and spec for that finding and agrees.

## Files

| File | Item | What is in it | HIGH / MED / LOW |
|---|---|---|---|
| [top.md](top.md) | all | The findings that matter most, ranked | — |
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
| [10-guard.md](10-guard.md), [table](10-guard-table.md), [-2](10-guard-table-2.md) | 7 | The eca guard: 229 commands run through its own judging code (none executed), what passes and why | 0 / 3 / 6 |
| [10-webchat-peer.md](10-webchat-peer.md), [-2](10-webchat-peer-2.md) | 7 | Second pass, heading by heading: webchat, peer | 1 / 2 / 10 |
| [10-timer-wca.md](10-timer-wca.md) | 7 | Second pass: timer, wca | 0 / 5 / 7 |
| [10-attention-butler.md](10-attention-butler.md), [-2](10-attention-butler-2.md) | 7 | Second pass: attention; butler (no spec folder: what it does that no page covers, where it reads others' private files) | 0 / 4 / 15 |

## What matters most

The ranked list across all files is in [top.md](top.md) (items 1-20 ranked; 21 onward in the order they arrived). A consolidation (one work list by code area, the spec-versus-code decisions that are the owner's, where audit files disagree) was started and not written: the account's weekly limit was reached on 12-20 while it ran. Its only result: of about 110 file:line citations spot-checked across the audit files, 13 were off, so check a cited line before acting on it. Line numbers are as of 12-20; the code has moved since.
