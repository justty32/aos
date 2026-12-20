This folder holds the decl-all-1220 inventory of proto9/spec: one file per subtree, each read by one sonnet reader, with rules counted per page and split into four buckets.

# decl-all-1220 / inventory

← [decl-all-1220](../README.md)｜[brief](../brief.md)

Read 12-20 against `proto9/spec` at commit baebd503f (217 files, 856 KB). The v1 decl pages (`base/decl*.md`, `base/cmd/decl*.md`) were read as they were at HEAD; line `decl-v2-1220` was rewriting them in the working tree at the same time.

## Buckets

- **R**: checkable read-only from outside by shell commands, exit code only (`aos req X … help` prints a line, unknown word exits 2).
- **T**: checkable from outside but changes things or waits (add/rm, start/stop, timing, real model calls): would go in `S/test/`.
- **N**: not checkable from outside: internal behaviour, what the model sees, intent, security, a second machine, "never" over all time.
- **F**: a file or folder format on disk, checkable read-only with `cat`/`jq`/`ls`; X is a path, not a live process.

Counts are by hand, about ±10% per file; one bullet, sentence, table row or usage line that says what an implementation must do counts as one rule.

## Totals

| Subtree | File | Rules | R | T | N | F |
|---|---|---|---|---|---|---|
| base (no cmd): base, req, ext, home, v1 decl pages | [base.md](base.md) | ~703 | 17% | 13% | 41% | 29% |
| base/cmd, spec, impl | [cmd-spec-impl.md](cmd-spec-impl.md) | ~623 | 29% | 10% | 42% | 19% |
| proc (hook, kernel, ns), other (peer) | [proc-other.md](proc-other.md) | ~730 | 9% | 51% | 30% | 10% |
| llm (with llm kernel), webchat | [llm-webchat.md](llm-webchat.md) | ~696 | 17% | 51% | 26% | 6% |
| agent/eca (claude, eca-a2a, eca kernel) | [eca.md](eca.md) | ~582 | 14% | 42% | 31% | 12% |
| agent top files, main, mail, timer, goal | [agent-core.md](agent-core.md) | ~553 | 16% | 62% | 17% | 5% |
| agent attention, wca, compact, image, tools-call, llm-self, aos-mcp | [agent-ext.md](agent-ext.md) | ~575 | 17% | 50% | 26% | 7% |
| **all** | | **~4460** | **~755 (17%)** | **~1750 (39%)** | **~1375 (31%)** | **~580 (13%)** |

About 168 of the base rules and 55 of the cmd rules are the v1 decl format itself (being retired by decl-v2-1220); impl.md pages, which say their content is not required by the spec, are counted inside each row (for example 64 rules in proc/other, 145 in eca).

## Contents

| File | What it is |
|---|---|
| [base.md](base.md) | base, req, ext, home and the v1 decl pages: object kinds, v1 `ext/decl.json` and `req/decl.json`, what v1 covered |
| [cmd-spec-impl.md](cmd-spec-impl.md) | the `aos` command pages, the spec layout pages and their checker `spec/.exec`, the code rules; no JSON size rule found |
| [proc-other.md](proc-other.md) | any-proc, kernel, hook, ns, peer; v1 `proc/decl.json`; kernel vs agent on the same words |
| [llm-webchat.md](llm-webchat.md) | the llm interface (an executable), the llm kernel, tooldef, webchat (browser and login) |
| [eca.md](eca.md) | eca agent, claude and eca-a2a extensions, eca kernel, `aos-eca-usage`; screen and real CLI needs |
| [agent-core.md](agent-core.md) | agent core, source S, mail, timer (v1 `timer/decl.json`, the prototype's rule numbers), goal |
| [agent-ext.md](agent-ext.md) | agent extensions: attention (has a dry-run `check`), wca, compact, image, tools-call, llm-self, aos-mcp |
