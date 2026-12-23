Second half of the real trial of eca-attach-ns-1223: what a hostile inside can do to an outside client, the throwaway box, the relay, which lists give a private /tmp, entering the box, forgery; the first half is [trial.md](trial.md).

## B. Outside tmux client on the socket (E1; B.sh, evil.sh run in a window of the inside server = inside the box; marker folder `out/` not visible inside)
- OUTSIDE (marker appeared, mnt ns = host's): `detach-client -t <client> -E '<cmd>'`, `lock-client`, `lock-server` (with lock-command set). Same with `attach -r` and `-f read-only,ignore-size,no-output`.
- inside only: run-shell, if-shell, new-window, display-popup, a bound key pressed by the person, default-command.
- `detach-client -P`: SIGHUPs the parent of the person's tmux client: the person's shell died (my whole private terminal server exited).
- set-clipboard on + `load-buffer -w`: the outer terminal received BOXCLIP (OSC 52 reaches the person's clipboard).
- `switch-client` not tried (moves only among that server's sessions, per man). man tmux 3.4: no client option to refuse -E / lock.
- TIOCSTI: dev.tty.legacy_tiocsti=0; ioctl gives EIO both in a box and outside.

## fd passing (SCM_RIGHTS), looked only
While attached, the server INSIDE E1 (mnt ns differs from mine) has `8 -> /dev/pts/17` = the person's pty. After normal C-] d the fd is gone. A hostile replacement server on the same socket could simply not close it (NOT tried); a box around the client does not change this (same fd is passed).

## F5. Client in a throwaway bwrap (box.sh: user+pid+net+ipc+uts ns, ro /usr, /dev, only P/eca bound ro, --clearenv, TERM/LANG)
- works on the pane: screen, typing, resize (server saw 100x28), C-] d, `stty -g` identical after. With `--new-session` resize is lost (stayed 140x35).
- then detach-client -E: ran in the empty box (no marker; it could not even write the log in w1), terminal usable after. lock-client/server: no marker. detach-client -P: "[detached and SIGHUP]", person's shell survived.
- still open: the box holds the real tty and can reach screen.sock, so a -E program can show a fake prompt and send what is typed back in (not tried); the server still gets the real pty fd.

## Relay (relay.py, 60 lines: tmux client on a pty of its own in the box; only bytes cross a socketpair; raw-mode copier outside)
- on the pane: screen, typing, resize 100x28 (size message), C-] d, tty same after, `--new-session` kept.
- server inside held only `/dev/pts/0` (the box's pty), NOT the person's /dev/pts/17.
- detach-client -E / lock-client / lock-server: no outside marker; detach-client -P: relay ended RC=129, person's shell alive; terminal left cooked/usable.
- OSC 52 still reaches the person's terminal (BOXCLIP): any byte-level escape sequence passes, as with plain attach.
- not tried: mouse, large paste, terminal query replies, nested tmux, a -E program that never ends.

## Echo latency (lat.py, a `cat` screen, 200 keys, two rounds)
direct `tmux -S attach`: median 0.32-0.34 ms, p95 0.61-0.69 ms. relay.py: median 0.54-0.56 ms, p95 1.01-1.07 ms.

## F4. Which lists give a private /tmp (F4.py, logs F4-F1.log, F4-orig.log; `-L` = unpatched code, `-S` = F1)
| E1 list | /tmp inside | unpatched `tmux -L` outside | F1 `tmux -S P/eca/screen.sock` |
|---|---|---|---|
| fs rest hidden / ro / omitted | private | "no sessions" | screen on pane |
| fs rest open | shared | screen on pane | screen |
| {"mem","cpu"} only; {"ps":"own"} only | shared | screen | screen |
| hidden + rw /tmp | private (temp folder is bound last) | no sessions | screen |
| open + rw /tmp | shared | screen | screen |
| hidden + hide /tmp | private | no sessions | screen |
| open + hide /tmp | empty unwritable /tmp | open fails: "couldn't create directory /tmp/tmux-1000 (Permission denied)" | open says rc=0 but the screen is gone within seconds ("screen: closed"): no attach |
Rule (code, kernns.py:150): private /tmp iff "fs" present and rest != "open".
Side finding: rest "ro" with `ro` naming ~/.local/bin/claude (a symlink) does not start: "bwrap: Can't create file at /home/guanyu/.local/bin/claude: No such file or directory"; the ro case above dropped that entry.
A failed outside `tmux -L attach` leaves a stale socket in /tmp/tmux-1000.

## C. Entering the box (same uid, from outside)
`nsenter -t <pid> -U --preserve-credentials` rc=0; adding `-m`: "nsenter: reassociate to namespace 'ns/mnt' failed: Operation not permitted" (also -p, and without -U), for both the inner bwrap and claude.
Why: the mnt ns is owned by a middle userns (bwrap's two levels; user:[4026532237], no process shown in it; init=4026531837, inner=4026532240).
It works with: ioctl NS_GET_USERNS on /proc/<pid>/ns/mnt, setns into that fd, then setns into mnt (seen: the box's view of the folder). No tmux client was run from there (not tried).

## D. Forgery from inside E1 (marker only; unpatched code)
- writable from inside: eca/.exec, meta.json, eca/meta.json, .sock, eca/; read-only: ns/list.json; P/.exec does not exist.
- replacing eca/.exec alone: NOT run by `aos exec` (the real eca-attach ran: the mapping in eca/meta.json wins).
- forged eca/meta.json (mapping .exec -> program in w1): `aos exec P eca open -a` ran it OUTSIDE. `aos call` refused ("answers both ways").
- forged P/meta.json: `aos exec P eca open -a` and `aos exec P` ran it outside.
- P/.sock removed + forged eca/meta.json: `aos call P eca open -a` RAN it outside.
- P/.sock -> link to E0/.sock: `aos req P1 eca peek status` answered with E0's session (request went to E0).
- socket replaced by a link to another tmux server's socket (P/eca/screen.sock, or a socket under P/ns/tmp): plain `tmux -S ... attach` outside FOLLOWS it (attached to my own "victim" server). relay.py did not (dangling in its box: "error creating ... (Address already in use)", but it exited RC=0).
  By code reading only, not tried: eca-attach's set-option (prefix keys) before attach would then change that other server.

## E. After the list is removed (shared kernel/ns.json on E0, then removed)
list.json goes at the next unshut start; P/ns/tmp STAYS (claude-1000/, tmux-1000/); tmux-1000 was empty (the kill took the socket). The same leftover P/ns/tmp is present after switching E1 to open / caps-only lists. So "P/ns/tmp exists" does not mean "shut in". The screen-opened-before-shut-in half was not tried.
