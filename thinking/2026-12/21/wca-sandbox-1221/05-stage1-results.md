Stage 1 verified on a scratch tree at the live install's commit (41270db2e): 11 of 13 cases pass; the two failures (W restart, memory limit) have a rule and a code fix.

# 05 Stage 1 on scratch

← [README](README.md) · [03-plan](03-plan.md) · [04-review](04-review.md)

Scratch env `~/aos/scratch/wca-sandbox-1221/s1` (commit 41270db2e), a real webchat proc W with a fake tab answering from canned files (harness in `~/aos/scratch/wca-sandbox-1221/harness/`), a stand-in "alt" agent under another kernel, the stage 1 list in the scratch S. No live tree, no live W.

| Case | Result |
|---|---|
| 1.1 exec with `--ns`, `ls -j`, `ns/list.json` | pass |
| 1.2 a round through W, only `W/.sock` listed | pass |
| 1.3 `~/.ssh/id_ed25519`, `/mnt/c`, `$HOME`, K's `registry.json`, the other wca's `save.json`, `W/webchat/token`: no such file. write_file outside cwd, `..`, `/tmp`, own `save.json`: refused | pass |
| 1.4 a variable planted in the kernel's env is absent in the box | pass |
| 1.5 mail to the listed door (running and stopped); to unlisted agents "not sent"; mail in fires `new_mail` and a round | pass |
| 1.6 kill/start and kernel restart keep box and state; a broken `ns.json` refuses the start, state unchanged | pass |
| 1.7 W restart | **fail**: `W/.sock` gets a new inode; boxed wcas get "Connection refused" until `kernel kill` + `kernel start` (letter kept). Rule below |
| 1.8 memory limit | **fail**: a hog over `mem` killed the whole box (systemd scope OOMPolicy=stop). Fix `-p OOMPolicy=continue` in `nsbwrap.py` checked on scratch (only the hog dies); goes in with stage 3. Stage 1 tools cannot reach 512M; if it ever happens, `kernel start` recovers with state intact |
| 1.9 restore rehearsal | pass, with `kernel rm --kill` (plain `rm` is refused for a proc this kernel started). Snapshots equal; next round stays in the same W conversation, no re-paste |
| 1.10 two procs from one S and list: neither sees the other | pass |
| 1.11 planted `json.py` in cwd | pass: hole shown without `PYTHONSAFEPATH` (the `mail_notify` hook imported it; from there it reached `W/.sock`, ran `webchat ls/status`, and its own `agent tools ls`); closed with `--env PYTHONSAFEPATH=1` |
| 1.12 `PYTHONSAFEPATH` survives kill/start and kernel restart | pass |
| 1.13 env names in the box | pass: PATH, LANG, AOS_HOME, PYTHONSAFEPATH, AOS_PROC_SELF, AOS_KERNEL, AOS_OBJ, AOS_OP (+ systemd's INVOCATION_ID); no `/run`, `/var`, `/sys`, no session bus |

Other facts found:

- Live W's conf has no `hook` feature: the W escape for code with a socket is `send`, `rm`, `ctl stop` (not `hook add`). The stage 3 inner box is still needed.
- `cwd set` is proc-level (`aos req <P> cwd set …`); llm, timeout, tools, hook are on `<P>/agent`.
- A started agent runs one round for unread letters: restoring test may cost one model round through the live W.
- Old instance files: only `agent/save.json` (history, llm, tools, hooks, mailbox) and `wca/session.json` carry state; the rest is the same in a fresh instance or rebuilt at start.

Rules for the live step (from 1.7, 1.9, 1.11):

1. Every `kernel exec` of test/test-2 carries `--env PYTHONSAFEPATH=1` until the `python3 -I` hook fix is installed (then keep it anyway).
2. After any restart of W, `kernel kill` + `kernel start` both test and test-2.
3. Restore uses `kernel rm --kill`.
