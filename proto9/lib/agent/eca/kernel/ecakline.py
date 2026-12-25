# ecakline.py: the eca kernel's queue as people see and move it -- queue, drop, move_to, limit ls|set.
# "eca-kernel queue lines", "drop" and "move_to" in aos-spec/agent/eca/kernel/queue; the buttons mean what the llm kernel's do ("drop", "move_to"
# in aos-spec/llm/kernel/queue; "limit" in aos-spec/impl/std/limit), but drop takes only a waiting caller: a held
# slot is returned when its CLI ends, and K never stops a CLI. A mixin of ecakpart.EcaPart.
import time

from aos_args import UsageError
import aos_lib as L
from ecakbase import BLOCKED, INT_RE, NOT_NOW, OK, number, parse, say
from ecakhelp import LIMIT_HELP
from ecakjudge import counted
from ecaklimit import Broken, fmt

BUTTON = {'--from': True}


def _total(xs, k):
    vals = [x[k] for x in xs if x['measured'] and x[k] is not None]
    return sum(vals) if vals else None


class LineMixin:
    """queue and the buttons (a mixin of ecakpart.EcaPart)."""

    def queue_text(self):
        """First line: running N[/max] waiting M; <kind> held/max for each running limit of one kind or how; mem
        bytes; cpu cores (- when nothing is measured); the limit on all ecas together while there is one (ecaktotal). Then one slot a line: number, held|orphan|waiting, seconds (held
        since given, waiting since it came), cli, how, from, memory bytes, cpu seconds (- when not measured)."""
        self.total.sync()      # a file just changed by hand is shown as it holds now
        rows, now = self.limits.snapshot(), time.time()
        with self.cv:
            held, wait = self.held(), self.waiting()
            ok = not isinstance(rows, Broken)
            top = [r for r in (rows if ok else []) if r['cost'] == 'running' and r['who'] == 'all' and r['then'] != 'warn']
            whole = [r['max'] for r in top if 'cli' not in r and 'how' not in r]
            head = [f'running {len(held)}' + (f'/{fmt(min(whole))}' if whole else '') + f' waiting {len(wait)}']
            for r in top:
                if 'cli' in r or 'how' in r:
                    n = sum(1 for x in held if counted(r, x, x))
                    head.append(f'{" ".join(r[k] for k in ("cli", "how") if k in r)} {n}/{fmt(r["max"])}')
            mem, cpu = _total(held, 'mem'), _total(held, 'cpu')
            head += [f'mem {"-" if mem is None else mem}', f'cpu {"-" if cpu is None else round(cpu, 1)}']
            part = self.total.head([x['scope'] for x in held])
            head += [part] if part else []
            head += [] if ok else ['limit table broken']
            s = '; '.join(head) + '\n'
            for e in held + wait:
                secs = int(now - (e['got'] if e['got'] is not None else e['t']))
                m = e['mem'] if e['measured'] and e['mem'] is not None else '-'
                c = round(e['usage'] / 1e6, 1) if e['measured'] and e['usage'] is not None else '-'
                s += f'{e["n"]}\t{e["state"]}\t{secs}\t{e["cli"]}\t{e["how"]}\t{e["frm"]}\t{m}\t{c}\n'
        return s

    def h_drop(self, argv, out):
        """drop <number> [<reason>...] [--from <name>]: a waiting caller leaves the line; it gets 5 with the reason."""
        words, o = parse(argv, 'drop', BUTTON)
        if not words:
            raise UsageError('eca-kernel drop: give the number of a waiting caller (from queue) (nothing done)')
        n, reason = number(words[0], 'drop'), ' '.join(' '.join(words[1:]).split())
        with self.cv:
            e, why = self.find(n, 'drop')
            if e is not None and e['state'] != 'waiting':
                why = (f'drop: slot {n} is {e["state"]}, not waiting: the eca kernel never stops a CLI; stop it at its '
                       f'agent X ({e["frm"]}): X agent ctl cancel, or X eca close for a screen; nothing done')
                e = None
            if e is not None:
                e['end'] = (BLOCKED, self.fail_text(f'dropped by {o["--from"]}' + (f': {reason}' if reason else '')))
                self.cv.notify_all()
        if e is None:
            return say(out, NOT_NOW, self.fail_text(why))
        self.log(f'drop by {o["--from"]}: take {n} (waiting; from {e["frm"]}, cli {e["cli"]}): {reason or "-"}')
        out.write(f'dropped {n} (it was waiting); its caller gets 5\n')
        return OK

    def h_move_to(self, argv, out):
        """move_to <number> [<position>] [--from <name>]: among the waiting after the move, from 0; negative from the
        end (-1 last); out of range: the nearest end. A held slot does not move."""
        words, o = parse(argv, 'move_to', BUTTON)
        if not 1 <= len(words) <= 2 or (len(words) > 1 and not INT_RE.match(words[1])):
            raise UsageError('eca-kernel move_to: give <number> [<position>] (a whole number: 0 first, -1 last) (nothing done)')
        n, pos = number(words[0], 'move_to'), int(words[1]) if len(words) > 1 else 0
        with self.cv:
            e, why = self.find(n, 'move_to')
            if e is not None and e['state'] != 'waiting':
                e, why = None, f'move_to: slot {n} is {e["state"]}; only waiting callers move; nothing done'
            if e is not None:
                wait = self.waiting()
                was = wait.index(e)
                wait.remove(e)
                p = max(0, min(len(wait), pos if pos >= 0 else len(wait) + 1 + pos))
                wait.insert(p, e)
                self.q[:] = [x for x in self.q if x not in wait] + wait
                self.dispatch()
        if e is None:
            return say(out, NOT_NOW, self.fail_text(why))
        self.log(f'move_to by {o["--from"]}: {n} from {was} to {p} of {len(wait)} waiting')
        out.write(f'{n} is {p} of {len(wait)} waiting now (0 = first; it was {was})\n')
        return OK

    def h_limit(self, argv, out):
        if not argv:
            raise L.unknown_word('', LIMIT_HELP, 'eca-kernel limit')
        rc = L.help_at(argv, LIMIT_HELP, out, 'eca-kernel limit')
        if rc is not None:
            return rc
        if argv == ['ls']:
            out.write(self.limits.ls_text())
            return OK
        if argv[0] != 'set':
            if argv[0] == 'ls':
                raise UsageError('eca-kernel limit ls takes no arguments (nothing done)')
            raise L.unknown_word(argv[0], LIMIT_HELP, 'eca-kernel limit')
        words, o = parse(argv[1:], 'limit set', BUTTON)
        if len(words) != 2:
            raise UsageError('usage: eca-kernel limit set <number> <max> [--from <name>] (nothing done)')
        rc, text = self.limits.set_max(*words)
        if rc:
            return say(out, rc, self.fail_text(text.strip()))
        self.log(f'limit set by {o["--from"]}: {text.splitlines()[0]}')
        why = self.total.sync()
        with self.cv:
            self.dispatch()      # the waiting are judged again on the new table ("Judging" in the limit spec)
        out.write(text + (why + '\n' if why else ''))
        return OK
