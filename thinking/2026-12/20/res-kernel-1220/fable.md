This is (superseded 12-20, history only) fable's plan for the resource-kernel family: what the spec fixes about "which kernel manages my X", a recommended way to find it without env vars, the six questions settled or put to him, edge cases, and sized steps starting with what unblocks eca-kernel step 8.

# res-kernel-1220 / fable

← [README](README.md) | [brief](brief.md)

> Superseded 12-20: he threw this plan out and gave his own design (eca-llm asks the eca kernel named in the eca agent's llm line; see [README](README.md) "他的設計"). Kept as history only.


Cited lines checked at HEAD e23a0d5ed; the live tree was only listed; nothing was run. Paths are under `proto9/`.

## Summary

1. The spec fixes the answer and its visibility, not the method.
2. Recommended way: derive it from the proc's own path. The kernel for X is the nearest `kernel/procs/<name>` above the proc. aos already does this for attention (`spec/agent/attention/as-attention.md:56`, `tool/lib/aostool/userask.py:20-29`); the brief missed it.
3. Root then carries nothing. The live eca kernel already sits at `~/aos/run/kernel/procs/eca-kernel`, so step 8 needs no variable and no file.
4. Four of the six questions are settled by precedent. His: the recommended way, and how one proc opts out (§3).
5. I take back `layers-1219/fable.md:34` ("handed its resource kernel by env"): the level above still builds what its children see, by what it places under itself.

## 1. What the spec fixes, what it leaves free

Fixed for every kind (half a page, the family rule):

- **The answer** is one endpoint (the kernel's root) or none. The thing there carries the kind's word in `meta.json` `"ext"` (`eca-kernel`, `llm`); a client checks before asking, so a wrong proc at the place is an error.
- **The question is asked for an endpoint, not for a process env**, so a shell, a hook, a timer line or the far side of a request can ask it by naming X.
- **Three outcomes, never silent**: bound; none; bound but unreachable. Each kind's page says what none and unreachable mean for it.
- **Visible**: each client has a status word that prints the kernel it would use now and which way found it. For eca: the `slot:` line of `X eca peek status`, printed always (today only with the env var, `lib/agent/eca/agentecaslot.py:61`).
- **Nothing is put into a proc for the sake of its descendants** (his question about root).

Free: which ways a kind uses and in what order, file formats, whether a kernel keeps a table of members, whether asking is enforced. Env vars stay allowed. The rule recommends one order (§2); a kind's page may differ.

## 2. Recommended shape

A client of kind N, acting for endpoint X, takes the first hit:

| # | Way | Who decides | State |
|---|---|---|---|
| 1 | X's own file for that kind: one line, a path, or empty for none | the proc or whoever looks after it | new; precedent: the llm line `X/agent/llm`, `llm set` |
| 2 | The kind's env var; set but empty means none | the starter (`exec --env`) | exists; today empty means absent (`spec/agent/eca/kernel/main.md:33`) |
| 3 | The nearest `kernel/procs/<name>` going up from X, skipping X itself | the level holding the name | exists for attention |
| 4 | None | | |

Why way 3 is the normal one:

- **It is plan9's conventional name** (`/net`, `/srv/…`): a level puts something at the name for its subtree. In aos that place is the kernel's proc table `K/kernel/procs/` (`spec/proc/kernel/main.md:110-122`): `exec --name eca-kernel` puts one there, `kernel add` links one living elsewhere. The proc tree is the configuration.
- **It removes six of the brief's eight faults** (§3 there): no boot shell (1); an unbound proc shows `none` (3); allow-lists do not filter a path (4); it crosses a request, given X (5); derived at each use, nothing goes stale (6); `blueprint read` already recovers the proc tree (7).
- **It is about 25 lines**, shared by every kind.

Ways 1 and 2 are for exceptions, nearest to the proc first: a proc that must not wait (llm-proxy), or one pointed elsewhere. Way 1 changes without a restart; I found no way to change a registered proc's `--env` short of a new exec.

Alternatives, both within 「不限制怎麼找」:

- **A. A table per kernel level** (a JSON file beside `K/kernel/ns.json`: kind → path or null), walked upward, like `/etc/nsswitch.conf` plus EditorConfig. It can say none for a subtree and name a kernel under another proc id. Costs a file, keys, and a second place that can disagree with the tree.
- **B. Ask the proc kernel** (answered from its registry, as cgroups record membership). The base for enforcement. Costs a request per level; a shut-in proc cannot reach its kernel (`spec/proc/ns/kernel.md:32-37`); a non-proc caller has none to ask.

## 3. The six questions

1. **What the spec fixes.** §1. Settled by his words.
2. **Who decides.** Settled by plan9: the level above builds what its children see (way 3); a proc may rebind for itself (ways 1, 2). The author decides only which kind and name the program asks for, never a path, as `$AOS_LLM_KERNEL` in `src/fsm-text/agent/llm:1` does.
3. **Found nothing.** Settled by Unix: no quota configured is no quota; a configured one that is broken is an error. None means unmanaged: a gate kind (eca slots) runs free and says so; a provider kind (llm) has nothing to run on, today's error. Bound but unreachable refuses, as he accepted 12-19 (`spec/agent/eca/kernel/main.md:110-112`).
4. **Voluntary or enforced.** Settled by aos for now: one Linux account, rules only (鐵律 2); "K counts only those who ask" (`main.md:35`). Enforcement is namespace work (B plus `ns.json`), a separate line if he asks.
5. **Do the env vars stay.** Settled by his words: allowed, not recommended. They are way 2. The advice to export it in the boot shell goes (`install/docs/05-eca-kernel.md:19-24`, `eca/kernel/main-detail.md:18`).
6. **Scope of the first step.** Sequencing, not direction: eca only, with the family rule written at the same time.

**要他裁**

- **(a) The recommended way.** Way 3 by conventional name (recommended; no new file); or A, a table file per level (his 「設定檔」 read literally; one more thing to keep in step with the tree); or both. Consequence of way 3: every eca under a kernel that has a proc named `eca-kernel` is counted without opting in, the window `main` included.
- **(b) How one proc opts out.** Way 1, an own file (recommended; a new file name; no restart); or only the empty env var (no new name; that proc needs a new exec). Decides whether llm-proxy can be exempt at step 8 without being started again.
- **(c) Small: should `aos-boot` drop** `AOS_LLM_KERNEL`, `AOS_ECA_KERNEL`, `AOS_USER_KERNEL` from the boot shell, as it drops seven others (`lib/proc/kernel/aos-boot:38`)? Yes ends fault 1; a tree relying on the boot shell for them breaks until it uses `--env`, which the live tree's agents already do.

## 4. Edge cases

- **Nested trees.** A team kernel with its own `eca-kernel` serves its subtree; nearest wins.
- **Stacking.** An inner kernel answering to an outer one is a client too. Hence "skipping X itself": going up from `K/kernel/procs/eca-kernel`, the first candidate is itself.
- **Several of one kind.** Different names at one level (`llm`, `llm-cheap`); the client says which name, the kind's word by default. Per-account eca kernels are a second name, later.
- **Kernel down.** The instance folder stays when the proc stops, so the walk finds it: unreachable, new CLIs refused. **Once the live tree is bound, a stopped eca kernel stops every eca turn, `main` too, and `main` cannot then start it.** The refusal line must give the shell command that starts K and the way to opt out.
- **Namespace.** No env involved. A shut-in proc sees a sibling's instance only when its list names it (`ns/kernel.md:32`); unlisted, it sees none and runs free. A hole for a gate kind; the eca page should say the level lists the kernel's root.
- **Added procs** (`kernel add`) live elsewhere, so the walk finds nothing: way 1 or 2.
- **Two machines.** The walk is local, which fits "one eca kernel per computer"; a moved subtree resolves again where it lands. A kernel on machine B is a peer port under the name; a measuring kind counts such a client without measuring it, as with agy.
- **By hand.** `aos-eca-run` in a shell has no `AOS_AGENT_SELF`: env or nothing, as now.
- **The screen pane.** The agent resolves K and passes it in the pane's env (`agentecaopen.py:91`): a handoff to its own child, like `AOS_KERNEL`. It stays.
- **The walk goes to `/`**, as attention's does.

## 5. Steps

| # | What | Size |
|---|---|---|
| 1 | One shared function in `lib/base`: for (X, name, env name, own file) return the endpoint or none, and the way. The eca readers call it (`eca-run:87`, `ecallmslot.py:18,25`, `agentecaslot.py:61,81`). The `slot:` line always prints kernel and way. Way 1 only if (b) is yes. | about 80 lines, half a day |
| 2 | Spec: the family rule; eca `kernel/main.md:28-35`, `main-detail.md:16-18`; install doc 05, handbook; spec-zh by the tool. | half a day |
| 3 | Scratch tree, fake CLI: `eca-kernel` under root is counted with no env; a team's own is nearest; empty env or own file is not counted and status says why; no kernel anywhere behaves as today; K stopped fails the turn with the message; env beats the walk; a wrong proc at the name is refused. | half a day |
| 4 | **eca-kernel step 8**, by the window on his word: reinstall, nothing to set. Decide whether llm-proxy and `main` are exempt; stop K once on purpose. | window |
| 5 | attention: `userask.py` uses the shared function. | 20 lines |
| 6 | llm: the llm line without `AOS_LLM_KERNEL`. Needs a new replaced word or a conventional name (the live one is `llm-proxy`); his when reached. Per-proc `--env` is fine until then. | 1 day |
| 7 | If (c) is yes: `aos-boot` drops the three names. | 1 hour |
| 8 | Later: A when a case needs it; enforcement if he asks. | not sized |

## 6. New names, each needing his approval

| Name | What |
|---|---|
| the rule "the proc id is the binding" | clients look for `eca-kernel` (already approved as a proc name); `user` already is for attention |
| `lib/base/aosnear.py`, `near` | the shared lookup |
| `X/eca/kernel` | way 1 for eca; only if (b) is yes |
| `own`, `env`, `above`, `none` | the way, printed after the kernel's path on the `slot:` line |
| `spec/proc/kernel/family.md` | the family rule page |
| env var set but empty | changed meaning: none, look no further |

Not checked: socket path length in a deep tree; Windows.
