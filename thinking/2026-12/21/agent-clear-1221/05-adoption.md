Argon's review of the plan (agy eca argon, asked with agent ask on 12-21) and opus's adoption table: what each point changes in the build.

# Argon review and adoption

Argon answered the `agent ask` in about 3 minutes (rc 0). Full text in [06-argon.md](06-argon.md); the points, condensed:

| # | Argon | Taken? | What the build does |
|---|---|---|---|
| A1 | The planned regex puts the separator in a non-capturing group, so `3` and `3-` look alike | Yes | Capture the separator: `(-?\d+)(?:(-)(-?\d+)?)?`, full match |
| A2 | `screen_up()` runs tmux (up to 20 s): under `self.cv` it stalls the agent; outside it races an `eca open` in flight, which writes session.json back | Yes (with B3) | Checks under the lock; claim `screen_opening` briefly, run `screen_up()` outside the lock, re-check under the lock, forget + empty, release in `finally`; an open in flight → exit 1 like a screen open |
| A3 | `pull_range` edges: two ranges (`ls 1 -2-`), `ls -n -3-` falls to argparse, `rm -- --all` | Yes (with B2) | More than one range → usage error (2); look at `-n`'s next token before argparse (`-n -3` and `-n -3-` both get the `-n takes a count` text); after `--` every word is a range word, so `rm -- --all` is a bad range |
| A4 | `set` accepts `2-2`, `3-`, `-1-`; set and summarize read stdin before checking the range, so a bad range hangs in a terminal | Yes (with B1) | `parse_range(..., single=True)` for set (any separator → error); both check the range (and history length) before reading stdin |
| A5 | `spec/agent/eca/main.md` is 7.9 KB; the new section breaks the 8 KB cap | Yes (with B4) | eca/main.md gets only a short phrase in the refusal paragraph; "clear on an eca" goes to a page with room (`as-eca.md` if it fits its topic, else a new short page listed in the eca readme/index) |
| A6 | Help detail rows must be `(key, desc)` pairs | Yes | As `SEND_FLAGS` |
| A7 | Design §1 "compact fails by itself" vs R1; tokens.md "There is no reset command"; decl list misses `3--`, `-3-x`, `--3`; decl for bare `history rm` must not assume the usage line on an eca | Yes | R1 wins (03-design is superseded there); tokens.md: no reset command for `total`, `last` becomes unknown after compact and clear; the three bad forms go in decl too; ctl.json checks only exit 2 + English |
| A8 | wca (webchat) also keeps a conversation outside aos: clear leaves `X/wca/session.json` | Yes (B5, first option) | Same promise as eca: clear on a wca makes the next round open a new conversation, through the adapter's existing "new" mechanism (`agentwca.py`); `wca/main-session.md` "Four reasons to switch" adds clear. If no such mechanism exists, the builder stops and reports (no new design on the fly) |
| A9 | Which harness holds the eca test; `test/run` runs the tests of the tree it is in | Yes | eca test is its own harness `test/eca/clear.sh`, registered; verify with `<env>/repo/proto9/test/run <env>/home` |
| B6 | The stub CLI should answer valid output (exit 0) while logging argv and stdin | Yes | So the round after clear finishes |

Nothing rejected. No point raises a question for the user.
