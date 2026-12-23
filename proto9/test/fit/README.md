This folder holds the harnesses `fit` (every spec folder with decl files against a fixture of live objects, a cross table) and `fit-test` (the `test/` checks listed in `tests-*.tsv` on that fixture).

# proto9/test/fit

Files: `fit.sh` (harness fit), `fit-test.sh` (harness fit-test), `fitlib.sh` (shared: boot, builders, tables, cells); the builders `tree-*.sh`, `tree-test-*.sh` and tables `kinds-*.tsv`, `tests-*.tsv` are listed in "Builders and tables by line" below.

## Harnesses in `fit/`

| Name | Files | What |
|---|---|---|
| fit | fit.sh, fitlib.sh | `test/decl/checker/decl-check <object> --spec <proto9/spec/Y>`: 8 cells at a time; listed pairs must fit, all others must not. |
| fit-test | fit-test.sh, fitlib.sh | `test/decl/checker/decl-check <object> --spec <proto9/spec/Y> --test`: one cell per unique `tests-*.tsv` pair, run in turn; even optional failures fail the cell. |

After the batch, `fit` reruns a failed cell alone if it should fit and reports a `timeout`, or if it should not fit and has at least one `fail` line and every `fail` line reports a timeout.
A cell is rerun once, never twice. The rerun decides the verdict: PASS with an indented `slow:` line and inclusion in the `SLOW fit:` count, or FAIL with both reports.
The load shown is the 1-minute load average when the reruns start.

`TIME` and `SLOW` lines are not PASS/FAIL lines. `fit-test` prints `TIME cell <spec> <object> <s>` after each cell and includes boot+build timing in its final `TIME` line.

Both boot one root at `<work>/<name>/r`, source the builders, and shut the root (and any pid given to `rec_pid`) down in a trap. `--real` also sources `tree-real-*.sh` (fixtures on the cheapest real model; `test/run` never passes it). `fit` takes `fit.sh <home> <work> [--real]`; `fit-test` takes `fit-test.sh <home> <work> [--real] [--spec Y]...` (see "Tests: `tests-*.tsv`").
Specs crossed: every folder under `proto9/spec` with a decl file or an executable check in one of the four places (aos-spec/base decl, "Places of decl files"). A spec with no object listed to fit is a FAIL.

## Builders: `tree-*.sh`

Sourced in sorted order, `tree-core.sh` first, after the boot. They see `R` (root), `W` (work), `H` (home), `SPEC` (proto9/spec), and use:

- `obj NAME PATH`: register a live object; names are unique (a duplicate is a FAIL).
- `need NAME CMD...`: CMD must exit 0 (`PASS tree NAME: words` / `FAIL`); assert each optional word the object must carry.
- Builders run in one shell: prefix a builder's own variables and functions (`LLM_`, `llm_`); `tree-core.sh` uses `FAKE`, `K`, `N`, `A`, `S`, `req`, `stopped`.
- `waitfor SECS CMD...`: poll CMD until it exits 0; wait for procs to be ready before asserting. `rec_pid PID`: a pid the trap kills.

`tree-test-*.sh` are builders for the objects that `test/*.json` changes. Only `fit-test` sources them, after every other `tree-*.sh` (sorted); `fit` skips them as it skips `tree-real-*`, so a `kinds-*.tsv` never names their objects. None present is fine. Same rules as above (prefix your variables).

## Tables: `kinds-*.tsv`

First line a `#` sentence. Lines `spec<TAB>object` (spec relative to `proto9/spec`, e.g. `agent/timer`); `#` and blank lines are skipped. A listed pair must fit; every unlisted pair must not. An unknown object or a spec without decl files is a FAIL.

## Tests: `tests-*.tsv`

First line a `#` sentence. Lines `spec<TAB>object`; `#` and blank lines are skipped; the same pair twice runs once. Specs are found by `proto9/spec/Y/test/*.json`. `fit-test` runs exactly these rows with `--test`; every require must pass. FAILs: a spec with `test/*.json` and no row (`fit-test <spec>: no object listed to test`); a row whose spec has no `test/*.json`, or whose object is unknown (the message names the table file and line).

`fit-test.sh <home> <work> [--real] [--spec Y]...`: with one or more `--spec Y`, only the rows of those specs run and only those specs get the missing-row check (a line at work checks its own specs; `test/run` never passes it). `--spec` works with or without `--real`.

Budget: a cell (every test file of a spec on one object) takes at most 10 s; one object per spec unless a second kind must be covered; `fit-test` as a whole at most 5 min on a quiet machine (the `TIME fit-test` line shows it).

## Builders and tables by line

Each line's own files (the builder's first line says what it builds; `-`: none).

| Builder | Table | Line | Objects or rows |
|---|---|---|---|
| `tree-core.sh` | `kinds-core.tsv` | decl-fit0-1220 | core: root, kernel, proc, agent, stopped, folder |
| - | `tests-core.tsv` | decl-wave2-1221 | fit-test cell of agent/timer on the core agent |
| `tree-test-base.sh` | `tests-base.tsv` | decl-wave2-1221 | base-ext (an agent ext add/rm changes); cells of base, base/req on the core proc |
| `tree-test-proc.sh` | `tests-proc.tsv` | decl-wave2-1221 | holders that fire hooks: tp-main, tp-log, tp-hook, tp-hookd |
| (none) | `tests-cmd.tsv` | decl-wave2-1221 | base/cmd on the aos executable (aos-cmd); the tests make their own temp folders and ptys |
| `tree-test-kernel-a.sh` | `tests-kernel-a.tsv` | decl-wave2-1221 | ka-kern, a kernel under root whose children the proc/kernel tests start and remove |
| `tree-test-kernel-b.sh` | `tests-kernel-b.tsv` | decl-wave2-1221 | kb-carrier, an agent carrying kernel (as-kernel, log); the other proc/kernel tests skip on it after the probe |
| `tree-test-agent-main.sh` | `tests-agent-main.tsv` | decl-wave2-1221 | am-main, am-branch, am-llm: fake-model agents for the agent test/ files (each file works on one, skips on the others) |
| `tree-test-agent-branch.sh` | `tests-agent-branch.tsv` | decl-wave2-1221 | ab-agent (hook, hook-tool, park) and ab-agent2 (timeout, ext): fake-model agents; the other agent test/ files skip on them |
| `tree-test-attention.sh` | `tests-attention.tsv` | decl-wave2-1221 | a fake-model node carrying attention with its own stand-in mailbox; the tests run only on it |
| `tree-test-llm-kernel.sh` | `tests-llm-kernel.tsv` | decl-wave2-1221 | tl-kernel (an llm kernel of fake models) and tl-carrier (an agent carrying llm); the tests run only on these |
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
| `tree-cost.sh` | `kinds-cost.tsv` | test-reg-1222 | cost-money, cost-time, cost-tokens, cost-eca-scope, cost-eca-load: the installed cost type folders |

## Add a fixture object or a spec row

A later line adds only its own `tree-<subtree>.sh` and `kinds-<subtree>.tsv` (and, for `test/` checks, `tree-test-<subtree>.sh` and `tests-<subtree>.tsv`); it never edits `run` or the harness. New object: `obj` plus `need` lines in the builder. New spec: its row for each object that must fit in the table.
