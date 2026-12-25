# ecakdom.py: the words after "eca-kernel" -- which word goes where (take, adopt, queue, status, readings, limit, move_to, drop, help).
# "Where K accepts requests" in aos-spec/agent/eca/kernel; a new word is one branch here and a row in ecakhelp.HELP. A mixin of
# ecakpart.EcaPart: take and adopt are ecaktake's, readings is ecakstat's, the rest ecakline's.
import os

from aos_args import UsageError
import aos_lib as L
from ecakbase import BAD, OK, say
from ecakhelp import HELP, LEVELS, USAGE
import ecakstat

BUTTONS = {'drop': 'h_drop', 'move_to': 'h_move_to', 'limit': 'h_limit'}


class DomMixin:
    """The eca-kernel domain's words (a mixin of ecakpart.EcaPart)."""

    def dom(self, argv, stdin, out):
        try:
            return self.dom1(argv, stdin, out)
        except UsageError as e:
            return say(out, BAD, self.fail_text(str(e)))

    def use_lines(self):
        return ecakstat.use_lines(self)

    def dom1(self, argv, stdin, out):
        if not argv:
            raise L.unknown_word('', HELP, 'eca-kernel')
        sub, rest = argv[0], argv[1:]
        rc = L.help_at(argv, HELP, out, 'eca-kernel', lambda a: self.dom1(a, stdin, out), lambda w: ('eca-kernel', w) in LEVELS)
        if rc is not None:
            return rc
        if sub == 'take':
            return self.take(rest, stdin, out)
        if sub == 'adopt':
            return self.adopt(rest, stdin, out)
        if sub == 'queue' and not rest:
            out.write(self.queue_text())
            return OK
        if sub == 'status' and not rest:      # its own status, apart from the proc's K/state
            try:
                with open(os.path.join(self.dir, 'status')) as fh:
                    out.write(fh.read())
            except OSError:
                out.write(self.status_now() + '\n')
            return OK
        if sub == 'readings':
            return ecakstat.readings(self, rest, out)
        if sub in BUTTONS:
            return getattr(self, BUTTONS[sub])(rest, out)
        if sub in ('queue', 'status'):
            raise UsageError(f'eca-kernel {sub} takes no arguments (nothing done); {USAGE}')
        raise L.unknown_word(sub, HELP, 'eca-kernel')
