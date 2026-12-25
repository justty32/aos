# ecaktake.py: take and adopt -- one slot held by one open connection, from the queue to its return (or its orphan).
# "take", "adopt", "How long a slot is held", "orphan" and "When the eca kernel stops" in aos-spec/agent/eca/kernel: take answers "slot <number> <key>" when the slot is
# given and stays open; the slot is returned when the holding connection is gone (proclib.hung_up), not by a word;
# its scope still holding processes makes it an orphan, counted until empty. adopt moves the slot to another
# connection (the one before then ends, exit 0), and may change its how if the table lets it. At ctl stop the waiting and new ones answer stopping (1) and the
# held connections are closed by K (1); the CLIs are never touched. A mixin of ecakpart.EcaPart.
import os, select, threading

from aos_args import UsageError
import proclib as P
from ecakbase import CLI_RE, HOWS, OK, NOT_NOW, number, parse, say
from ecakmeasure import populated
from ecakturn import entry

TAKE_FLAGS = {'--nowait': False, '--again': False, '--how': True, '--from': True}
ADOPT_FLAGS = {'--how': True}


class TakeMixin:
    """take, adopt and how a slot ends (a mixin of ecakpart.EcaPart)."""

    def take(self, argv, stdin, out):
        words, o = parse(argv, 'take', TAKE_FLAGS)
        how = o.get('--how', 'turn')
        if len(words) != 1 or not CLI_RE.match(words[0]) or how not in HOWS:
            raise UsageError('usage: eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]; '
                             '<cli> is one lowercase word (claude, codex, pi, agy) (nothing done)')
        me = object()
        self.total.sync()      # before the slot is given: eca-run then finds the slice as the table says
        with self.cv:
            self.n += 1
            e = entry(self.n, words[0], how, o['--from'], me)
            if self.stopping:
                e['end'] = (NOT_NOW, self.fail_text('stopping'))
            else:
                self.q.append(e)
                if '--again' in o:       # its CLI runs already (K started again): given even over a limit; its cpu
                    e['base'] = None     # is counted from its first reading (ecakmeasure.apply)
                    self.give(e)
                else:
                    self.dispatch()
                if e['state'] == 'waiting' and e['end'] is None and '--nowait' in o:
                    e['end'] = (NOT_NOW, self.fail_text(f'no slot now (--nowait): {e["wait_on"]}'))
        try:
            self.update_state()
            got = self.wait_given(e, out)
        except BaseException:      # an error of ours: never a caller left in the queue, nor a slot nobody holds
            if e['state'] != 'waiting':
                self.release(e, me)
            else:
                self.leave(e)
            raise
        if got is not None:      # not given: out of the queue, one ledger line (sec null)
            self.leave(e)
            self.book(e, got[0])
            return say(out, *got) if got[0] is not None else OK
        out.write(f'slot {e["n"]} {e["key"]}\n')
        return self.hold(e, me, stdin, out)

    def wait_given(self, e, out):
        """Wait in the queue, no timeout. -> None (given), or (exit code, text) of its end: stopping, refused, dropped,
        --nowait, broken; (None, '') when the caller hung up while it waited."""
        with self.cv:
            while e['state'] == 'waiting':
                if e['end'] is not None:
                    return e['end']
                if self.stopping:
                    return NOT_NOW, self.fail_text('stopping')
                if P.hung_up(out):
                    return None, ''
                self.cv.wait(0.2)
        return None

    def adopt(self, argv, stdin, out):
        words, o = parse(argv, 'adopt', ADOPT_FLAGS)
        how = o.get('--how')
        if len(words) != 2 or (how is not None and how not in HOWS):
            raise UsageError('usage: eca-kernel adopt <number> <key> [--how turn|screen] (nothing done)')
        n, me, was = number(words[0], 'adopt'), object(), None
        with self.cv:      # one hold: judged, its how changed and adopted before anyone else is judged
            e, why = self.find(n, 'adopt')
            if e is not None and (e['state'] != 'held' or e['owner'] is None):
                e, why = None, f'adopt: {n} is {e["state"] if e["state"] != "held" else "being returned"}, not held; nothing done'
            if e is not None and e['key'] != words[1]:
                e, why = None, f'adopt: that is not the key of slot {n}; nothing done'
            if e is not None and self.stopping:
                e, why = None, 'stopping'
            if e is not None and how not in (None, e['how']):      # "adopt" in aos-spec/agent/eca/kernel
                no = self.how_why(e, how)
                if no:      # the holder and its how stay as they were
                    self.log(f'refused adopt {n} (from {e["frm"]}, cli {e["cli"]}, {e["how"]} -> {how}): {no}')
                    e, why = None, f'adopt: {no}; nothing changed'
                else:
                    was, e['how'] = e['how'], how
            if e is not None:
                e['owner'] = me
                self.cv.notify_all()      # the connection that held it ends (hold)
                if was:
                    self.dispatch()      # a caller waiting on a limit for the old how may go now
        if e is None:
            return say(out, NOT_NOW, self.fail_text(why))
        hows = f'{was} -> {e["how"]}' if was else e['how']
        self.log(f'adopt: slot {n} ({e["cli"]}, {hows}, from {e["frm"]}) is held by another connection now')
        out.write(f'slot {n} {e["key"]}\n')
        return self.hold(e, me, stdin, out)

    def hold(self, e, me, stdin, out):
        """The connection me holds e until it is gone, e is adopted away (0) or K stops (1). Its stdin may bring one
        line "scope <cgroup path>" (eca-run's), read on a thread of its own that wakes this one the moment the
        connection is gone (watch); the look every 0.5 s is only a backstop."""
        try:
            threading.Thread(target=self.watch, args=(e, me, stdin, os.dup(stdin.fileno())), daemon=True).start()
            while True:
                with self.cv:
                    if e['owner'] is not me:
                        return OK
                    if self.stopping or P.hung_up(out):
                        break
                    self.cv.wait(0.5)
        finally:      # every way out returns the slot (or makes it an orphan), unless another connection holds it now
            self.release(e, me)
        return say(out, NOT_NOW, self.fail_text('stopping')) if self.stopping else OK

    def watch(self, e, me, stdin, fd):
        """The holder's lines until its stdin ends; then, once the whole connection is gone (POLLHUP on fd, a dup of
        the connection: a holder may shut its writing half first, as aos req does when its own stdin ends), hold is
        woken at once, so the slot is free for the next caller as soon as its holder has exited. fd is closed here."""
        try:
            for line in stdin:
                w = line.decode('utf-8', 'replace').split()
                if len(w) == 2 and w[0] == 'scope':
                    self.set_scope(e, me, w[1])
        except (OSError, ValueError):
            pass
        try:
            po = select.poll()
            po.register(fd, select.POLLHUP)
            po.poll()      # no busy loop: hold ending shuts the connection down (aos_serve), which wakes this too
        except OSError:
            pass
        finally:
            os.close(fd)
        with self.cv:
            self.cv.notify_all()

    def release(self, e, me):
        """The holder me is gone (or K stops): the slot is returned, unless its scope still holds processes (an
        orphan, counted until it is empty; not while K stops: nothing is kept across a restart)."""
        with self.cv:
            if e['owner'] is not me:
                return
            e['owner'] = None
        if e['scope'] and not self.stopping and populated(e['scope']):
            with self.cv:
                e['state'] = 'orphan'
            self.log(f'orphan: slot {e["n"]} ({e["cli"]}, from {e["frm"]}): its holder left, its scope still has '
                     'processes; counted until it is empty')
            return
        self.finish(e, 'stopping' if self.stopping else '')

    def finish(self, e, why=''):
        """A slot ends: its last reading, out of the queue, the waiting judged again, one ledger line (rc null)."""
        self.read_last(e)
        self.leave(e)
        self.book(e, None)
        if why:
            self.log(f'slot {e["n"]} ({e["cli"]}, from {e["frm"]}) returned: {why}')

    def leave(self, e):
        with self.cv:
            if e in self.q:
                self.q.remove(e)
                self.dispatch()
        self.update_state()
