# llmkquiet.py: "llm quiet": the worker's do-not-disturb for the line's notices (memory only: it ends at a restart); also parse_duration, shared with "llm hold".
# llm quiet <duration> [reason]   no notices until then;   llm quiet [reason]   until "quiet off";   llm quiet off.
# --from is taken off by the caller (llmkbase.button_args); its help row is in llmkbase.HELP.
# Every switch is one log line (who, until, reason); none is mailed. Letters to the window do not look at it.
import re

import aoslib as L
import llmkwords as W

DUR_RE = re.compile(r'^(\d+(?:\.\d+)?)([smhd]?)$')
UNIT = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
USAGE = 'usage: llm quiet [<duration>] [reason...] [--from <name>] | llm quiet off [--from <name>]   (duration: 90s, 10m, 2h, 1d)'


def parse_duration(w):
    """'90', '90s', '10m', '2h', '1d' -> seconds (float > 0); anything else -> None."""
    m = DUR_RE.match(w or '')
    if not m:
        return None
    s = float(m.group(1)) * UNIT[m.group(2)]
    return s if s > 0 else None


class Quiet:
    """The quiet switch. log(msg) writes one line; times are given (now) so it can be tested."""

    def __init__(self, log, x=None):
        self.log, self.x = log, x
        self.on, self.until, self.by, self.why = False, None, None, ''

    def active(self, now):
        """True while quiet; at its end (time ran out) it switches off and says so in the log."""
        if self.on and self.until is not None and now >= self.until:
            self.on = False
            self.log(f'quiet ended (its time ran out; it was set by {W.who(self.by, self.x)})')
        return self.on

    def line(self, now):
        """The few words for the first line of "llm queue": '' when not quiet, else 'quiet until 14:30Z' or 'quiet'."""
        if not self.active(now):
            return ''
        return f'quiet until {W.at(self.until, now)}' if self.until is not None else 'quiet'

    def call(self, words, frm, out, now):
        """llm quiet <words> (--from taken off already: frm, '-' when not given) -> exit code; one line on out. Bad words
        raise L.UsageError (2)."""
        if words[:1] == ['off']:
            if len(words) > 1:
                raise L.UsageError(f'llm quiet off takes nothing more (nothing done); {USAGE}')
            was = self.active(now)
            self.on, self.until = False, None
            self.log(f'quiet off by {W.who(frm, self.x)}' + ('' if was else ' (it was not on)'))
            out.write('quiet off\n' if was else 'quiet was not on; nothing changed\n')
            return 0
        sec = parse_duration(words[0]) if words else None
        if words and sec is None and DUR_RE.match(words[0]):
            raise L.UsageError(f'llm quiet: a duration is more than 0 (nothing done); {USAGE}')
        reason = W.one_line(' '.join(words[1:] if sec is not None else words))
        self.on, self.until, self.by, self.why = True, (now + sec if sec is not None else None), frm, reason
        until = W.at(self.until, now) if self.until is not None else 'quiet off'
        self.log(f'quiet on by {W.who(frm, self.x)} until {until}: {reason or "-"}')
        out.write(f'quiet until {until} (notices to the worker wait; letters to the window still go)\n')
        return 0
