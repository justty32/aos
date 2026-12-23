This file lists where a live aos tree stores the address of a proc (read-only collection for tree-tidy-1223, 2026-12-23 ~09:15, after the peer/ and llms/ moves).

Shorthand: `L/`=proto9/lib, `T/`=proto9/tool, `X`=a proc root, `K`=a kernel root. "cmd" = how to change it on a live proc.

## 0. Found live now: stale addresses left by today's llms move
- 6 `eca/slot` files (repo-aos/alt; guanyu/ops, model-entry-se, smr, smr_ht, control_sender) say `held` at `…/root/kernel/procs/eca-kernel`, which does not exist (ops' slot: holder pid alive). Only argon's shows `llms/…`.
- Running processes still carry that path in argv (`eca-llm … --eca-kernel …`, e.g. pid 397639, started 08:46), though every `save.json` llm line read is new. Source of argv: `L/agent/eca/agentecaslot.py:105`, `L/agent/eca/ecallmslot.py:19`.
- `~/aos/peer/.src/eca-peer-{duet,manjaro}/agent/llm` still name the old eca-kernel.
- Watch is now live (llms/ peer/ moves and `~/aos/watch` exist; the older plan.md said not).

## 1. Inside instance folders
| file : key | points to | writer | read when | cmd | if stale |
|---|---|---|---|---|---|
| `K/kernel/registry.json` : `target`, `cwd` | source folder, work folder (`$AOS_HOME/…` folded; others absolute) | `L/proc/kernel/kernreg.py:12-13,163` | kernel start; used at each proc start (`kernlib.py:197,242`) | none: `kernel exec --like` new + rm (not confirmed beyond llms plan) | start fails (`kernlib.py:199-201`) |
| same : `env.*` (chores `AOS_CHORES_WINDOW/TREE/OUT`; alt has CLAUDE_CONFIG_DIR) | other procs, root, own log folder; **not folded** | `kernreg.py:163`, checked `kernenv.py:12-51` | proc start/wake | none (re-exec) | mail/out goes to old place |
| same : entry name + folder `K/kernel/procs/<id>` | the proc itself | kernel | kernel start | `kernel rename` (same kernel, proc stopped, `kernrename.py:33-46`) | |
| `kernel add` entry: symlink `K/kernel/procs/<id>` -> target | another proc | `kerncalls.py:135-137` | each lookup | rm + add | dangling link |
| `X/agent/save.json` : `llm[]` (`--eca-kernel K`, `aos req <llm proc>`, peer prompt lines) | llm kernel / llm proc / eca kernel / peer link | `L/agent/agentsave.py` (path folding `:15-33`) | read at start (`agent.py:56`); used from memory each call | `agent llm set` (`agentcalls.py:176-185`), whole line | call fails; eca-kernel: 30 s then exit 125 (llms plan) |
| same : `tools`, `hooks.*.target`, `cwd_set` | programs, work folder | `agentsave.py:23-32` (folds `$AOS_HOME` in llm[0], tools, targets, cwd_set only) | start; then each tool/hook | `cwd set` (`agentcalls.py:47-60`); tool/hook commands | not confirmed |
| same : `hooks.new_mail.mail_copy.argv[]` (user node) | butler proc | hook registration (not confirmed who) | each new mail | hook rm/add (syntax not confirmed) | copy goes nowhere (not confirmed) |
| same : `mail.box[].letter.from/to/orig.from`, `inbox[].from`, `answers` | past senders | `L/agent/mail/agentmail.py:275` | on reply (`:269-270`) | none | reply to old path fails |
| `X/agent/mail/meta.json`, `X/eca/meta.json`, `peer/meta.json` : `mapping` | install programs only (`$AOS_HOME`), no proc address | mail/eca/peer setup | each exec | - | - |
| `X/agent/mail/.exec`, `X/eca/.exec` | none: find own folder by `dirname $0` | | | | survives moves |
| `X/agent/timer/list.json` : `timers[].target/argv` | own peer link (`~/aos/peer/<m>/peer`), butler's `leave_ask`, chores `$AOS_CHORES_*` | `L/agent/timer/` (writer line not confirmed) | when due (`timerclock.py:75`) | `agent timer` rm/add | run fails; timer_failed hook on chores |
| `X/eca/slot` : `kernel` | eca kernel | `L/agent/eca/kernel/ecakslotfile.py:21` (from `eca-run:39`) | peek status; `agentecaslot.py:105` | none; removed when the CLI run ends | see §0; open screen retries old K (llms plan) |
| `X/eca/mcp.json` : `args[0]` | **itself** | `L/agent/eca/ecaargv.py:18-20` | rewritten at each CLI run; open screen keeps old | none needed | open screen's aos tools aim at old root (not confirmed) |
| `X/eca/a2a/settings.json`, `claude/settings-llm.json` | install programs only | eca screen/turn | per run | - | - |
| `X/eca/session.json` : `cli`, `session` | no path (`ecalib.py:48-60`); CLI-side conversation is tied to cwd (not confirmed) | | each turn | - | - |
| `X/llm/window.json` : `window` | alt | llm-setup or hand | re-read when changed (`L/llm/kernel/llmknconf.py:4,65`) | edit file | no notice mailed |
| `X/llm/conf.json` | symlink to `~/repo/llm_proxy/aos/conf.json`; no proc address seen | llm-setup | each start | - | - |
| `X/peer/conf.json` : `addr`, `root`, `window` | peer link, tree root, alt | `T/peer/peer-setup` (place fixed `:206,341`) | each peer run (`peerconf.py:43,72`) | edit, or rerun setup (hard-codes place) | report mail fails |
| `X/root/<node path>/agent/mail/.exec, meta.json` (port doors) | folder layout **mirrors this tree's proc names** (`root/repo-aos/alt`) ; wire names `peeraddr.py:4,32-83` | peer sync | each sync/mail | next sync republishes | letters to old names bounce (peer plan) |
| `user/attention/items/*.json` : `from`; `agent/mail_copy/copies.jsonl` : `from`; `webchat/sessions.json` : `from`; `llm/ledger`, `eca-kernel/ledger` : `from` | past callers | each part | display / accounting (reply use not confirmed) | none | history only |
| butler `leave.json` : `sailed.ports[].port` | peer link | `butlerleave.py` | leave run | - | record only; optional `leave-conf.json` `user` (`butlerleavestate.py:34-40`) and `translate.json` `translator` (`mailtranslate.py:28-31`) may hold paths; none seen live |
| `attention/conf.json` : `butler` | butler | hand | `L/agent/attention/meweb:40-49` | edit | none seen live |
| `agent/status`, `save.json` `groups[].reason`, `eca/steps/events.jsonl`, `log` | old paths as text (qwen4 still says llm-local) | | | | cosmetic |
| `X/.sock`, `ext/.sock`, `agent/.sock`, `mail/door/.sock` | own folder; >limit handled via `/proc/self/fd` (`L/base/req/aos_sock.py:22`); door `.sock` may be a pointer file (`mailput.py:156-168`) | made at start | each call | re-exec | copied socket is dead until restart |
| `K/kernel/pid` | a pid, not an address | | | | |

## 2. Environment variables (all fixed at process start; a move needs a restart of whoever holds them)
| var | set by | inherited by | survives a move? |
|---|---|---|---|
| `AOS_PROC_SELF` | `kernlib.py:20,218` | the proc | no; reset on start. Also used to find survivors (`kernold.py:161`) |
| `AOS_KERNEL` | `kernlib.py:218`; agents' tools `agentextkern.py:73-80`, `agenttools.py:72,82`; screens `agentecaopen.py:94` | proc, its tools, llm, tmux pane | no |
| `AOS_AGENT_SELF` | `agenttools.py:71,81`; screen `agentecaopen.py:101`; timers `timerclock.py:75`; meweb `:194` | tools, hooks, screens | no |
| `AOS_USER_KERNEL` | hand/`--env`; else walks up for `kernel/procs/user` (`T/lib/aos_tool/userask.py:20-31`) | tools | if given, stale |
| `AOS_LLM_KERNEL` | `kernel exec --env` (must be absolute, `L/base/req/aos_later.py:9-11`) | proc; llm line may name `$AOS_LLM_KERNEL` | no (kept in registry). Stale: guanyu/control_sender's `fsm-text` -> old `llm-proxy` (entry stopped; `control_sender/kernel/registry.json`) |
| `AOS_CHORES_WINDOW/TREE/OUT` | `--env` | chores' timers/hooks | no |
No `AOS_ROOT` variable found. `AOS_HOME` is the install, not a proc address. Kernel drops inherited `AOS_KERNEL/PROC_SELF/AGENT_SELF` (`L/proc/kernel/kernel:60`, `aos-boot:38`).

## 3. Name lookup that already exists
- `~/aos/peer/<m>`: hand/peer-setup symlink to the port; the stable address in conf, timers, prompts.
- `~/aos/mnt/<kernel>/<proc>` with `@real` link: p9ft view built from the live tree (`T/p9ft/tree.py:89-106`, `disk.py:13`); follows moves by itself; names still change.
- `kernel add` (link under a kernel, `kerncalls.py:135-137`): an alias; keeps an old path resolvable for calls (mail refuses a symlinked `.sock` below a receiver, `mailput.py:168`; alias for mail not confirmed).
- `userask.py:25-31`: nearest `kernel/procs/user` upward. `meweb:48`: child proc `butler`. `mailtranslate.py:31`: sibling `translator`.
- `aos-watch`: procs by id among direct children of the given kernel (`L/proc/watch/aos-watch:51-55`).
- Peer wire names = tree-relative proc names (`T/peer/peeraddr.py:32-83`).
- `butlerio.py:85-105`: derives root and short name from a path (display).
- Mail `--to` / put take absolute paths only (`agentmail.py:236-238`, `mailput.py:49`): **no name lookup for mail** found. No `aos-ls` program in `L/base/cmd`.

## 4. Hard-coded names / places
| file:line | fixed | override |
|---|---|---|
| `T/llm/llm-setup:31` (`:4-5`) | `llm-proxy` under top kernel | `--root` only; no name/kernel |
| `T/peer/peer-setup:206,341` | `peer-<machine>` under root | no (`--eca-kernel` only affects llm line, `:14,81`) |
| `L/proc/top/aos-top:46` | `<kernel>/kernel/procs/eca-kernel` | only the kernel argument / `AOS_KERNEL` (`:170`); broken for llms/ layout |
| `wf/tools/spec_zh_call.py:68-71` | `llms/…/api-proxy`, else `llm-proxy` | `SPEC_ZH_PROXY` |
| `wf/tools/spec_zh_call.py:82` | `repo-aos/…/main` as sender | `SPEC_ZH_FROM`, `AOS_AGENT_SELF` |
| `meweb:48`, `mailtranslate.py:31`, `userask.py:28` | names `butler`, `translator`, `user` | conf files / `AOS_USER_KERNEL` |
| `aos-boot:67`, `aos-shutdown:65`, `aos-top:170`, `aos-mount:77`, `p9ft:69` | `~/aos/run/root` | argument |
`proto9/src`, `proto9/install` scripts: no proc address hard-coded (docs examples only). No `repo-aos`/`chores` hard-code found in code.

## 5. Outside the tree
git-tracked matches of a broad pattern (`run/root`, `kernel/procs/`, `aos/peer|mnt`; thinking, proto8, *test* excluded) as files/lines: aos 101/233, aos-comp-wsl 18/41, aos-private 23/48, llm_proxy 1/1. Most are generic docs; untracked files: no hits.

Files naming a **concrete current-style address** (stricter pattern):
- aos: proto9/install/docs/05-eca-kernel{.md,.zh-TW.md}; proto9/lib/agent/butler/butlerio.py; proto9/spec/agent/eca/kernel/{impl/run,main-detail,queue}.md; proto9/spec/llm/kernel/queue.md; proto9/tool/peer/{README.md,docs/01-setup.md}; wf/HANDOFF.md; wf/progress/{doing-code,doing-eca}.json; wf/workflows/common/user.md; wf/workflows/dev-env/03-換機.md; wf/workflows/dispatch/aos-teams/{06-…/01-現況.md, 08-誰做什麼.md} (several are examples).
- aos-comp-wsl: .mcp.json; fsm-win-winhand/agent/system.md; wca-maigpt/ns.json (lines 2,3: webchat `.sock`, alt's mail door).
- aos-private, llm_proxy: none under the strict pattern (broad-pattern files: aos-private butler/, fable/, opus/, spec-translator/, tg/*; llm_proxy/AGENTS.md).

Broad-pattern lists for the other repos:
- aos-comp-wsl: .mcp.json, fsm-win-winhand/agent/system.md, maigpt-page/README.md, plan/win-{autostart,fsm-live,helpers,tree}-1222.md, wca-maigpt/{agent/system.md,ns.json}, win-autostart/{README.md,ensure-wsl}, win-fsm/{README.md,mailpump}, win-kernel/{README.md,aos_path.py,aosboot.py,aosmount.py,aosshutdown.py} (Windows items not examined).
- aos-private: butler/agent/{llm,system.md}, fable|opus|spec-translator/agent/llm, spec-translator/ns.json, tg/{README.md,butler-src,butler-system*.md,docs/*,setup.md,tg,tg-up,tg*.py,tgup-*.sh,tool/line_connect/.exec}.

Live config outside git:
- `crontab -l`: 4 aos-watch lines, `R=~/aos/run/root` and `R/kernel/procs/{llms,peer,repo-aos}`.
- `~/aos/watch/{root,llms,peer,repo-aos}.json`: notify address = `…/repo-aos/kernel/procs/alt`; `procs` keys are proc names (root: user; llms: api-proxy, api-local, eca-kernel; peer: manjaro; repo-aos: chores); `*.state.json` keyed by the same names.
- `~/aos/peer/{duet,manjaro}` links; `~/aos/peer/.src/eca-peer-*/agent/llm` (§0); `~/aos/mnt` is generated.
- `~/.config/systemd/user`: no hits. `~/.claude/settings.json`: no hits (`~/.claude-alt/settings.json`: no hits).

## Not confirmed
Who writes hook argv and timer list (line); effect of stale mcp.json in an open screen; whether a `kernel add` alias works for old mail addresses; CLI conversation tie to cwd; Windows side (skipped).
