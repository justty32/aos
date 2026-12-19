This is opus-B's review of fable.md and astra.md on the three layers: claims checked against spec and code, where they agree and differ, merged first steps, and what is left for the user.

# layers-1219 / review

← [layers-1219](README.md) | [brief](brief.md), [brief-2](brief-2.md), [fable](fable.md), [astra](astra.md)

Paths under `proto9/spec/` unless given. Every claim below was checked with grep.

## Checked and true

- fable §2: an llm kernel may have another llm behind a model name (`llm/kernel/main.md:55`, `impl/main.md:21`); 2 and 3 pass through (`main.md:156-158`); 5 in the standard one (`impl/main.md:81`). A plain kernel's `ext add` 「cannot take on anything else」 (`proc/kernel/main.md:26`). `env_set` + `ref()` exist (`tool/blueprint/aos_blueprint.py:61,120`); `blueprints/example/llm-kernel.py` already wires two agents to one llm kernel this way. `show`, `build`, `read` exist; `differs` is a word `build` prints, not a command. `build` never changes a running proc (`tool/blueprint/README.md:38`). Only `proc`, `base/req`, `base/ext`, `agent/timer` have `decl.json`.
- astra: `read` cannot recover a `ref`, only env names (`tool/blueprint/README.md:40`). Limits count only what is in the ledger (`llm/kernel/impl/main.md:69`). Queue numbers restart at each start (`llm/kernel/queue.md:13`). Full disconnect, not closing stdin, removes a queued call (`llm/kernel/main.md:134`).

## Wrong or overstated

**fable**
- `fable.md:12` "no spec change": true only for a policy by caller name (`llm queue` shows the given name). The task importance and urgency of 724 have no field in `llm call`; carrying it needs a new flag or a stdin key (`main.md:93`). `fable.md:57` "stated by the caller" therefore does not exist yet.
- `fable.md:49` "each agent needs the `--env`": one `--env` on the team kernel is enough; it is inherited downward (`proc/kernel/exec.md:80`).
- §2 as a whole: ecas (Claude Code CLIs, e.g. `main`) do not call an llm kernel at all; their llm is the CLI (`agent/eca/readme.md:7`). The stack governs only agents with an `aos req … llm call` line. Neither note says so.
- `fable.md:67` "`read` turns a running tree back into source": it drops refs, env values, and the llm line, tools, goals and timers changed after start (`aos_blueprint_read.py:3-9`). For gdb "back to source" that loses exactly the bindings.
- `fable.md:77` "keep `an.py`": it exists only at `/tmp/claude-1000/s/671661597345/scratchpad/token-cost/c5/an.py`, not in the repo; a reboot loses it.
- `fable.md:29` "opening an action = the trace": his 723 expand is static composition (a name → the steps it is made of). Trace is only the runtime half.

**astra**
- `astra.md:34` "keep the original `--from` intact" upward: the inner kernel's model line is a fixed program; `--from` is not forwarded behind a name. Needs a change.
- `astra.md:46-52`: the "binding map" has no consumer yet; it is a test of `read`'s blind spot, not yet a debugger.
- `astra.md:42` hard caps by reservation: a new policy, not described as such; fine as a later step.

## Agree / differ

Agree: stack at the service (llm call) interface, not the proc tree; `AOS_LLM_KERNEL` set by the level above; the inner level must hold its backlog itself (fable: inner `running` ≤ what the outer gives; astra: one outstanding dispatch); pass 5 back; compilers emit a blueprint a person reads; `build` reaches only new procs; scratch → `wf/tools/scratch` is the hand-made precedent.

Differ, really:
- **Accounting.** fable: each level charges its direct callers, as cgroups do; today's `--from` suffices. astra: one task ID and attempt IDs joined across ledgers, original caller kept. fable needs nothing new; astra needs a change to the llm call path.
- **Priority.** fable: by caller name first, caller-stated later. astra: per job, never from the proc tree or caller.
- **First compiler.** fable: form 3 (repeat sheet → tool + blueprint change). astra: form 1 with a source map, then a queue run.
- **Expand.** fable: one meaning (trace). astra: three (contract, plan, run), closer to 723.

## Merged first steps, smallest first

1. Copy `an.py` (and its `scripts.json`) from the scratchpad into the repo before it is lost.
2. Offline: `show` the existing `llm-kernel.py`, then `read` a tree built from it, and record that the refs come back as bare env names. This is astra's test of the gap; no new code.
3. Scratch tree, fake models: root → outer llm kernel; team kernel with `--env AOS_LLM_KERNEL` → inner llm kernel (model line `aos req <outer> llm call … --from team`, `running` max 1) → two fsm agents. Check: order at inner, 5 passed back, one ledger line per level. Then a short policy that reads `llm queue` and presses `move_to`. No spec or kernel change.
4. Form 3 sample: `an.py` sheet → one tool + one blueprint change, read by a person; next sheet shows whether that count fell. Keep the episodes behind it (astra).
5. Later: an importance/deadline flag on `llm call` (reuse attention's level and `--by`, precedent `nice`); a shared queue/limit interface for llm and eca kernels; `decl.json` for `proc/kernel` and `agent`.

## Left for the user

- **What "kernel" names** (fable Q1). 723 says it manages procs; 724 calls an llm-endpoint manager a kernel; the spec has both (`proc/kernel/main.md:7` "what starts it"; `llm/kernel/main.md:13` "A kernel manages resources and scheduling"). One family or two. His 724 wording leans to one; still his to say.
- **Should ecas' model traffic come under token kernels?** Today Claude Code ecas reach their provider directly; only eca-kernel slots govern them, and litellm belongs to llm_proxy.

Dropped: fable Q2 (whose trajectory first): a prototype on sub-agent transcripts may be built without asking (user.md 「做原型」); report it as narrower than 725. astra §4 (history vs written preference): settled by AGENTS rule 2 and fable's "compilers emit, a person reads"; the written rule holds until he accepts a change.
