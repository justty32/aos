This file holds the ready-to-dispatch briefs of decl-all wave 1: one shared part every line reads, then the seven subtree lines in dispatch order.

# decl-all wave 1: line briefs

← [decl-fit0-1220](README.md)｜plan [fable](../decl-all-1220/fable.md)｜[review](../decl-all-1220/review.md)

Dispatch two or three at a time, in this order (cmd and base need the least fixture; proc is every kind's parent):

| Batch | Lines |
|---|---|
| 1 | decl-cmd-1220, decl-base-1220, decl-proc-1220 |
| 2 | decl-agent-1220, decl-llm-1220 |
| 3 | decl-agentext-1220, decl-eca-1220 |

After each batch the window runs `wf/tools/spec-zh gen` once on the English pages the batch changed (fix 3: the lines never run it, `proto9/spec-zh/.gen` is one shared file).

## Shared part (every line)

**Lead**: one opus lead, one sonnet per spec folder (≤60 turns each); the lead checks the cross table and every require's proof.

**Read**: the common rules; [writing-decl.md](../../../../proto9/spec/spec/writing-decl.md) (how requires are written: probe first, guarded negatives, optional items with a positive control, exact text in `envs`, words in argv, proof); [proto9/test/fit/README.md](../../../../proto9/test/fit/README.md) (the harness, builder interface, table format); `proto9/spec/base/decl.md`, `base/cmd/decl.md`; the line's inventory file under [decl-all-1220/inventory/](../decl-all-1220/inventory/README.md); fable.md §2 probe table (each probe is confirmed on the cross table, not trusted).

**Rulings that bind** (his words, 12-20): prose and checks coexist, what cannot be checked is read from prose (「說明文字和檢查可以共存。查不了的就看說明。」): no prose is cut. X fits only when every require exits 0 (「就是要全0才通過」): no expected-code field, no exceptions, a negative is guarded inside its own shell. The cost system is gone: nothing about cost.

**Each line owns**: its subtree's `decl.json` (or `decl/<page>.json` past 8 KB), the subtree readme.md rows for `decl.json` / `decl/`, `proto9/test/fit/tree-<subtree>.sh`, `proto9/test/fit/kinds-<subtree>.tsv`. Wave 1 writes read-only requires (R and F) only; `test/` is wave 2.

**Never edit**: `proto9/test/run`, `fit/fit.sh`, `fit/fit-test.sh`, `fit/fitlib.sh`, `fit/README.md`, another line's `tree-*`/`kinds-*`; `base/decl*.md`, `base/cmd/decl.md`, `lib/base/decl-check`, `declrun.py`, `declref.py`, `aos-inst`, `spec/spec/*.py`; the existing requires of `proc/decl.json`, `base/req/decl.json`, `base/ext/decl.json`, `agent/timer/decl.json` (add files beside them); `proto9/spec-zh/` (no `spec-zh gen`). Wishes for the checker or the harness go to the window.

**Fixture**: build every object in the line's `tree-<subtree>.sh` under the booted root `$R` (or as a path under `$W` for a format spec), register it with `obj`, and assert with `need` every optional word on the object built to carry it. Builders share one shell: prefix your own variables and functions; reuse core objects by name (`root`, `kernel`, `proc`, `agent`, `stopped`, `folder`), do not rebuild them. `fit` runs the full cross table (wave 0 timed it: far under 2 min), so every new spec is checked against every object of every line. Fakes only (`fake-llm`, the stub `claude` of `proto9/test/eca/peek-llm.sh`); never an agent round with a real model; a real-model fixture is `tree-real-*.sh`, opt-in, not in wave 1.

**A require our implementation fails**, or a rule the prose leaves open: the require is not bent and not committed; list it (spec file:line, what fails) in the line's report for the window.

**Done when**: `proto9/test/run <scratch home>` all pass, `fit` included: every new spec has at least one object that fits it, and the plain folder, the stopped agent and every other kind do not; `wf/tools/end-check` clean; pgrep the same before and after. Commit via commit-request; report DONE with the failing-rule list.

## The seven lines
Each brief adds only what differs from the shared part. "Inventory" = the file under `decl-all-1220/inventory/`; its §3 lists the problems for that subtree.

### 1. decl-cmd-1220 (batch 1; 2 sonnets; ~200 R+F)

- **Folders**: `base/cmd/` (except `cmd/decl.md`, frozen), `spec/spec/`. Inventory: cmd-spec-impl.md (§1 base/cmd, spec/; §3 b, c, e).
- **Objects** (`tree-cmd.sh`, paths): `aos-cmd` = `$H/bin/aos` (X is the executable; requires run `"$AOS_OBJ" help`, usage lines, exit 2 on wrong use); `spec-folder` = a small valid spec folder built under `$W` (and maybe `$SPEC/spec` itself).
- **spec/spec** gets one require: its own checker `.exec` run on `$AOS_OBJ` exits 0 (fable §1).
- **Not written**: `impl/` code rules (end-check has them), `aos decl` itself (its tests are the `check` harness).

### 2. decl-base-1220 (batch 1; 3 sonnets; ~245 R+F)

- **Folders**: `base/` top pages (main, main-metatable, call, call-help, call-abi), `base/req/`, `base/ext/`, `base/home/`. Inventory: base.md (§1, §3).
- **Existing** `base/req/decl.json`, `base/ext/decl.json` stay as they are; new requires go in `decl/<page>.json` beside them.
- **Level words** (fable §3, review): `base/req` and `base/ext` check X's top only; each level's own spec writes its words. Generic R rules a level gets (help 0, unknown word 2 guarded by the probe, `ext ls` 0, `hook ls` 0) are written by the level's own line, not here.
- **Objects** (`tree-base.sh`): `home` = `$H` (X is the home folder; F rules on its layout); reuse core `root`, `agent`, `proc` for req/ext rows. The unknown-word rule must be guarded (every kind exits 2 on it).

### 3. decl-proc-1220 (batch 1; 4 sonnets; ~140 R+F)

- **Folders**: `proc/` pages without a decl yet (cwd, log, pause, main-detail rules), `proc/kernel/`, `proc/hook/`, `proc/ns/`, `other/peer/` without a hub. Inventory: proc-other.md (§3 a: kernel vs agent on the same words; "Which peer rules could still be checked on ONE machine").
- **Existing** `proc/decl.json` stays; new requires beside it.
- **Probes**: kernel `X kernel ls`; hook `D hook ls` (proc/hook/main.md:58–60); ns `X/ns/list.json` parses (format, X a path). An agent carrying `kernel` rightly fits the kernel spec (as-kernel.md:16): the table lists it.
- **Objects** (`tree-proc.sh`): reuse core `root`, `kernel`, `proc`; add an ns list sample (path), a proc with a hook (`need` its `hook ls`), the peer port executable (X = the program; `help`, `ls`, `status`, bad `hold` without a hub).

### 4. decl-agent-1220 (batch 2; 4 sonnets; ~115 R+F)

- **Folders**: `agent/` top pages (ext, from, hook, hook-tool, park, source, timeout, tokens), `agent/main/`, `agent/mail/`, `agent/goal/` (timer is done). Inventory: agent-core.md.
- **Probes**: agent `X agent status`; mail `X agent mail ls`; source S: `meta.json` parses (X a path).
- **Objects** (`tree-agent.sh`): reuse core `agent`, `stopped`; add `source` = `$H/src/fsm-text` (path), an agent with goal set (`need` its goal word). Never `agent say`.

### 5. decl-llm-1220 (batch 2; 3 sonnets; ~160 R+F)

- **Folders**: `llm/` (the llm interface, an executable; its pages tooldef.md, media.md, image-gen.md), `llm/kernel/`, `webchat/` offline. Inventory: llm-webchat.md.
- **Probes**: llm kernel `L llm status`; the llm interface: run it with `help`; webchat `W webchat status` (has `offline`, main-queue.md:84–86); tooldef: the file parses (X a path).
- **First task**: confirm a webchat proc starts with no page and no browser (review fix 6); if it cannot, webchat stays prose and the line reports it.
- **Objects** (`tree-llm.sh`): an llm kernel on `fake-llm` only (never a real model list), `fake-llm` as the interface executable, tooldef samples (paths), W with no page. Nothing behind `send` (his ruling: webchat send side is prose only).

### 6. decl-agentext-1220 (batch 3; 5 sonnets; ~140 R+F)

- **Folders**: `agent/attention/`, `agent/compact/`, `agent/image/`, `agent/tools-call/`, `agent/llm-self/`, `agent/aos-mcp/`, `agent/wca/` (presence and file rules only). Inventory: agent-ext.md ("Extension-presence notes": what a check must find out first).
- **Probe**: a carried extension E: `X agent ext ls | grep -qx E` (attention also `U attention status`); guarded so an agent without E does not fit.
- **Objects** (`tree-agentext.sh`): one fsm-text agent per extension added (fake llm), each with `need` on its words; the core `agent` must not fit any of these specs unless it carries E.

### 7. decl-eca-1220 (batch 3; 4 sonnets; ~150 R+F)

- **Before dispatch**: eca-slot-1220 (eca-llm/eca-kernel) must have committed.
- **Folders**: `agent/eca/` (eca agent), `agent/eca/eca-a2a/`, `agent/eca/claude/`, `agent/eca/kernel/`. Inventory: eca.md (impl.md pages are 145 rules: not written).
- **Probes**: eca: `X eca help` has no own spec line (it rests on call-help.md:15); the line confirms eca is a level or picks another read-only probe (review fix 6). eca kernel `K eca-kernel status` (the prose leaves `eca-kernel` under "words starting with `eca`" open: report, do not bend).
- **Objects** (`tree-eca.sh`): an eca agent on the stub CLI of `proto9/test/eca/peek-llm.sh` (first on PATH, never a real CLI), an eca kernel. Rounds with a model wait for a `tree-real-eca.sh` on haiku (wave 3).
