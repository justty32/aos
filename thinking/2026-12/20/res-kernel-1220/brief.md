This is opus-B's fact brief for fable on how a proc finds the kernel that manages one of its resources: what exists, how it is found today, what breaks, what could carry the answer, precedents, edge cases, and the questions only he can decide; no design.

# res-kernel-1220 / brief

← [README](README.md)

Paths under `proto9/` unless given. Every file:line was checked 12-20 (HEAD 41062f3b8).

## 0. His words, and what the spec must not do

- 12-20, verbatim: 「eca-kernel那個也可以，我這邊拋磚引玉：因爲要管的資源很多，所以也有很多種kernel，所以我們不限制怎麼找，但建議少用環境變數，用設定檔或啥的都可以。」
- 12-20 earlier, when the window put `AOS_ECA_KERNEL` in his `~/.zshrc`: 「爲啥root kernel要有aos eca kernel」. Root itself never uses it; it was there only to be inherited. He chose to stop and fold this into the kernel family (`wf/progress/doing-eca.json:18-20`).
- 12-20 ruling (`thinking/2026-12/19/layers-1219/README.md`, 「他的裁決」): a kernel is a family, a proc that manages one resource for other procs; queue, limit and ledger are the shared interface; the proc kernel is the member whose resource is "proc".
- **Constraint for the plan: 「不限制怎麼找」.** The spec should not fix one finding method. It may fix what must hold whatever the method (e.g. how a proc or a person can tell which kernel manages its X, what happens when none is found). Env vars stay allowed, but 「少用」: not the recommended way.

## 1. Resource kernels that exist or are planned

| Kernel | Resource | State | Code / spec |
|---|---|---|---|
| proc kernel | procs (start, stop) | running everywhere | `spec/proc/kernel/` |
| llm kernel | model calls: `running`, `calls`, `in`, `out`, `sec`, `stdin`; tokens recorded, not enforced | running (llm-proxy) | `spec/llm/kernel/impl/main.md:41-73`, `lib/llm/kernel/` |
| eca-kernel | coding-CLI slots per CLI word; cpu/mem measured via systemd scope, judged only at the door | built, one instance in live tree, unused | `spec/agent/eca/kernel/readme.md:7`, `lib/agent/eca/kernel/` |
| attention (user kernel) | human attention | spec + code | `spec/agent/attention/as-attention.md:51`, `standard.md:11` |
| namespace (per kernel) | fs, net, ps, mem, cpu, env of procs a kernel starts | spec + code | `spec/proc/ns/main.md:13-37` |

- llm-proxy is one object that is both an agent and an llm kernel (`tool/llm/llm-setup:1-5,31`; `spec/agent/hook.md:18`), and it is itself an eca, so with a tree-wide `AOS_ECA_KERNEL` it would queue for eca slots (`thinking/2026-12/19/eca-kernel-1219/plan.md:99`).
- Shared code: `lib/base/aoslimit.py:1` (`LimitTable`, `:69`) is the `limits.json` table used by eca (`ecaklimit.py:6`), llm (`llmklimit.py:8`) and attention (`attention_limit.py:10`). Each keeps `limits.json` in its own folder: `K/eca-kernel/`, `L/llm/`, `U/attention/` (`spec/impl/std/limit/main.md:42-44`).
- Mentioned, not built: disk (`spec/base/cost.md:27`), token quota/understandability/determinism kernels (his, `wf/progress/later.json:40`), chrome-session traffic as an llm kernel (`thinking/quotes/aos-原話/第228段起.md:4`), a namespace kernel (`:19`), Claude account concurrency 20 (`第440段起.md:15`), per-account quota (none, `spec/agent/eca/kernel/impl/main.md:99`); his 「無數個kernel，層層疊疊」 (`第722段起.md:6`).

## 2. How each is found today

| Kernel | How a client finds it | Set by | Missing |
|---|---|---|---|
| proc kernel | `AOS_KERNEL`, abs path, set by the kernel on every exec (`spec/proc/kernel/main.md:54-56`); refused in `--env` (`lib/proc/kernel/kernenv.py:8`); a kernel and an agent drop the inherited one (`spec/proc/kernel/impl.md:38`) | the managing kernel, one level only | n/a |
| llm kernel | `$AOS_LLM_KERNEL` word inside the agent's llm line `S/agent/llm` (`src/fsm-text/agent/llm:1`), replaced at call time (`lib/base/req/aoslater.py:9-11`) | whoever starts: `exec --env` (`spec/llm/kernel/main-detail.md:55-58`) | line "cannot be called": error (`spec/agent/source.md:77-78`) |
| eca-kernel | `AOS_ECA_KERNEL` (`lib/agent/eca/kernel/ecakbase.py:11`), read by `eca-run:87`, `ecallmslot.py:16-18`, the screen slot | starter's env; install doc says export it in the shell that boots root (`install/docs/05-eca-kernel.md:19-24`, `spec/agent/eca/kernel/main-detail.md:18`) | **silently not counted** (`spec/agent/eca/kernel/main.md:33-35`; `eca-run:88-89`) |
| attention | `AOS_USER_KERNEL` (`tool/lib/aostool/userask.py:21`) | `exec --env` (`as-attention.md:51`) | — |

- Propagation: a child's env = the kernel's own env + its `--env` + `AOS_PROC_SELF`/`AOS_KERNEL` (`lib/proc/kernel/kernlib.py:177-178`); a kernel's `--env` is inherited "level by level downward" (`spec/proc/kernel/exec.md:80`); `--env` values are kept in `registry.json` and reapplied on restart. `aos-boot` drops only seven `AOS_*` names (`lib/proc/kernel/aos-boot:37-38`); `AOS_ECA_KERNEL`/`AOS_LLM_KERNEL`/`AOS_USER_KERNEL` pass through from the boot shell.
- Opt-out today: `--env AOS_ECA_KERNEL=` (empty value is accepted, `kernenv.py:13`; empty = absent, `main.md:33`).
- Not env: the llm kernel's own model list is a file with a lookup order, `X/llm/conf.json` then `llm/conf.json` in the source folder (`spec/llm/kernel/impl/main.md:13`). An agent's llm line is a file in its source (`spec/agent/source.md:34`), replaceable with `llm set` (`:78`); it may hold a literal path.

## 3. What breaks with env vars (observed or in spec)

1. **Bound to the boot shell.** The value lives in whatever shell ran `aos-boot`; once it was missed (`doing-eca.json:18`). Root carries a variable it never uses (his question).
2. **All or nothing per subtree.** Everything under the level is counted, llm-proxy included (`plan.md:99`); exemption = an explicit empty `--env` per proc.
3. **Silent bypass.** Unset `AOS_ECA_KERNEL` = not counted, no warning (`main.md:33-35`). Counting is voluntary: only those who ask (`:35`).
4. **Filtered away.** A namespace `env` list passes only listed names (`spec/proc/ns/main.md:100-104`; `main-detail.md:82` even `AOS_HOME`). The eca screen pane gets an allowlist (`lib/agent/eca/agentecaopen.py:20,88-91`): `AOS_LLM_KERNEL` does not reach it; `AOS_ECA_KERNEL` is added only while a slot is held.
5. **Does not cross a request.** Only argv and stdin are sent over req; a wca behind an llm kernel loses `AOS_AGENT_SELF` (`spec-zh/agent/wca/main.md:33`).
6. **Stale absolute paths.** Renaming leaves `AOS_PROC_SELF`, `.sock`, children's `AOS_KERNEL` on the old path (`spec/proc/kernel/rename.md:34`); stored `--env` values keep an old path across restarts.
7. **Invisible.** `aos-blueprint read` recovers only bare env names, not which kernel (layers-1219 `review.md`, `astra.md:46`): two trees that look the same can be bound differently.
8. **Shut-in procs cannot reach their managing kernel** even with the path: `spec/proc/ns/kernel.md:32,37` (gets `AOS_KERNEL`, cannot connect).

## 4. Places that could carry "my X is managed by K" (none does today)

| Mechanism | Where, who writes | Inherited? | Today names a kernel? |
|---|---|---|---|
| `exec --env` / `registry.json` | per proc, by the starter; kept by the kernel | yes, downward (`exec.md:80`) | yes (the only way) |
| `X/kernel/ns.json`, `exec --ns` | per kernel, applies to every proc it starts (`spec/proc/ns/kernel.md:22-28`) | a kernel below may have its own, only narrower (`:80`) | no; has mem/cpu and an `env` allow-list |
| `meta.json` | `X/meta.json`, aspect list, written by the running object (`spec/base/ext/main.md:64-82`) | no | no; a kernel registers its own aspect (`eca-kernel`: `spec/agent/eca/kernel/main-detail.md:12-14`): "I am an X kernel", not "my X kernel is" |
| `.decl` v1 | `X/.decl/*.json`, rewritten by X on each start (`spec/base/decl.md:111-118`) | no | no; `cost` kind `slot` says how many eca slots, not whose (`spec/agent/eca/as-eca.md:30`) |
| `.decl` new `{envs, requires, use}` | prototype only (`thinking/2026-12/20/decl-require-1220/README.md`) | no | no; a require could check "my X kernel answers" (inference) |
| source-folder files | e.g. `S/agent/llm`, `llm/conf.json` with instance-then-source lookup | source shared by instances | llm line can hold a literal path |
| `limits.json` | in the kernel's own folder | — | no; says what is allowed, not who is managed |
| `save.json` | not found in proto9 spec | — | — |

Nothing in the spec walks up the tree; `AOS_KERNEL` is the only upward pointer and covers procs only. fable 12-19 wrote 「A request does not climb the proc tree. A proc is handed its resource kernel by env, and a level that wants to judge hands down its own」 (`layers-1219/fable.md:34`), now contradicted by 「少用環境變數」; the progress entry floats 「沿 kernel 樹往上找」 as one example (`doing-eca.json:20`).

## 5. Precedents (brief)

- **Unix env pointers**: `DISPLAY`, `SSH_AUTH_SOCK`, `DBUS_SESSION_BUS_ADDRESS`; some fall back to a well-known path when unset.
- **Unix config files**: `/etc/nsswitch.conf` names, per kind of database, which sources answer in what order (closest to "per resource, which manager"); XDG order: user file, then system file; EditorConfig: walk up the folders, nearest file wins, `root = true` stops.
- **cgroups**: membership is kept by the system (`/proc/self/cgroup`), inherited on fork, one controller per resource; the process asks nothing, the system enforces. systemd: the unit file says `Slice=`.
- **plan9**: per-process namespace built by the parent, inherited on `rfork`; a service is a conventional name (`/net`, `/mnt/factotum`); a level `bind`s another server over the name for its subtree; `/srv` posts services; env is files (`/env`).

## 6. Edge cases

- **Nested trees.** A team kernel wants its own llm or eca kernel for its subtree (`fable.md:36-43`); with env one `--env` on it suffices. Other methods need a precedence rule (nearest wins? who may override?).
- **Several of one kind.** Two eca kernels share `aos-eca.slice` (`spec/agent/eca/kernel/impl/main.md:72`); one per account (`~/.claude-alt`) or CLI kind; one proc using two llm kernels (cheap, smart).
- **Not running / unreachable.** eca: new CLIs wait, then the turn fails (`main.md:110-112`); llm: line cannot be called; unset: eca silently uncounted, llm error. Whether "found nothing" means free or refused is today per kernel.
- **Exempt procs.** llm-proxy must not wait for an eca slot; the kernel itself, its own children.
- **Namespace.** Shut-in procs cannot see managing kernels (`ns/kernel.md:32`); env lists drop names (`ns/main.md:100-104`).
- **Rename / move / restart.** Absolute paths go stale (`rename.md:34`); stored values survive restarts.
- **Two machines.** eca-kernel is one per computer (`readme.md:7`); a CLI started for WSL on Windows (agy) is not measured (`impl/main.md:100`); peer trees (`~/aos/peer`) mean a proc on A may name a kernel on B, or a subtree moved between machines keeps a path that only exists on one.
- **Callers that are not procs**: a person's shell, a hook, a timer line; env does not cross req (§3.5).
- **Trust.** Asking is voluntary today; cgroups enforce from outside.

## 7. Questions only he can decide

1. **What must the spec fix, if not the method?** E.g. only that each proc can answer "which kernel manages my X" in one standard place (a command, a file), with the ways of finding left open; or nothing at all, each kernel family member says in its own page how it is found.
2. **Who decides a proc's kernel:** the proc's author (source), the level that starts it (parent, as env does today), or the kernel itself (a table of whom it manages, like cgroups)? Several may be allowed; then which wins.
3. **Found nothing:** free and uncounted (eca today) or refused (llm today), per kind or one rule for the family.
4. **Voluntary or enforced:** is a resource kernel something a proc asks (today) or something that must not be bypassable?
5. **Do env vars stay as one allowed way** for the existing three (`AOS_LLM_KERNEL`, `AOS_ECA_KERNEL`, `AOS_USER_KERNEL`) while a non-env way is added, or are they replaced?
6. **Scope of the first step:** eca-kernel only (to unblock step 8), or the whole family's spec page first.

Names any design introduces (file names, keys, commands) are his to approve.
