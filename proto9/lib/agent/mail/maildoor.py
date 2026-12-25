# maildoor.py: the agent's mail door X/agent/mail/door/: its .sock (one letter a call) and taking in its spool; a mixin.
# The door holds only what a sender needs: .sock and spool/ (a sender puts a letter there itself, running nothing of X's:
# mailput.deliver -> put_to). .sock takes put (one letter) and help; anything else is refused, exit 2, and said in X/log,
# at most once a minute for the same caller and call. spool/ holds letters put while X is stopped (X/agent/mail/spool,
# where ./mail-exec puts them, is taken in too).
# DoorMixin (a mixin of agent.Agent): the door's .sock and taking in the spool; place_door: making the folder at start.
# PLUG: mail's plug (agentmail's MailMixin and DoorMixin).
import io, json, os, struct, socket, threading, time

import aos_boxof
import aos_lib as L
import mailspool as M
from agenthelpflags import SEND_FLAGS
from agentmail import MailMixin
from mailspool import PUT_ROW

NOTE_EVERY = 60       # ours: the same refusal (caller, call) is said in X/log at most once in 60 s ...
NOTE_MAX = 20         # ... and at most 20 lines of the door in X/log in 60 s, all callers together
ARGV_SHOWN = 100      # ours: the refused call is cut to 100 characters in the log
DOOR_CONNS = 32       # ours: the door's .sock answers at most 32 calls at once (more: closed unread),
DOOR_WAIT = 10        # a call's whole request (first line and letter) must come within 10 s,
DOOR_LINE = 4096      # its first line is at most 4 KiB (a letter's put is 4 bytes),
DOOR_BODY = 2 * M.MAIL_MAX     # and at most 2 MiB is read after it (one too big is read to here, so its sender hears why)


def door_dir(proc):
    return os.path.join(proc, 'agent', 'mail', 'door')


def place_door(proc):
    """X/agent/mail/door/ when the agent starts (the same time as X/agent/mail/.exec): spool/; X/agent/mail/spool too
    (where ./mail-exec puts a letter): both are taken in (DoorMixin.spool_dirs), nothing put before is lost."""
    d = door_dir(proc)
    if os.path.islink(d) or (os.path.lexists(d) and not os.path.isdir(d)):
        os.unlink(d)
    os.makedirs(os.path.join(d, 'spool'), exist_ok=True)
    os.makedirs(M.spool_dir(proc), exist_ok=True)      # X/agent/mail/spool too: a sender that can write it puts letters there


class DoorMixin:
    """The door's .sock and taking in the spool (a mixin of agent.Agent)."""

    def mail_init(self):
        """Agent.__init__ (PLUG 'at' init): "The mailbox is carried on" in aos-spec/agent/mail."""
        self.mail, self.mail_taking = self.mail_new(), threading.Lock()

    def mail_box_use(self):
        """(with self.cv held) [the unread letters received, the bytes of their JSON, {sender: [its letters, their bytes]}] (a size
        is worked out once). A letter's sender: mail_who's."""
        sizes = self.__dict__.setdefault('mail_sizes', {})      # n -> the bytes of its JSON
        use = [0, 0, {}]
        for r in self.mail['box']:
            if r['dir'] == 'in' and not r['seen']:
                if r['n'] not in sizes:
                    sizes[r['n']] = len(json.dumps(r['letter'], ensure_ascii=False).encode())
                self.mail_count(use, r, sizes[r['n']])
        return use

    @staticmethod
    def mail_count(use, row, size):
        """The unread letter of row, size bytes, added to use (mail_box_use's)."""
        its = use[2].setdefault(row.get('by') or M.from_of(row['letter']), [0, 0])
        for u in (use, its):
            u[0], u[1] = u[0] + 1, u[1] + size

    @staticmethod
    def mail_who(letter):
        """Called from the handler of a put: whose share the letter counts in. -> (the sender, what its row keeps of it). A caller
        shut in: the instance its box belongs to (aos_boxof), whatever "from" says; any other: "from", its own word."""
        pid, who = L.peer_pid(), M.from_of(letter)
        by = aos_boxof.boxed_in(pid) if pid else ''
        return by or who, {'by': by} if by and by != who else {}

    def mail_full_why(self, more=0, use=None, who=None):
        """(with self.cv held) Why the mailbox takes no new letter (more = the size of the one coming), or None: the
        unread letters received are at the limit already, or would be over its bytes with it (mail/limits.json, else 2000
        letters and 32 MiB); or those of its sender who are, at the limits of one sender."""
        use = use or self.mail_box_use()
        n, b = use[:2]
        lim = M.limits_of(self.proc)
        letters, most = lim.letters, lim.bytes
        if lim.why:
            self.door_note(('limits', lim.why), lim.why)
        if more > most:
            return (f'the letter is {more} bytes as kept and this mailbox takes at most {most} bytes of unread letters, set in the '
                    f"receiver's agent/mail/{M.LIMITS_FILE}: it does not fit however many are read")
        if n >= letters or b + more > most:
            return (f'the mailbox is full ({n} unread letters, {b} bytes; it keeps at most {letters} unread letters or {most} '
                    f"bytes of them, set in the receiver's agent/mail/{M.LIMITS_FILE}): it takes letters again once some are read")
        if who is None:
            return None
        n, b = use[2].get(who, (0, 0))
        if more > lim.sender_bytes:
            return (f'the letter is {more} bytes as kept and this mailbox takes at most {lim.sender_bytes} bytes of unread letters from '
                    f"one sender, set in the receiver's agent/mail/{M.LIMITS_FILE}: it does not fit however many are read")
        if n >= lim.sender_letters or b + more > lim.sender_bytes:
            return (f'one sender\'s share of the mailbox is full ({n} unread letters, {b} bytes from it; at most {lim.sender_letters} '
                    f"letters or {lim.sender_bytes} bytes, set in the receiver's agent/mail/{M.LIMITS_FILE}): it takes letters from "
                    f'{M.shown(who)} again once some are read')
        return None

    def mail_hold(self, use):
        """-> spool_take's hold: a letter whose sender has its share of the mailbox (use, which grows as letters are taken in)
        waits in the spool until some of its letters are read. Whose each waiting one is, is kept until the next look: not read again
        for every mail command."""
        old, new, lim = self.__dict__.get('mail_waits', {}), {}, M.limits_of(self.proc)
        self.mail_waits = new

        def hold(name, raw=None):
            who = old.get(name) if raw is None else M.sender_of(raw)
            n, b = use[2].get(who, (0, 0))
            if who is None or (n < lim.sender_letters and b < lim.sender_bytes):
                return False
            new[name] = who
            self.door_note(('share',), 'one sender has its share of the mailbox: its letters left in the spool until some are read')
            return True
        return hold

    def spool_dirs(self):
        """door/spool (the door's) and X/agent/mail/spool (./mail-exec's): both read the same way."""
        return [M.door_spool_dir(self.proc), M.spool_dir(self.proc)]

    def mail_take_spool(self):
        """"Taking in letters at start" in aos-spec/agent/mail: take in what was put in the spool while it was stopped (in the order it came), read as input
        nobody vouches for (mailspool.spool_take). One it cannot read is deleted: no number, no event, nobody told; one
        English line in X/log, the reason only ("Unreadable letters are deleted" in aos-spec/agent/mail). One call at a time:
        each counts what the box holds. -> the rows taken in."""
        with self.mail_taking:
            return self.mail_take_now()

    def mail_settle(self):
        """(with mail_taking held) "Receiving" in aos-spec/agent/mail: save the mailbox, then take away the spool files of the
        letters it holds. self.mail['taken'], saved with it: the files read and not yet taken away."""
        with self.cv:
            taken = list(self.mail.get('taken') or ())
        if not taken:
            return
        try:
            self.save()
        except OSError as e:      # nothing is deleted; the next take tries again
            self.door_note(('save',), f'could not save the mailbox ({e.strerror or e}): the letters stay in the spool too until it is saved')
            return
        left = M.spool_drop(self.spool_dirs(), taken)
        with self.cv:
            if left:
                self.mail['taken'] = left
            else:
                self.mail.pop('taken', None)

    def mail_take_now(self):
        self.mail_settle()      # first, full or not: files of a cut between save and delete, or of a failed save
        rows = []
        with self.cv:
            use = self.mail_box_use()
            if self.mail_full_why(use=use):      # the mailbox is full: the letters wait in the spool until some are read
                self.door_note(('full',), 'the mailbox is full: letters left in the spool until some are read')
                return rows
        with self.cv:
            taken = list(self.mail.get('taken') or ())
        g = M.spool_take(self.spool_dirs(), hold=self.mail_hold(use), taken=taken)
        try:
            self.mail_take_from(g, rows, use)
        finally:
            g.close()
        if rows:
            self.mail_settle()      # one save for the batch
        return rows

    def mail_take_from(self, g, rows, use):
        for raw, what, ref in g:
            if raw is None:      # not a plain file, or too big: what it did, one line (the name is not said: anyone may pick it)
                self.door_note(('spool', what), what)
                continue
            try:
                letter, why = M.check_letter(raw, new=False)      # put before: taken as the .exec took it ("When R is running or stopped" in aos-spec/agent/mail)
            except Exception as e:      # whatever a sender wrote there must not stop the agent from starting
                letter, why = None, f'cannot be read ({type(e).__name__})'
            if why:
                why = why.split(' (')[0]
                M.spool_drop(self.spool_dirs(), [ref])
                self.door_note(('spool', why), f'deleted a letter it could not read ({why})')
                continue
            with self.cv:
                row = {'n': self.mail_alloc(), 'dir': 'in', 'seen': False, 'letter': letter}
                self.mail['box'].append(row)
                self.mail.setdefault('taken', []).append(ref)      # in the same hold: a save has both or neither
                size = self.mail_sizes[row['n']] = len(json.dumps(letter, ensure_ascii=False).encode())
                self.mail_count(use, row, size)
                full = self.mail_full_why(use=use)
            rows.append(row)
            if full:      # the rest wait in the spool (taken when some are read: every mail command takes the spool in)
                self.door_note(('full',), 'the mailbox is full: letters left in the spool until some are read')
                break
        return rows

    def door_serve(self):
        """X/agent/mail/door/.sock (taken away with the others the moment it starts to stop: "Remove socks first when stopping" in aos-spec/agent/mail)."""
        self.door_notes, self.door_lock = {}, threading.Lock()
        lim = L.SockLimits(line_max=DOOR_LINE, wait=DOOR_WAIT, conns=DOOR_CONNS, body_max=DOOR_BODY, whole=True,
                           idle=lambda: M.limits_of(self.proc).idle_seconds)
        self.srvs.append(L.serve(os.path.join(door_dir(self.proc), '.sock'), self.door_call, 'agent', lim))

    def door_call(self, argv, stdin, out):
        """The door takes put (one letter on stdin, at most MAIL_MAX bytes), handled as any put ("put" in aos-spec/agent/mail); nothing else."""
        rc = L.help_at(argv, [PUT_ROW, L.HELP_ROW], out)      # "help" in aos-spec/base/call: help, help put, put help; nothing done
        if rc is not None:
            return rc
        if argv != ['put']:
            if argv:      # an empty call is someone looking whether it answers: not said
                self.door_refused(argv, stdin)
            out.write(L.err_text(f'{door_dir(self.proc)} is a mail door: it takes letters only (put, the letter on stdin: '
                                 '"put" in aos-spec/agent/mail). Nothing was done; this call is not passed on to the agent'))
            return 2
        data = stdin.read(M.MAIL_MAX + 1)
        if len(data) > M.MAIL_MAX:
            for _ in range(256):      # read on (to DOOR_BODY: it ends there), so the sender is not cut off before it hears why
                if not stdin.read(1 << 16):
                    break
            out.write(L.err_text(f'mail put: not taken: {M.too_big_why()}'))
            return 1
        try:
            return self.h_mail(['put'], io.BytesIO(data), out)
        finally:
            self.save()

    def door_refused(self, argv, stdin):
        who, claim = caller_of(stdin)
        call = L.one_line(' '.join(''.join('?' if M.is_ctl(c) else c for c in a) for a in argv))
        call = call if len(call) <= ARGV_SHOWN else call[:ARGV_SHOWN] + '...'
        self.door_note(('door', claim, ' '.join(argv[:2])[:40]),      # the same caller: by the root it names, not the pid
                       f'the mail door refused a call that is not a letter from {who}: "{call}"')

    def door_note(self, key, line):
        """One line in X/log (the form of "mail's log" in aos-spec/agent/mail), at most once in NOTE_EVERY s for the same key and NOTE_MAX lines in
        NOTE_EVERY s in all; what was left out is counted on the next line said."""
        now = time.monotonic()
        lock = getattr(self, 'door_lock', None) or threading.Lock()
        with lock:
            notes = self.__dict__.setdefault('door_notes', {})
            g = notes.setdefault(None, [now, 0, 0])       # all keys: [window start, lines said, lines left out]
            if now - g[0] >= NOTE_EVERY:
                g[:] = [now, 0, g[2]]
            t0, n = notes.get(key, (None, 0))
            if (t0 is not None and now - t0 < NOTE_EVERY) or g[1] >= NOTE_MAX:
                if t0 is not None and now - t0 < NOTE_EVERY:
                    notes[key] = (t0, n + 1)
                else:
                    g[2] += 1
                return
            if len(notes) > 256:
                for k in [k for k, v in notes.items() if k is not None and now - v[0] >= NOTE_EVERY]:
                    del notes[k]
            notes[key] = (now, 0)
            g[1] += 1
            other, g[2] = g[2], 0
        more = [f'{n} more like it in the last {NOTE_EVERY} s'] * bool(n) + [f'{other} other lines left out'] * bool(other)
        L.logline('mail', line + (f' ({"; ".join(more)})' if more else ''))


def caller_of(stdin):
    """Who is calling, as far as it says: the pid on the other end of the .sock and the root its environment names
    (AOS_AGENT_SELF, else AOS_PROC_SELF: its own word, not checked). -> (English, the root or None)."""
    try:
        s = stdin.raw._sock
        pid = struct.unpack('3i', s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i')))[0]
    except (AttributeError, OSError, struct.error):
        return 'an unknown caller', None
    root = None
    try:
        with open(f'/proc/{pid}/environ', 'rb') as fh:
            env = dict(v.split(b'=', 1) for v in fh.read(1 << 16).split(b'\0') if b'=' in v)
        root = env.get(b'AOS_AGENT_SELF') or env.get(b'AOS_PROC_SELF')
    except OSError:
        pass
    if root:
        r = ''.join('?' if M.is_ctl(c) else c for c in root.decode('utf-8', 'replace'))[:200]
        return f'pid {pid} (which says it is {r})', r
    return f'pid {pid}', None


PLUG = {'name': 'mail', 'mixins': (MailMixin, DoorMixin),     # this extension's plug (agent_plug.py)
        'calls': {('agent', 'mail'): 'h_mail'},
        'help': {'rows': {('agent',): ('timer', [('mail', 'the mailbox: send, ls, show, rm, put')]),
                          ('agent', 'mail'): (None, [('send --to <root> | --re <n> [title...]', 'send a letter, the text on stdin', SEND_FLAGS),
                                                    ('ls [-a|-n K] [--new] [--in|--out] [--topic T] [-j]', 'the letters, one a line'),
                                                    ('show [--keep] [-j] <n>', 'print a letter (gone after reading unless --keep)'),
                                                    ('rm <n>...', 'delete letters'),
                                                    ('put', 'put a letter (JSON on stdin) into this mailbox; what a sender does')])}},
        'saved': {'mail': 'usage'},
        'at': {'init': 'mail_init'}}
