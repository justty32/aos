Code reading for line eca-attach-ns-1223: every way onto an eca screen, and what a namespace changes (nothing was run; "inf." = inferred).

Paths are under `proto9/`; A = `lib/agent/eca/`. P = the agent's instance. "Private tmp" = list has `fs` with `rest` not "open" (`lib/proc/ns/kernns.py:133,149-151`).

**Key finding:** `aos call <root> eca open -a` is refused (exit 2) for EVERY eca, shut in or not: exec side (`X/eca/.exec`) and req side (`X/.sock`) both answer (`lib/base/cmd/aos_call.py:14,60`; required by `spec/agent/eca/main-screen.md:26`). `aos call eca open -a` with cwd = agent root (or `aos call X/eca open -a`) has object `eca`, which has no sock, so it runs the attach program.

## 1. Ways in
Shut-in column: private tmp, caller outside.

| Way | tmux runs where; socket | Shut in |
|---|---|---|
| `aos exec X eca open -a`, `aos exec X/eca open -a`, `aos call eca open -a` | open in agent; attach on caller, `-L` = caller's `$TMUX_TMPDIR`//tmp (`A/eca-attach:53,66`; `A/ecascreen.py:40-51`) | open succeeds, attach fails |
| `aos call X eca …` | none (both sides) | refused as for any eca |
| `aos req X eca open` | agent (`A/ecascreen.py:92`) | works; printed `attach:` line wrong (`A/agenteca.py:131`) |
| `aos req X eca open -a` | none | exit 2; second suggested command wrong (`A/agenteca.py:104-107`) |
| `--wait [S]` | agent | works; passed through (`A/eca-attach:53`) |
| `eca close`, stop | agent (`A/ecascreen.py:177`) | works |
| `peek status` | agent | state right; command wrong (`A/agentecapeek.py:46`) |
| `peek usage`, `eca watch` | no tmux | work |
| other peek words; `eca ask` | none; no `ask` word exists (`A/agenteca.py:30`) | refused |
| `agent ask/say` while open | `eca-llm`, under the agent | works (inf.) |
| LLM/MCP sends `eca open` | target agent | works; `-a` without a tty exits 2 (`A/eca-attach:50`) |
| `aos-eca-usage X` | **caller**, `-L` (`A/claude/eca-usage:63,78`; `A/claude/ecausage.py:111-118`) | "cannot read the screen" |
| `me`, `hu` | no eca word (`me` passes words to `agent`, `lib/agent/attention/me`) | n/a |

Printed tmux lines, all `-L`, wrong from outside: `attach_cmd` (`A/ecascreen.py:23`) used at `agenteca.py:107,131`, `agentecaopen.py:112` (log), `agentecapeek.py:46`, `ecallmscreen.py:35,51`; `end_cmd` at `A/eca_ext.py:28`; `spec/agent/eca/impl/main.md:19`. Lines naming `aos exec … open -a` (right once it works): `install/handbook/eca.md:135`, `install/docs/01-tree-and-run.md:27`, `tool/blueprint/aos_blueprint_run.py:394`, `tool/docs/04-aos-shell.md:15`, `tool/p9ft/README.md:64`, help `A/agenteca.py:159`, `A/ecalib.py:18`.

## 2. `X/eca/.exec`
- A regular-file `#!/bin/sh` stub (not a link) plus `meta.json` mapping, written atomically by `aos_mt.place_stub` (`lib/base/aos_mt.py:358`), non-strict, via `ecalib.eca_dir` (`A/ecalib.py:26-30`). The agent process does it, inside the box: ext add, load, and each later `eca_dir` call (`A/eca_ext.py:13-21`). The kernel does nothing for it.
- Anything in the box can replace it: P is bound writable (`kernns.py:144`).
- `agent/mail/.exec`: the kernel writes it outside before each start with `strict=True` (also removes `.aosm`, drops other meta keys), then binds `agent` rw, `agent/mail` ro, spool/door rw over themselves (`lib/proc/ns/kernmailguard.py:15-16,30`; `kernns.py:147-148`). Mount points cannot be renamed or removed.
- Same for eca (inf.): `eca/` cannot be ro (session.json, mcp.json, settings, a2a live there). It needs `eca/` pinned rw plus ro binds over `.exec`, `meta.json`, and a placeholder `.aosm`.
- **That would not close it.** The agent can add `X/.exec`, or `X/meta.json`/`X/.aosm` mapping `.exec`; then X has its own exec program and `eca/.exec` is skipped (`aos_mt.py:230-243,69,169`). X's `meta.json` is the agent's own manifest, written at run time.
- Caller side: `aos exec` reads X's `.aosm`, `meta.json`, `.exec`, then `eca/`'s same three, following links. `aos call` also looks at `.sock`, `X.sock`, `.in/.out` and a meta `.sock` mapping (`lib/base/req/aos_req.py:18-34`). All agent-writable. `AOS_OBJ` comes from aos or the stub.
- `eca-attach` writes the reply raw to the terminal (`:54`) and checks the name only with `startswith('aos-eca-')` (`:62`). A replaced `.sock` or agent chooses both. A name with `/` could steer `-L`; with `-S` under `P/ns/tmp`, a symlinked socket could point at another tmux server (inf.).

## 3. The namespace
- Kernel child = `ns-run` → (`systemd-run --scope`) → `bwrap` (`nsbwrap.py` `command`; `lib/proc/kernel/kernlib.py:275-297`). The kernel records ns-run's pid, start time, boot id and `ns` = list files. bwrap's inside `child-pid` stays in ns-run's memory only (`ns-run:102-114`).
- User namespace: bwrap unprivileged uses one (inf.; spec says user plus mount namespace). Procs get neither `--new-session` nor `--disable-userns` (those are in `nsinner.py:14`, for the shell tool).
- No nsenter/setns, kernel word or runner to run something in an existing box. The trial says `nsenter` was refused by the system (`thinking/2026-12/23/ns-eca-1223/README.md`).
- `P/ns/`: `list.json` and `tmp/` (0700). P/ns is ro inside; tmp is rw, at `/tmp` and also at `P/ns/tmp` (`kernns.py:145-152`). So inside, P/ns/tmp is the same place; other paths do not move.
- tmp is emptied and remade at the next private-tmp start (`kernnsrec.py:11`). A start with no list removes only `list.json` (`kernns.py:68-70`), so tmp and any dead socket stay. Editing the list changes nothing until restart.
- Shut in now? (a) `aos req <its kernel> kernel ls -j`: status running plus `ns`; kernel memory, and the kernel's folder is covered inside (`kernns.py:125-127`). (b) `P/ns/list.json`: the last start's merged list; stays after stop; the agent cannot forge its own, unconfined agents can. Existence of `ns/tmp` or a socket proves nothing.

## 4. Edges
- Caller shut in: under `hidden` it sees another agent only where its list names it, and the kernel's folder is covered; only paths inside another instance can be listed (`kernnsplace.kept_away`). A listed `ns/tmp` goes stale when remade (inf.). The agent itself: both `-L` and `-S P/ns/tmp` work.
- Nested: an inner proc with no list of its own has the outer private `/tmp` and no `list.json`; its socket is under the outer `P/ns/tmp`. The outer box can write inner instances, so can forge inner records (inf.).
- p9ft mount: the `eca/` aspect folder holds only an `.exec` link (and `.sock` if real) (`tool/p9ft/tree.py:163-175`). `eca-attach` takes the mounted node as X: the request goes through the `.sock` link (should work; inf.), but `X/ns/tmp` is not there; `@real/ns/tmp` is.
- Other uid: tmp is 0700, the dir is `tmux-<server uid>`; unreachable (inf.).
- Screen opened before shut-in: stopping closes it. After `kill -9` an outer server may survive; the boxed agent cannot see it and opens a second; caller `-L` then reaches the old one (inf.).
- `drop_socket`/`close` use the agent's `$TMUX_TMPDIR`//tmp, i.e. inside: correct (`ecascreen.py:136-149`). `TMUX_TMPDIR` is not passed in by default (`kernns.py:42`).
- 107 bytes: `P + /ns/tmp/tmux-1000/aos-eca-<10hex>` = P+36, so P ≤ 71. tmux has no `/proc/self/fd` shortcut like aos's `unix_addr` (`lib/base/req/aos_sock.py:20`). The trial saw 112 rejected.

## 5. Spec and tests that would change or cover
- `spec/agent/eca/main-screen.md`: `## open`, `### open -a` (esp. `aos call`), `## peek`.
- `spec/agent/eca/impl/main.md`: `## open` (by-hand line).
- `spec/base/call.md`: `## Words that need the caller's side`; `spec/base/cmd/req.md` around 65, 93 (both ways).
- `spec/proc/ns/main.md`: "The record is at X/ns/list.json"; `main-detail.md`: "What fs always gives"; `impl.md`.
- Tests: `spec/agent/eca/decl/check-main-screen` (`open_attach`, `call_neither`), `check-as-eca` (exec = req); `test/base/stub-view.sh`; `test/eca/screen-seam.sh` (tmux only in ecascreen.py); `test/misc/p-eca-kept.sh:182`, `p-eca-stay2.sh:56` (`attach:` line); `test/ns/{sock,hide,nest-ro,widen}.sh`. I found no test that attaches a terminal or runs an eca shut in.
