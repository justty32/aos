This is part 2 of the briefing for fable and astra on the user's three layers of aos: layer 2 (stacked kernels), layer 3 (aos's gcc/gdb), and the facts that do not fit (collected 12-19 by four sonnet readers, put together by opus-B).

# layers-1219 / brief, part 2

← [layers-1219](README.md) | Part 1: [brief](brief.md) (rulings, layer 1).

## 3. Layer 2: proc, kernel, agent; kernels stacked

**Spec** (`proto9/spec/proc/`):
- proc = a runtime instance; answers `ctl stop`, `state`, `log`, `help` (`main.md:7-60`; `decl.json`). Unknown words get exit 2.
- req = endpoint + argv + stdin → reply + exit code (`spec/base/req/main.md:11-25`). exec runs a file or its metatable on the caller's side; req needs the target running (`spec/base/call-abi.md:24-37`). A folder whose `.exec` starts a proc is the "source" side; `kernel exec` runs it.
- kernel = 「what starts it」; domain `kernel` (`exec`, `kill`, `add`, `rm`, `ls`, `procs`); instances at `X/kernel/procs/<id>` (`kernel/main.md:7-122`). `procs <id> <argv>` forwards a request **down** to a child's sock; 127 if not found (`:101-106`).
- **Nesting is already spec'd**: 「A kernel can itself be started by another kernel with exec, becoming a proc under it」 (`kernel/main-restart.md:97-104`); its procs get its endpoint as `AOS_KERNEL`; stop and wake cascade 「level by level downward」. 「A running kernel is a proc like any object」 (`kernel/main.md:22`). An agent can carry the kernel domain (`ext add kernel`, `kernel/as-kernel.md:11-21`). `exec --env` inherits downward (`exec.md:80`).
- agent = a proc holding model, conversation, tools, hooks (`spec/agent/readme.md:7-17`). **User as agent**: `proto9/src/human/` is an agent source whose llm is `human-llm --mode ack`; its system prompt says a human is behind it.

**Live (seen through `~/aos/mnt`, read-only)**: root kernel (`aos-kernel ~/aos/run`) → `repo-aos` (a plain kernel from `src/kernel`) → `main`, `fable`, `astra`, `opus`, `argon`, `fsm-claude`, `spec-translator`; root → `user` (the human agent carrying `kernel`) → `butler`, `tg`; root → `llm-proxy`, `peer-comp-wsl`. Depth two. Kernel code only sets/strips env; no parent forwarding (`proto9/lib/proc/kernel/kernenv.py:6-8`, `kernlib.py`).

**Resource "kernels" beyond cpu/mem** (all three share one limit table pattern, `proto9/spec/impl/std/limit/`, exit 5 = blocked):
- **llm kernel / llm-proxy**: 「the kernel of the llm domain」; schedules model requests; 「It does not manage procs and has none of the `exec`, `kill`, `ls`, or `procs` commands」 (`spec/llm/kernel/main.md:11-15`). Ledger line per call at `L/llm/ledger/<date>` with `from`, `model`, `in`, `out` (`tokens.md:16-24`); 「Usage is recorded, not enforced」 (`tokens.md:40`). Optional limits in `limits.json`; `who` matches `--from`, 「self-reported」 (`impl/main.md:99`). Behind a model name may sit another llm kernel; its 5 is passed back unchanged (`impl/main.md:79-81`). llm-proxy is an eca with `ext add llm`, working in `~/repo/llm_proxy`; litellm is its business, not ours.
- **eca-kernel**: one per computer; a slot = one open `take` request; FIFO; measures cpu/mem per slot; no exec/kill (`spec/agent/eca/kernel/readme.md:7`; `proto9/install/docs/05-eca-kernel.md`). Ledger `K/eca-kernel/ledger/<date>`. Reached by `AOS_ECA_KERNEL`; without it, not counted. Code committed, waits for reinstall.
- **attention**: a queue in front of the user node: rejects by a standard, counts reading cost, hands out small batches; never asks a model (`spec/agent/attention/readme.md:7-9`). Order: level high/normal/low, then `--by` deadline, then fewer chars, then first come; 「does not depend on who sent the item」 (`standard.md:69-80`).
- Also: `spec/base/cost.md` (`.cost` = a claim of per-call cost), `spec/agent/tokens.md` (agent keeps last and total usage; 「No per-call ledger」, `:60-64`), `proc/ns` (mem/cpu caps via systemd and bwrap).

**How a request travels today**: the agent's llm line runs `aos req <llm kernel> llm call … --from <agent>`; the endpoint is a path or `$AOS_LLM_KERNEL` (`spec/agent/main/llm.md:21`). Live: `fable` calls `~/aos/run/kernel/procs/llm-proxy` directly; `repo-aos`, its kernel, is not on the path. Accounting = each resource kernel's own append-only ledger, after the call.

## 4. Layer 3: aos's C, gcc, gdb

**Close to the three forms:**
- Form 1 (python lib for layout): `proto9/tool/blueprint/` (`aos-blueprint`: a tree as a short Python script; view, build, read back; examples in `proto9/blueprints/`); `proto9/tool/lualib/` (`aos.lua`: a Lua table → a plain, tool or agent folder). Blueprint is not installed, by design (`README.md:1`).
- Form 2 (natural language → network): nothing. Nearest: `thinking/2026-11/23/org範本與templates分層-1123/` (org templates).
- Form 3 (history as source): nothing automatic. Sources that exist: `X agent history` (read/write/summarize, `spec/agent/main/ctl.md:72-88`) and `agent system`; eca transcripts sit in the CLI's config folder, aos does not copy them (`spec/agent/eca/claude/session.md:11`); `X/eca/usage.jsonl`, 「the agent does not read it」 (`spec/agent/eca/ledger.md:23`); the llm and eca-kernel ledgers; the user's own words, archived verbatim with a search tool (`thinking/quotes/`, `proto9/tool/quotes/quotes`). Today the "history → config" step is done by hand: windows write his corrections into `wf/workflows/common/user.md` and AGENTS.md.
- **token-cost-1219**: 124 sub-agents (12-15…19) redid install-into-scratch 55×, pgrep 51×, size checks 119×, wrote 274 one-off scripts (`04-process.md:7-32`). That became `wf/tools/scratch`, `codemap`, `end-check` the same night (`harden.md:13-20`). His trigger: 「考慮未來的那種，愈用愈順手的可能，也就是一些重覆性的的工作可以固化成程式或工具……」 (`harden.md:7`). The proposed loop (weekly repeat sheet from `an.py`, 3+ agents in a week → tool or role-card line, unused a month → removed; `harden.md:38-43`) is not built.
- **Older**: proto8 had `aos-gdb` (breakpoints on a live agent from a Python REPL, `proto8/lib/aos/apps/gdb/README.md`); the 11-19 threads `thinking/2026-11/19/aos-vs-c-1119/`, `aos-compile-庚/`, `aos-gdb-1119/`; `thinking/2026-11/07/evolve-design/` (every function keeps a ledger, a reviewer improves one function at a time: the nearest RSI design). proto9 has no compile or gdb.

His older words on compilers, trajectories and the company: [brief §2](brief.md).

## 5. What is missing / contradictions (facts only)

1. No spec term for fold, expand, view or consensus. Nothing shows an action as the actions it is made of.
2. The llm kernel and eca-kernel are called kernels but are not proc kernels: no `exec`, `kill`, `procs`; attention is a domain on the user node, not a kernel. His example stacks two resource kernels; the spec stacks proc kernels.
3. Proc kernels nest only for lifetime (start, stop, wake, env). No spec lets a kernel admit, queue or charge a child's request; `procs` forwards down only.
4. Requests skip the kernel tree: agents reach llm-proxy and eca-kernel by absolute path or env var, siblings of `repo-aos` under root. The only resource stacking is llm kernel behind llm kernel by model name (a call chain, 5 passed back).
5. Accounting is after the fact and self-reported (`--from`); usage is 「recorded, not enforced」; limits can be overshot by calls in flight (`impl/main.md:69`).
6. attention orders by the level and deadline the sender writes on the item, not by who sent it; no kernel knows a task's importance or urgency.
7. .decl v1 and the eca-kernel are committed but not installed; the live tree runs pre-v1 decl.
8. History is split across the CLI's config folder, `agent history`, three ledgers and the quote archive; no format or reader joins them, and the agent spec says the eca ledger is not read by the agent.
9. He frames gcc/gdb as built on chosen common interfaces, but only four interfaces exist in the new form (`base/req`, `base/ext`, `proc`, `agent/timer`).
