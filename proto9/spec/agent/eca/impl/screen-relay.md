This file is the "screen-relay" branch of the eca spec's implementation file: how the standard eca relays its screen for `open -a`.

# eca: implementation (screen relay)

← [implementation](readme.md)

Nothing here is required by the spec. The request, the records and what the caller must do: see the branch screen-relay of the spec. Below, X is the endpoint of an eca. The code is `agentecatty.py` (the agent), `ecatty.py` (the records and the caller) and `eca-attach`.

## Which ecas are relayed

- `RELAY_ALL` in `eca-attach` is True: every eca is relayed. False: only those shut in; the others are attached from the caller's side.
- The caller waits 20 s for the answer to `eca tty` alone, and 20 s for the line `relay`.
- An older agent answers `eca tty` with 2 and `usage: eca `. Shut in: nothing more is sent. Not shut in: the caller attaches directly. A shut-in one never gets a direct attach: its tmux server could run a command on the caller's side (`detach-client -E`).
- A direct attach takes only a screen name that is `aos-eca-` and 10 hex digits. By hand, `tmux -L xxx attach -t xxx` works only where the caller shares X's temp folder.

## The agent's side

- It runs `tmux -u -L xxx attach -t =xxx` (xxx: the screen's name) on a pty of its own, with the caller's TERM and no `TMUX`, after setting the screen's keys again.
- One loop, no thread of its own. A new size is set on the pty, then tmux gets SIGWINCH.
- stdin is not read while over 1 MiB of typed bytes waits for tmux.

## The leave keys

- The person chooses the first key with their own env, `AOS_ECA_LEAVE_KEY=C-x`: x a letter other than `h i j m` (a terminal sends those for Backspace, Tab and Enter), or `]` or `\`; letters in any case. Unset or empty: `C-]`. `eca-attach` alone reads it.
- Below, Ctrl-] stands for the chosen key; the d stays.
- Ctrl-] is also taken as CSI u (`ESC [ 93 ; m u`), modifyOtherKeys (`ESC [ 27 ; m ; 93 ~`) and win32-input, with the ctrl bit; d likewise. A sequence may be split over reads. Another key has its own numbers there: the letter in either case, or 92 for `\`.
- The screen's prefix, send-prefix and status line (`detach: Ctrl-A d`) follow the key of the last attach. Relayed, two persons with different keys each leave with their own, which their own side sees.
- A direct attach sets the same tmux keys from the caller's side. There the screen's prefix is the only leave key: the last attach's, for everyone.
- An older agent: its usage for `eca tty` has no `<key>`. A key that is not `C-]` is asked about first, with `eca tty 0 0 x` (changes nothing, answered with the usage); an older one: one line, nothing opened.
- The same with 8-bit introducers (the screen may switch the terminal to them), as UTF-8 or bare bytes.
- Key releases, modifier keys alone, and replies, mouse and focus reports do not cancel a pending Ctrl-].
- An answerback text or a reported title looks like typing, and may come between Ctrl-] and d; that d does not leave. A screen can ask for them all the time.
- A spoiled leave: a d with no Ctrl-] pending, at most 2 s after one. Counted once per Ctrl-]; Ctrl-] twice (it sends one to the CLI) then d is none.
- With two spoiled leaves in the last 10 s, a Ctrl-] stops all writing to the terminal for 2 s, so it is asked nothing new; no key ends that early. Else no key waits.
- So against such a screen the first two or three tries of Ctrl-] d may be spoiled; keep trying.
- One Ctrl-] with an 8-bit introducer and one without are not Ctrl-] twice (a title may hold one).

## Buffers and leaving

- Over 8 MiB of typed bytes waiting for the agent: more are dropped, and the leave keys are still seen. Over 256 KiB of screen bytes waiting for the terminal: the socket is not read.
- A reply that is no relay is kept up to 64 KiB; so are the answers to `eca tty` alone, `eca open` and `eca quota`, over a sock and over `.in`/`.out` (more: 125).
- After the leave keys the reply is read for at most 1 s.
- Then, however it ends: a reset string (leave the alternate screen, cursor shown, mouse, focus, paste and keyboard modes off, attributes and scroll region reset), the terminal's replies read away until 0.2 s quiet (3 s at most), the input flushed, the saved settings put back.
- It prints `[left the screen of X; it stays open]` or `[the relay from X ended]`.
- SIGTERM or SIGHUP leaves too, with 128 + the signal. A reply that is not whole: 125.
