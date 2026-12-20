This folder holds the harnesses `fit` and `fit-test`: they check every spec folder that has decl files against a fixture of live objects (a cross table).

# proto9/test/fit

Files: `fit.sh` (harness fit), `fit-test.sh` (harness fit-test), `fitlib.sh` (shared: boot, builders, tables, cells); the builders `tree-*.sh` and tables `kinds-*.tsv` are listed in "Builders and tables by line" below.

## Harnesses in `fit/`

| Name | Files | What |
|---|---|---|
| fit | fit.sh, fitlib.sh | Every spec x every object: `aos-decl-check <object> --spec <proto9/spec/Y>`, 8 cells at a time. A pair listed in a table must fit, every other pair must not. `TIME fit: ...` is not a PASS/FAIL line |
| fit-test | fit-test.sh, fitlib.sh | Each listed pair whose spec has `test/*.json`: the same with `--test`, one at a time (they change things), must fit |

Both boot one root at `<work>/<name>/r`, source the builders, and shut the root (and any pid given to `rec_pid`) down in a trap. A third argument `--real` also sources `tree-real-*.sh` (fixtures on the cheapest real model; `test/run` never passes it).
Specs crossed: every folder under `proto9/spec` with a decl file in one of the four places. A spec with no object listed to fit is a FAIL.

## Builders: `tree-*.sh`

Sourced in sorted order, `tree-core.sh` first, after the boot. They see `R` (root), `W` (work), `H` (home), `SPEC` (proto9/spec), and use:

- `obj NAME PATH`: register a live object; names are unique (a duplicate is a FAIL).
- `need NAME CMD...`: CMD must exit 0 (`PASS tree NAME: words` / `FAIL`); assert each optional word the object must carry.
- Builders run in one shell: prefix a builder's own variables and functions (`LLM_`, `llm_`); `tree-core.sh` uses `FAKE`, `K`, `N`, `A`, `S`, `req`, `stopped`.
- `waitfor SECS CMD...`: poll CMD until it exits 0; wait for procs to be ready before asserting. `rec_pid PID`: a pid the trap kills.

## Tables: `kinds-*.tsv`

First line a `#` sentence. Lines `spec<TAB>object` (spec relative to `proto9/spec`, e.g. `agent/timer`); `#` and blank lines are skipped. A listed pair must fit; every unlisted pair must not. An unknown object or a spec without decl files is a FAIL.

## Builders and tables by line

Each line's own files (the builder's first line says what it builds; `-`: none).

| Builder | Table | Line | Objects or rows |
|---|---|---|---|
| `tree-core.sh` | `kinds-core.tsv` | decl-fit0-1220 | core: root, kernel, proc, agent, stopped, folder |
| `tree-agent-timer.sh` | - | timer-src-1220 | needs only: the timers an agent source carries |
| `tree-base.sh` | `kinds-base.tsv` | decl-base-1220 | home; positive controls on core objects |
| `tree-cmd.sh` | `kinds-cmd.tsv` | decl-cmd-1220 | the aos executable, a near miss, sample spec folders |
| `tree-proc-main.sh` | `kinds-proc-main.tsv` | decl-proc-1220 | procl, a bare proc with a log |
| `tree-proc-kernel.sh` | `kinds-proc-kernel.tsv` | decl-proc-1220 | agent-kernel (fsm-text with ext add kernel) |
| `tree-proc-hookns.sh` | `kinds-proc-hookns.tsv` | decl-proc-1220 | hook-proc, hook-dom, agent-hook, ns-proc, ns-open |
| `tree-proc-peer.sh` | `kinds-proc-peer.tsv` | decl-proc-1220 | peer, a hand-built N/peer |
| `tree-agent-main.sh` | `kinds-agent-main.tsv` | decl-agent-1220 | agent-hist; positive controls on the core agent |
| `tree-agent-branch.sh` | - | decl-agent-1220 | source; agent branch pages |
| `tree-agent-mail.sh` | `kinds-agent-mail.tsv` | decl-agent-1220 | agent-mail, letters in its mailbox |
| `tree-agent-goal.sh` | `kinds-agent-goal.tsv` | decl-agent-1220 | agent-goal, agent-nogoal |
| `tree-llm-kernel.sh` | `kinds-llm-kernel.tsv` | decl-llm-1220 | llm-kernel, agent-llm |
| `tree-llm-kernel-hook.sh` | `kinds-llm-kernel-hook.tsv` | decl-llm-1220 | llm-kernel-hook, llm-kernel-hook-dom |
| `tree-webchat.sh` | `kinds-webchat.tsv` | decl-llm-1220 | webchat, webchat-feat |
| `tree-agentext.sh` | `kinds-agentext.tsv` | decl-agentext-1220 | agent-bare, the shared negative |
| `tree-agentext-attention.sh` | `kinds-agentext-attention.tsv` | decl-agentext-1220 | agent-att, agent-att-q |
| - | `kinds-agentext-compact.tsv` | decl-agentext-1220 | agent/compact and agent/tools-call rows on agents built elsewhere |
| `tree-agentext-image.sh` | `kinds-agentext-image.tsv` | decl-agentext-1220 | agent-image |
| `tree-agentext-mcp.sh` | `kinds-agentext-mcp.tsv` | decl-agentext-1220 | agent-mcp |
| `tree-agentext-wca.sh` | `kinds-agentext-wca.tsv` | decl-agentext-1220 | agent-wca |
| `tree-eca.sh` | `kinds-eca.tsv` | decl-eca-1220 | eca-kernel, eca |
| - | `kinds-eca-main.tsv` | decl-eca-1220 | top pages of agent/eca on every eca of `tree-eca*.sh` |
| `tree-eca-a2a.sh` | `kinds-eca-a2a.tsv` | decl-eca-1220 | eca without eca-a2a |
| `tree-eca-claude.sh` | `kinds-eca-claude.tsv` | decl-eca-1220 | eca-codex, eca-claude-mem |
| `tree-eca-kernel.sh` | `kinds-eca-kernel.tsv` | decl-eca-1220 | eca-kernel-held |
| `tree-proc-portable.sh` | `kinds-proc-portable.tsv` | portable-1220 | agent-port, llm-port; the must-not-fit port-bad, port-bad-up, port-badkept; rows of proc/portable on every running proc |
| - | `kinds-proc-updatable.tsv` | updatable-1220 | rows of proc/updatable on every running proc top that answers `src diff`, `src merge` (agents, kernels, llm kernels, eca kernels, webchat); harness `updatable-follow` changes them |

## Add a fixture object or a spec row

A later line adds only its own `tree-<subtree>.sh` and `kinds-<subtree>.tsv`; it never edits `run` or the harness. New object: `obj` plus `need` lines in the builder. New spec: its row for each object that must fit in the table.
