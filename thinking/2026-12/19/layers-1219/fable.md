This is fable's answer to the four questions on the user's three layers of aos (segments 723–726): where the layers fit what exists, how kernels stack using what is already there, what gcc and gdb are, and the two questions left for him.

# layers-1219 / fable

← [layers-1219](README.md) | [brief](brief.md), [brief-2](brief-2.md)

Read: segments 722–726, README, both briefs, and the spec pages and READMEs named below. I ran nothing: §2's stacking is read from the spec, not tried.

## Summary

1. The layers hold. One reading joins them (mine, not his words): **fold = give a composition a name; expand = open it.** Layer 1 does it to declarations, layer 2 to a subtree, layer 3 to behaviour over time.
2. His 724 example needs no spec change: a second llm kernel inside the team, its model names pointing at the outer one. What is missing is a policy program, not a mechanism.
3. gcc exists in small: `aos-blueprint`. Forms 2 and 3 should be front ends that emit a blueprint. Build the layer-2 sample first (my guess: a day), then form 3.

## 1. Do the layers hold

| His words | What exists | Fit |
|---|---|---|
| Layer 1: path addressing, few fixed things | base: objects, seven operations, metatable | Fits |
| Expand and fold | `aos decl X` (expanded) against `--claims` (folded); `help` level by level | Fits for declarations; nothing opens an action into the actions it is made of |
| View; shared view = consensus | View = some of the interfaces an object includes; consensus = an interface both sides name | Fits; one tool, `p9ft --view` |
| Layer 2: proc, source, kernel, user as agent | `proc`, `kernel exec` on a source folder, `src/human` | Fits |
| Kernels stack, each managing its resource | Proc kernels nest for lifetime only; the llm kernel and eca-kernel manage a resource but are not proc kernels | One word, two things (§4) |
| Layer 3 | `aos-blueprint`; the rest is hand work | No spec, and none needed: it is tools (his 385) |

Decided here:

- **"X fits interface I" has one meaning**: I is in `aos decl --claims X`. Views select by it.
- **Opening an action** needs no new mechanism: for a running thing it is the trace of the calls it made (§3).
- Layer 3 rests on five interfaces: req, ext, proc, proc/kernel, agent. The last two have no `decl.json`; they come before a compiler that claims to build on common interfaces.

## 2. Stacking kernels

**How a request travels.** Decided by plan9: a parent builds what its children see. A request does not climb the proc tree. A proc is handed its resource kernel by env, and a level that wants to judge hands down its own.

```
root (kernel)
├ llm-proxy            token quota; the real endpoints
└ team (kernel)
   ├ llm               a second llm kernel; behind each model name:
   │                   aos req <llm-proxy> llm call --model …
   └ agents            started with --env AOS_LLM_KERNEL=<team's llm>
```

A call waits in team's queue, goes on to llm-proxy, waits there, then goes out. That is 724. The spec has every part: another llm behind a model name; 2, 3 and (in the standard one) 5 passed back unchanged; `exec --env`. A blueprint can write it now (`env_set` with `ref()`).

Three things to know:

- **Each agent needs the `--env`.** Without it, it inherits what team's own env holds, the outer one, and skips team.
- **Team's `running` limit must not exceed what llm-proxy gives team.** Otherwise calls pile up in the outer queue, where team's order no longer holds.
- **Team itself carrying `llm`** works today only if team is an agent: a plain kernel's `ext add` 「cannot take on anything else」. That line can go when someone needs it.

**Accounting.** Decided by Unix (a parent accounts for its children; cgroups sum by subtree): each level charges its direct callers and names itself upward. llm-proxy's ledger shows one line a team; team's ledger shows inside. This is today's `--from`: self-reported, a guard against mistakes.

**「一句話的事」.** The llm kernel already splits mechanism from policy. Queue, `hold`, `go`, `drop`, `move_to`, `limit`, ledger and `before_call` are mechanism. Ordering is policy: a program that reads `llm queue` and presses `move_to`. A special kernel is a standard one plus that program, and that program is what one sentence can produce.

- **Importance is stated by the caller** (as with `nice`, and as attention does with level and deadline); the policy may override it by a table of names. The first sample uses names only.
- **Smallest sample**: in a scratch tree, the picture above with a fake llm at the bottom and a twenty-line policy that moves one `--from` ahead. No spec or kernel code changes.
- **Next**: the eca-kernel has `queue`, `limit`, `move_to`, `drop` too. Written once as an interface (declaration + page + shared program), each resource kernel includes it at its own word, and one policy can drive any of them.

## 3. Layer 3: gcc and gdb

| C | aos | State |
|---|---|---|
| The common standard | The interfaces in decl form | 3 of the 5 |
| The upper language | A blueprint: `proc()`, `src()`, `ref()` | Exists |
| The compiler | `aos-blueprint build`; `show` prints what it would do; `read` turns a running tree back into source | Exists, not installed |
| make | `build` fills only what is missing; can be rerun | Exists |
| gdb | Stop: `agent ctl pause`, `before_` hooks. Look: `history`, `state`, ledgers. Back to source: `read`, and `differs` from `build` | Parts; no one command, no trace |

**Decided by how compilers are built** (many front ends, one middle form): forms 2 and 3 emit a blueprint, or a change to one, and never act on the tree. A person reads it, `show` says what it would do, `build` does it. Every compiler's output is then readable and stoppable.

Form 3's targets are already blueprint words: a function hardened into a tool is `src(tools_add=…)`; a sentence in the system prompt is `src(system=…)`; one more agent is one more `proc()`. `build` never changes what is already running, so a recompile reaches new procs only.

**First sample of a compiler: form 3.** Its source exists, and one run was made by hand on 12-19 (124 sub-agents' transcripts in, three tools out).

1. Keep `an.py` (counts repeated work across transcripts, no model) as a tool that prints a repeat sheet.
2. One agent turns one line of the sheet into a tool folder plus a blueprint change; a person reads it.
3. Next week's sheet is the test: did that line's count fall? This is his 722: run several times, count how often the need is met.

Step 2 folds a repeated run of calls into one name. gdb goes the other way: it opens a running agent into the calls it made. Agents that are not eca can write that trace now (a notify hook on `tool` and `llm`, per `agent/tokens.md`). An eca's calls are only in the CLI's own transcript, so the sheet needs two readers and one line format.

Form 2 comes later: judging its output needs him each time. Form 1 is done once the blueprint tool is installed.

## 4. Left for him

**1. What "kernel" names.** In 723 it manages procs; in 724 it manages API requests. The spec has both under one word, with no interface in common.
- A. One family: a kernel is a proc that manages a resource for other procs; queue, limits and ledger are the shared interface; the proc kernel is the one whose resource is running procs. `proc/kernel`'s pages change.
- B. Two families: `kernel` stays "what starts procs"; the resource ones share an interface under another name. Nothing existing changes; 724 then uses the word more loosely than the spec.

**2. Whose trajectory form 3 compiles first.** He said the user's history with agents. Without an answer I start with A.
- A. Sub-agents' transcripts → tools. Narrower than what he said, but the result can be counted.
- B. His own exchanges with the windows → lines in settings and prompts (done by hand into `user.md` today). What he said; the only test is whether he has to correct the same thing again.
