# aosdeclask.py: X's help at one level of one side, for aos decl --check, each asked once: the request side by one request, the exec side as aos help runs it.
# aos-spec/base/cmd/decl-check ("aos decl --check" and its details); "help" and "help with words after it" in
# aos-spec/base/call-help; the exec side asked as aos help asks it (aoshelpobj). X taking no requests when a level of
# the request side is to be asked: Gone, and the check stops as aos req does (126, 127).
import shlex

import aosreq
from aoshelpobj import exec_side, run_help
from aosquick import TIMED_OUT, WAIT

OK = 0
ASK_WAIT = 10.0          # seconds one request for help may take


class Gone(Exception):
    """X takes no requests (127) or cannot be reached (126): the check stops, as aos req would."""


def rows(text):
    """help's answer -> [(usage, sentence)], one a line; a line without a TAB is a usage with no sentence."""
    out = []
    for line in text.splitlines():
        if line.strip():
            u, _, h = line.partition('\t')
            out.append((u.strip(), h.strip()))
    return out


def tail(text):
    lines = [l for l in text.splitlines() if l.strip()]
    return ': ' + lines[-1].strip().removeprefix('error: ') if lines else ''


class Asker:
    """X's help at one level of one side, each asked once: ('ok', (how it was asked, rows)), ('bad', why: a mismatch),
    ('skip', why: nothing to ask there). The request side by one request; the exec side by running what aos help runs."""

    def __init__(self, x, env):
        self.x, self.env, self.memo = x, env, {}

    def ask(self, side, words):
        k = (side,) + tuple(words)
        if k not in self.memo:
            self.memo[k] = self._req(list(words)) if side == 'req' else self._exec(list(words))
        return self.memo[k]

    def _req(self, words):
        shown = 'aos req %s' % shlex.join([self.x, 'help'] + words)
        x_said = []
        rc, text = aosreq.capture(self.x, ['help'] + words, timeout=ASK_WAIT, answered=x_said)
        if rc in (126, 127) and not x_said:      # not reached; X itself answering 126 / 127 is a mismatch below
            raise Gone(rc, text.strip().removeprefix('error: '))
        if rc == 124 and not x_said:      # capture gave up waiting; X itself answering 124 is a code like any other
            return 'bad', '%s: no answer within %g s' % (shown, ASK_WAIT)
        if rc != OK:
            return 'bad', '%s: exit code %d%s' % (shown, rc, tail(text))
        return 'ok', (shown, rows(text))

    def _exec(self, words):
        got = exec_side(self.x, words, self.env)
        if got is None:
            return 'bad', 'aos exec %s: there is nothing to run' % shlex.join([self.x] + words)
        _, kind, what = got
        if kind == 'text':
            return 'skip', 'a tool: it takes no words, and is not asked for help'
        if kind == 'attached':
            return 'skip', 'what is attached is listed by aos help itself, not asked'
        if kind == 'file':
            return 'skip', 'a file is not asked for help'
        shown = 'aos help %s (the exec side)' % shlex.join([self.x] + words)
        rc, text = run_help(*what, self.env)
        if rc is TIMED_OUT:
            return 'bad', '%s: no answer within %g s' % (shown, WAIT)
        if rc != OK:
            return 'bad', '%s: exit code %d%s' % (shown, rc, tail(text))
        return 'ok', (shown, rows(text))
