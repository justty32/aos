Collected facts for sandboxing the wca agents test and test-2 (two sonnet collectors, summarized by the opus coordinator); input for the design.

# 01 Collected facts

← [README](README.md)

Line wca-sandbox-1221, 12-21. Sources: proto9 spec and code at HEAD d319899c3, live tree read-only, probes on this WSL. Paths: K = `~/aos/run/root/kernel/procs/webchats-maigpt`, W = `K/kernel/procs/webchat`, T = `K/kernel/procs/test`, S = `~/repo/aos-comp-wsl/wca-maigpt` (source folder of test).

## Live state

- K is a plain kernel, no `K/kernel/ns.json`. `kernel ls -l`: `test` and `webchat`, both running, `cwd: null`, no `ns`, no `env`, no `log` in `registry.json`.
- T: ext `agent, wca`; `T/agent` ext `llm-self, compact`. Everything (history, system, llm, tools, hooks, `cwd_set`, mailbox) is in `T/agent/save.json` (112 KB, written live at 09:27: someone is using test). `T/wca/session.json`: W session `s7`.
- `aos req T/agent llm` = `$AOS_HOME/bin/aos-webchat-llm <W> --model "GPT-6.1 Sol"`; `llm timeout` = 900 s (set). Note: the verb goes to `T/agent`, not `T`.
- Tools: `mail_ls mail_send mail_show now` (from S/agent/tools, links into `$AOS_HOME/tool/base`), `read_file list_dir json_ls json_get write_file` (`$AOS_HOME/tool/base/<name>`).
- Hook: `new_mail` notify = `~/repo/aos-comp-wsl/fsm-sol/agent/hooks/new_mail/notify/mail_notify` (a link to `$AOS_HOME/lib/agent/mail/mail_notify`): **outside S**, so invisible in a `rest: hidden` box.
- Agent cwd (`cwd set`) = `~/aos/scratch/wca-work-1221` (holds `system.md`, `system.md.orig`). Kernel-level cwd is P.
- S: `.exec` -> absolute link to `$AOS_HOME/lib/agent/agent-src` (fixed for ns in e1c1e3ec0, installed); `meta.json` ext agent,wca; `agent/system.md` (edited today); **no `agent/llm`** (the llm line lives only in test's save.json). S is inside the git repo `~/repo/aos-comp-wsl` (another line is moving comp-wsl).
- W: `W/.sock`, `W/webchat/.sock`, `W/webchat/token` (0600, the page bridge token; only the page script needs it), port 41319 (HTTP on 127.0.0.1 for the tab).
- Install: `41270db2e` (08:04 today). HEAD is 8 commits newer; the ns commits not installed: d319899c3 (hide survives rename, `pin_ways`), 17f7f5ef1 (SIGKILL watcher, only for rest ro/open), edf8e5418 (.pyc). ada71a8f8 (list a sibling's `.sock`) **is** installed.
- No live proc runs in a box today. The only prior list: spec-translator (home machine) `{"fs":{"rest":"hidden","ro":["<llm-proxy>/llm/.sock"]},"net":"off","ps":"own","mem":"128M","cpu":1,"env":["PATH","LANG","AOS_HOME"]}`.

## ns implementation (proto9/lib/proc/ns)

- `rest: hidden` (the default when `fs` is present): empty root, `--dev /dev --proc /proc`, pid namespace always, root remounted ro. Always given: cwd rw, own instance P rw (with `P/agent/mail` ro except spool and door), `P/ns` ro, `P/ns/tmp` at `/tmp` (emptied each start), target, source folder, `$AOS_HOME`, lib, `sys` = `/usr /etc /bin /sbin /lib /lib64` ro. `/mnt/c`, `/run/user/1000`, `$HOME` are absent unless listed. No `/sys`.
- `net: "off"` = `--unshare-net`; path unix sockets still work if visible.
- `env` absent = **whole kernel env passed** (keys included). With `env`, only listed names, plus `AOS_PROC_SELF`, `AOS_KERNEL`, `--env` pairs.
- Refused at start: list file under an rw path or the cwd; a link under a writable path on the way to a listed path or the cwd; a path under K outside P unless it is inside another proc's instance (`K/kernel/procs/<id>/<more>`); a whole other instance; FIFOs. Missing `ro`/`rw` path = not started.
- `--ns` cannot be added to an existing proc: the file paths are fixed at `exec`; `start` rereads their contents. `exec --name <existing>` is refused. So to box test: kill, back up, `rm`, `exec --name test --cwd ... --ns ...`, then restore state (untested), or lose it.
- What survives kill/start: everything in the instance (history, llm, tools, hooks, cwd_set, mailbox, wca session). A fresh exec from S loses the llm line, the 5 added tools, the hook, history, and the W session.
- Tests: `proto9/test/ns/{exec-link,sock,nest-ro,widen,proc,hide}.sh`, run with `proto9/test/run <home> --only ns-...`.

## How a wca works under a box

- llm call: the agent runs its llm line as a child (inside the box, in its cwd): `aos-webchat-llm W` -> request `webchat send --from X ...` to `W/.sock` directly. Needs `W/.sock` listed ro (a sock path inside a sibling instance is allowed), `net` can be off. Writes `X/wca/session.json` (own instance, fine). Needs `AOS_AGENT_SELF` (llm-self ext). Unknown: `aosmt.meta_map(W)` when W's folder is not readable (W has no meta.json; expected to fall back to `W/.sock`).
- Tools run as children of the agent, inside the box, in its cwd. `write_file`: only under the cwd, walks with O_NOFOLLOW, refuses the agent's own instance. `read_file`: no path rule; the box is its only limit. `shell`: `bash -c`, env cut to PATH HOME USER LANG TERM TMPDIR AOS_HOME AOS_AGENT_SELF LC_*, timeout 1–290 s, output first 8 KB + last 8 KB. There is no python tool: python comes through shell.
- Mail out: `mail_send` -> `aos req $AOS_AGENT_SELF agent mail send` (own sock) -> the agent process itself delivers: opens `R/agent/mail/door` (no links), hands the letter to `door/.sock` (takes only `put`) or writes `door/spool`. Needs `R/agent/mail/door` listed rw. Runs nothing of R's. A stopped R is not woken (the box has no kernel).
- Mail in: senders outside write into P's door; works unchanged.
- `new_mail` hook `mail_notify` runs inside the box and calls `aos req <self> agent say`: needs its program visible -> register it as `$AOS_HOME/lib/agent/mail/mail_notify`.
- before_tool `-b` hook: event JSON on stdin (`agent`, `name`, `args`); non-zero exit = block (stdout is the reason); `{"args":...}` rewrites. **If the hook program cannot be run (not visible in the box), the call passes.** Hooks live in save.json in P, which the agent (and a shell inside) can rewrite; so a guard is not a boundary against a shell-bearing agent. Existing guard code: `lib/agent/eca/guard/ecaguard*.py` (Claude Code PreToolUse for Bash, modes off/log/block); no aos before_tool guard ships.

## Escape routes found (matter once the wca has shell)

- **W/.sock answers everything**: `ctl stop`, `webchat rm|forget|reload-page|queue`, and **`webchat hook <event> add <program>`**, which W (not boxed) then runs (prochook `call_hook` -> `run_capture`). A boxed agent with shell (or python sockets) can therefore run any program outside the box. A before_tool guard cannot stop it (python can open the socket directly). Tools-only (stage 1) cannot reach this: no tool makes arbitrary requests and write_file refuses P.
- `--from` is not checked by W: a shell can send into test-2's conversation.
- Mail doors take only `put`: safe to list.
- Anything outside that later *runs* or *follows* what the wca wrote: git config/hooks in a work copy (`core.fsmonitor`, `diff.external`, `core.pager`) run when someone outside runs git there; symlinks in a work copy (e.g. to `~/.ssh/id_ed25519`) are followed when copying files back.

## This machine

- bwrap 0.9.0 at `/usr/bin/bwrap`; unprivileged user namespaces work; `--unshare-net` cuts the network; python3.12, git 2.43 under `/usr`; aos lib has no third-party imports and no node.
- systemd user session running; cgroup v2 controllers `cpu memory pids` delegated; `systemd-run --user --scope -p MemoryMax=...` works (needs `XDG_RUNTIME_DIR`).
- Secrets present under `$HOME` (names only): `~/.config/llm_proxy/anthropic.env`, `~/.config/litellm/chatgpt/auth.json`, `~/.ssh/id_ed25519`, `~/.claude/.credentials.json`, `~/.claude-alt/.credentials.json`, `~/.claude.json` (0644), `~/.codex/auth.json`, `~/.config/gh/hosts.yml`, `~/.config/teamsite/*token*` and a cert, `~/.config/{ops-agent,me-agent,gpt-price,gpt-soap}/teamsite.env`, shell histories, `~/repo/aos-private`. `/mnt/c` is mounted and readable (Windows user folders).
- Prior decisions (link-sandbox-1217 第 7–12 題, user 12-17 「沙盒這塊都按推薦」): wca and fsm boxed first; one `--ns` per proc, **not** the shared `K/kernel/ns.json` (a broken shared list stops every proc of the kernel); list file in that proc's source folder named `ns.json`, given with `--ns`; trial on scratch first, then the window restarts the live one; only `rest: hidden` is a hard boundary.
