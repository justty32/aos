# Proc and agent usage survey

## 1. What is counted, and in what unit

- Agent: `in`, `out`, `cache_read`, `cache_write`, `fresh`, and `ctx` are token counts. `ctx` measures input on the last trip; `turns` counts model round trips in one call. `calls` counts exit-0 calls with readable replies; `known` counts those with valid usage. The `llm` event includes elapsed `sec`, possibly fractional. `proto9/spec/agent/tokens.md:10-34,52-58`.
- Namespace: `mem` (bytes) and `cpu` (CPUs, not CPU-seconds) are process-tree ceilings, not sampled usage. `proto9/spec/proc/ns/main.md:91-96`; `proto9/lib/proc/ns/nslist.py:42-52`.

## 2. Where it is stored

- Agent: `self.usage` holds `last` and flat counters; `total` is assembled for output. The code mentions `save.json`; the spec says usage carries on from the instance. No usage in history or built-in per-call ledger. `proto9/lib/agent/agentusage.py:39-61`; `proto9/spec/agent/tokens.md:16,34,60-64`.
- Namespace: `P/ns/list.json` holds merged config as one JSON object plus newline, read-only inside. Spec example: `{"fs":{"ro":["/data/ref"],"rw":["/data/out"]},"net":"off","mem":"2G"}`. `proto9/spec/proc/ns/main.md:39-43,150-157`; `proto9/lib/proc/ns/nslist.py:192-194`.
- Kernel: registry list and state are saved by default; disk path and format are deferred to kernel main. `{"registry":"off"}` in `X/kernel/conf.json` makes both memory-only and leaves old registry files untouched. Read once at startup. `proto9/spec/proc/kernel/registry.md:7-33`.

## 3. Counters, gauges, and restarts

- Agent totals never decrease: `calls`, `known`, `in`, `out`, and optional cache/fresh sums, which appear when first reported validly. Totals survive restart; no reset command or day roll-over. `last` is a replaceable sample; `ctx` (fallback `in`) roughly tracks conversation size. Missing usage, `clear`, and `compact` can leave `last` unknown. Successful compact calls count in total but do not set `last`. `proto9/spec/agent/tokens.md:27-48`; `proto9/lib/agent/agentusage.py:34-50`.
- Namespace ceilings are fixed during a run. `start`, `wake`, and wake on kernel restart reread lists and rewrite the record. A start without a namespace removes it. `proto9/spec/proc/ns/main.md:18-24,150-157`; `proto9/spec/proc/ns/kernel.md:48-54`.
- Proc `id` identifies a registration under kernel X; P is `X/kernel/procs/<id>`. The same registration can start or wake again, including after kernel restart with saving on. With saving off, restart forgets registrations, but unknown instance folders remain and new IDs avoid them. The spec mentions an old instance path after `rename`. `ls -j` does not require a PID, start time, restart count, or per-launch ID; extra fields are allowed. The ID does not distinguish launches; these sources establish no run identifier. `proto9/spec/proc/kernel/ls.md:30-44`; `proto9/spec/proc/kernel/registry.md:11-17,26-33`; `proto9/spec/proc/ns/kernel.md:7,15-16,69-70`.

## 4. Limits and enforcement

- Agent accounting sets no budget or queue; invalid/missing usage does not reject a reply. `proto9/spec/agent/tokens.md:10-16`.
- Namespace: `mem` takes positive integer bytes or `K`/`M`/`G` strings (binary multipliers); `cpu` takes a positive number. Use absolute `exec --ns` paths or shared `X/kernel/ns.json` (not applied to added procs). The smaller ceiling wins. Invalid or unsupported lists reject launch with nonzero exit and English stdout, not a queue. Failed `exec` gets no ID; failed wake on kernel restart leaves it sleeping. CPU is throttled; memory allocation is refused or a process killed (no fixed exit code). Linux uses delegated cgroup v2 (other processes can continue after OOM); Windows uses job objects. `proto9/lib/proc/ns/nslist.py:15-16,42-52,85-89,169-172`; `proto9/spec/proc/ns/main.md:91-96,133-140`; `proto9/spec/proc/ns/kernel.md:9-27,48-65,74-76`; `proto9/spec/proc/ns/impl.md:26-28`.

## 5. Read interfaces

- `X agent tokens`: TAB-separated `last IN OUT` and `total CALLS IN OUT`, optional cache/fresh and last-only turns/ctx. `-` means unknown; a third line counts calls without usage if any. `-j`: one JSON line with raw `last` or null and `total` (`calls`, `known`, `in`, `out`, optional sums). The `llm` event carries `agent`, `sec`, optional raw `usage`, and `compact: true` for compact calls. `proto9/spec/agent/tokens.md:36-58,66-81`; `proto9/lib/agent/agentusage.py:34-66`.
- Kernel `ls -j`: one JSON object per proc, sorted by ID: `id`, `kind` (`exec`/`add`), `status` (`running`/`stopped`/`sleeping` or `added`), `target`, optional `cwd`, `log`, and `env` names. Optional `ns` lists paths (shared first); read `P/ns/list.json` for contents. `ns` accepts no requests. `ls -l` columns are deferred to kernel main. `proto9/spec/proc/kernel/ls.md:9-44`; `proto9/spec/proc/ns/kernel.md:56-60,103-106`; `proto9/spec/proc/ns/main.md:157`.

## 6. Add, subtract, and snapshots

- Agent adds under lock and copies the record under lock for reads. `calls - known` counts missing usage, not a change over time. No time-point diff is exposed. Namespace merge takes minimum ceilings. Kernel `ls -j` is not saved; pages can shift between reads. `proto9/lib/agent/agentusage.py:39-66`; `proto9/lib/proc/ns/nslist.py:169-172`; `proto9/spec/proc/kernel/ls.md:28-44`.

## 7. Quirks

- Whether `in` includes cached input varies by provider. Invalid extras stay in raw `last` and events but are ignored in sums/text. With no known usage, JSON has numeric totals while text shows dashes. `proto9/spec/agent/tokens.md:10-25`; `proto9/lib/agent/agentusage.py:13-29,41-66`.
- Nested Linux limits can use sibling cgroups outside the outer limits. `proto9/spec/proc/ns/impl.md:30-32`.
- The standard implementation index lists only `limit/`: cost decisions, `limit`, `limits.json`, block exit 5, broken tables and alternatives. These choices are not spec requirements. `proto9/spec/impl/std/readme.md:7-17`.
