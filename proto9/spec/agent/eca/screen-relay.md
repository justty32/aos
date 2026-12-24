This file is the "screen-relay" branch of the eca spec: how `open -a` puts the caller's terminal on the screen through the request `eca tty`.

# eca: screen relay

← [eca](readme.md)

`open -a` (see [main-screen.md](main-screen.md)) sends the request `eca open`, then the request `eca tty <rows> <cols> <TERM>`. The agent attaches to the screen on its own side, and only bytes cross between it and the caller. So it works for an eca shut in a namespace (see aos-spec/proc/ns). Nothing on the caller's side is run by the agent or handed to it.

Below, X is the endpoint of an eca. The program attached at `X/eca` is the caller's side.

## eca tty alone

`X eca tty`: exit 0, empty stdout, nothing done. It says this agent relays its screen. An agent that does not know the word answers 2. The caller's program asks this before it opens the screen.

## eca tty with a terminal

`X eca tty <rows> <cols> <TERM> [<key>]`: rows and cols are integers from 1 to 9999; TERM is 1 to 64 characters out of letters, digits, `.`, `_`, `+`, `-`; key is the first leave key (below), Ctrl-] when left out, and the screen takes it as its own prefix. The request lasts as long as the relay. A TERM the agent's side does not know is taken as `xterm-256color`.

It refuses with one line, and attaches nothing:

| Code | When |
|---|---|
| 2 | Any other words |
| 1 | No screen is open, or the attach cannot be started |
| 2 | The request came over `.in`/`.out`: a terminal is relayed only over a sock |

Else the first line of stdout is `relay`. Every byte of stdout after it is what the screen writes to a terminal of that size and TERM.

The caller sends a size record right after the request: nothing is attached before the first bytes of stdin. stdin that ends before them: exit 0, nothing printed.

## Records on stdin

stdin is a row of records. Each is one kind byte, a length n in 2 bytes (big-endian), then n bytes. A record may arrive in pieces.

| Kind | n | The n bytes |
|---|---|---|
| `d` | 0 to 65535 | Typed bytes, for the screen |
| `w` | 4 | New size: rows, then cols, 2 bytes big-endian each |

For example, a terminal of 40 rows and 120 cols, then `ls` and Enter typed (hex):

```
77 00 04 00 28 00 78
64 00 03 6c 73 0d
```

Any other kind, or a `w` whose n is not 4, ends the relay with exit 2.

## When the relay ends

- The attach on the agent's side ends (the screen is closed, or a person detaches inside it): its exit code.
- The caller's stdin ends, or the caller is gone: exit 0. What was typed before still goes in, and what the screen still writes is passed on, each within 1 s.

The screen stays open unless it was closed.

## What the caller does

The other end may be shut in, and the caller does not trust it.

- Until the line `relay`, the terminal stays as it is. Any other reply is printed without control characters (newline and tab stay), and its exit code is returned.
- The caller sees the leave keys itself: Ctrl-] then d. The other side can spoil some tries (it makes the terminal send text between the two), not all of them: tried again at most 30 s apart, one of the next tries leaves (exceptions: [impl/screen-relay.md](impl/screen-relay.md#the-leave-keys)). Ctrl-] is passed on (Ctrl-] twice sends one to the CLI); the d after it is not.
- The person may choose another first key, a Ctrl key, in place of Ctrl-]. Only the caller's side reads the choice, so the other side cannot make it. It is sent as `<key>` only when it is not Ctrl-]. A choice the caller cannot take is refused in one line, exit 2, before anything is asked or opened.
- An agent that does not know `<key>` answers 2 with its usage: the caller says in one line that this agent takes only Ctrl-], and returns 1. The screen is open by then.
- On leaving, it ends its stdin and returns 0. If the relay ends first, it returns the reply's exit code.
- It sends the terminal's size at the start and at each change.
- It puts the terminal back however the relay ends.

The screen's bytes pass unfiltered, as with ssh. Whatever runs in the screen can still write to the clipboard or draw a false prompt.
