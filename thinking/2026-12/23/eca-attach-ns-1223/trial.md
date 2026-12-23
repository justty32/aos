The real trial of eca-attach-ns-1223: what attaching to a shut-in eca does today, the fixed socket file, the box, the relay, forgery from inside; commands and what was seen.

# eca-attach-ns-1223 real trial (written as it goes)

Env: wf/tools/scratch env /home/guanyu/aos/scratch/eca-attach-ns-1223/env ; run things with `/home/guanyu/aos/scratch/eca-attach-ns-1223/r <cmd>`.
Root K=env/r ; agents P0=K/kernel/procs/E0 (not shut in), P1=K/kernel/procs/E1 (--ns list.json: rest hidden, ps own). haiku, CLAUDE_CONFIG_DIR=~/.claude-alt.
Person's terminal = `tmux -L eat1223`, TMUX unset (helpers h.sh; logs A-E0.log, A2-E0.log, A2-E1.log). tmux 3.4, bwrap 0.9.0.

## A. Today (unpatched)

| command (outside) | E0 | E1 (shut in) |
|---|---|---|
| `aos call X eca open -a` | RC=2 "X answers both ways (exec: …eca-attach; req: …/.sock); nothing done, aos call does not choose" | same (not tried twice: refusal is before any ns matter) |
| `aos exec X eca open -a` | attaches, C-] d, RC=0 (also when screen already open) | "attaching to NAME" / "no sessions", RC=1; leaves stale socket /tmp/tmux-1000/NAME outside |
| `aos exec X eca open -a --wait` | RC=0 | not run separately (same attach code) |
| `aos req X eca open` | RC=0, prints `tmux -L NAME attach -t NAME` | same line, RC=0 (screen does open inside) |
| `aos req X eca open -a` | RC=2 "open -a attaches only from a terminal…", opens nothing, repeats the -L line | not run |
| printed line typed literally | attaches | "no sessions", RC=1 |
| `aos req X eca peek status` | "screen: open (tmux -L …)" | same words: wrong from outside |
| `aos req X agent ask` | pong | pong |
| `aos req X eca close` | RC=0; "no screen open" if none | RC=0 |
| kernel kill + start | screen closed, open again OK | screen closed, open OK, attach again "no sessions" |

`eca ask` / `eca peek` without argument: there is no `eca ask` word (usage: `open [-a] [--wait [S]] | close | watch | peek <status|usage>`).
`tmux -S P1/ns/tmp/tmux-1000/NAME attach` (101 bytes here) attaches and detaches fine.

## F1. Socket at P/eca/screen.sock, `tmux -S` (prototype in scratch home only; diff proto.diff; script F1.sh, logs F1-E0.log F1-E1.log)
Seen on the pane, same for E0 and E1 (81-byte path): `aos exec X eca open -a` attaches and C-] d returns RC=0 (also screen already open, and after kernel kill/start);
printed line `tmux -S P/eca/screen.sock attach -t NAME` pasted literally from outside attaches; peek status prints it; agent ask pong;
eca close -> socket file gone; kernel kill (with screen open) -> socket file gone; eca/.exec unchanged; socket is srw------- ; `aos ls/stat` on P/eca lists it without trouble.
`aos call X eca open -a` STILL fails RC=2 ("answers both ways") for E0 and E1: that is the spec'd aos call rule, not ns; F1 does not change it.

## F2. Length (F2.sh; 140-byte path)
- `tmux -S <140 bytes>`: "error connecting to … (File name too long)".
- `cd dir && tmux -S screen.sock new -d` and attach/ls from that dir: works. BUT the pane gets `TMUX=screen.sock,pid,0` (relative): tmux run from a pane after `cd /` -> "error connecting to screen.sock (No such file or directory)".
- `tmux -S /proc/self/fd/7/screen.sock` (fd of the folder): server and client work; socket_path stays the /proc/self string.
- `tmux -S /proc/<holder pid>/fd/7/screen.sock` (long-lived sleep holding the fd): server, client, and tmux from a pane work; a `cd`-relative client reaches the same server.
- short symlink to the folder (`-S l/screen.sock`): works; the file lands at the long path. A short symlink to the socket FILE: works.
- inside a bwrap box (unshare-pid, folder bound): cd-relative, /proc/<holder>/fd and /proc/self/fd all start a server and answer.

## F3. Alternatives (F3.sh)
- (i) a single file bound into a box before the server exists (empty file or stale socket): tmux says "error connecting … (Device or resource busy)", no server. Not usable.
- (ii) symlink outside /tmp/tmux-1000/<name> -> long socket (140 bytes): `tmux -L <name> ls/attach` works (only the link path's length counts). If the target does not exist, `tmux -L attach` REPLACES the link with its own outer socket and says "no sessions".
- (iii) TMUX_TMPDIR=P/eca: works when short (adds tmux-1000/<name>); long: "File name too long".

Goes on in [trial-2.md](trial-2.md).
