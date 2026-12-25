# llmkdom.py: the words after "llm" -- which word goes where (models, presets, status, reload, call, queue, hold, go, drop, move_to, limit, quiet, tokens, readings, hook, help).
# "llm models", "llm presets", "llm status", "llm call", "llm queue" in aos-spec/llm/kernel; hold, go, drop, move_to in
# its queue branch; "llm limit" in its impl; "llm quiet" in its impl/notify; "llm tokens" and "llm readings" in its tokens branch;
# "llm hook" in its hook branch. A mixin of llmkpart.LLMPart: a new word of the llm domain is one more branch in dom1
# (and a row in llmkbase.HELP); what it does lives in the part or a module of its own.
import os
import time

import aos_lib as L
import proclib as P
import llmkstat
from llmkbase import DAY_RE, USAGE, HELP, utc_day
from llmkline import LIMIT_HELP


BUTTONS = {'hold': 'h_hold', 'go': 'h_go', 'drop': 'h_drop', 'move_to': 'h_move_to', 'limit': 'h_limit',
           'quiet': 'h_quiet', 'reload': 'h_reload'}
# the levels help walks down from "llm", their rows; hook's rows are prochook's own
LEVELS = {('llm',): HELP, ('llm', 'limit'): LIMIT_HELP, ('llm', 'hook'): []}


class DomMixin:
    """The llm domain's words (a mixin of llmkpart.LLMPart)."""

    def dom(self, argv, stdin, out):
        try:
            return self.dom1(argv, stdin, out)
        except L.UsageError as e:
            return P.reply(out, 2, self.fail_text(str(e)))

    def use_lines(self):
        return llmkstat.use_lines(self)

    def dom1(self, argv, stdin, out):
        if not argv:
            raise L.unknown_word('', HELP, 'llm')
        sub, rest = argv[0], argv[1:]
        rc = L.help_at(argv, HELP, out, 'llm', lambda a: self.dom1(a, stdin, out), lambda w: ('llm', w) in LEVELS)
        if rc is not None:      # "help" in aos-spec/base/call: help <word> goes down, <action> help explains it
            return rc
        if sub == 'models' and rest in ([], ['-j']):      # "list the models": text, or -j one JSON a line
            out.write(self.models_json() if rest else self.models_text())
            return 0
        if sub == 'presets' and not rest:
            out.write(self.presets_text())
            return 0
        if sub in ('status', 'state') and not rest:      # "llm status" in aos-spec/llm/kernel: its own status, apart from the proc's X/state
            try:
                with open(os.path.join(self.dir, 'status')) as fh:
                    out.write(fh.read())
            except OSError:
                out.write(self.status_now() + '\n')
            return 0
        if sub == 'call':
            return self.call(rest, stdin, out)
        if sub == 'queue' and not rest:
            out.write(self.queue_text())
            return 0
        if sub == 'tokens':
            p = L.AP('llm tokens')
            p.add_argument('--day')
            a = p.parse_args(rest)
            if a.day is not None and not DAY_RE.match(a.day):
                return P.reply(out, 2, self.fail_text(f'--day is YYYY-MM-DD (UTC), not "{a.day}"'))
            out.write(self.tokens(a.day or utc_day()))
            return 0
        if sub == 'readings':
            try:
                rc, text = llmkstat.readings(self.dir, rest, time.time(), self.ledger_lock)
            except OSError as e:
                return P.reply(out, 1, self.fail_text(f'readings: cannot read the ledger: {e}'))
            if rc == 2:
                return P.reply(out, 2, self.fail_text(text))
            out.write(text)
            return rc
        if sub == 'hook':
            return self.h_hook(rest, out)
        if sub in BUTTONS:          # the buttons (llmkhold, llmkline, llmknmix, llmkreload): words of their own, --from anywhere
            return getattr(self, BUTTONS[sub])(rest, out)
        if sub == 'models':
            raise L.UsageError(f'llm models takes only -j (nothing done); {USAGE}')
        if sub in ('presets', 'status', 'state', 'queue'):
            raise L.UsageError(f'llm {sub} takes no arguments (nothing done); {USAGE}')
        raise L.unknown_word(sub, HELP, 'llm')
