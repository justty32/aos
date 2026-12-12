# maildoor.py: the agent's mail door (line alt-door-1212) -- X/agent/mail/door/ holds only what a sender needs: .exec (the delivery program, a zip of ./mail-door and what it imports, a real file: a proc shut in by a namespace sees only this folder), .sock (takes one call, put: one letter; anything else is refused, exit 2, and said in X/log, at most once a minute for the same caller and call) and spool/ (letters put while X is stopped by a sender that sees only the door; X/agent/mail/spool, where they go otherwise, is taken in too). DoorMixin (a mixin of agent.Agent): the door's .sock and taking in the spool; place_door: making the folder when the agent starts.
import io, json, os, struct, socket, threading, time, zipfile

import aoslib as L
import mailspool as M

HERE = os.path.dirname(os.path.realpath(__file__))
DOOR_PROG = os.path.join(HERE, 'mail-door')
PACKED = (('__main__.py', DOOR_PROG), ('mailspool.py', os.path.join(HERE, 'mailspool.py')),
          ('aosreq.py', os.path.join(L.AOS_DIR, 'aosreq.py')), ('aoswire.py', os.path.join(L.AOS_DIR, 'aoswire.py')))
NOTE_EVERY = 60       # ours: the same refusal (caller, call) is said in X/log at most once in 60 s ...
NOTE_MAX = 20         # ... and at most 20 lines of the door in X/log in 60 s, all callers together
ARGV_SHOWN = 100      # ours: the refused call is cut to 100 characters in the log
DOOR_CONNS = 32       # ours (line alt-door-1212): the door's .sock answers at most 32 calls at once (more: closed unread),
DOOR_WAIT = 10        # a call's whole request (first line and letter) must come within 10 s,
DOOR_LINE = 4096      # its first line is at most 4 KiB (a letter's put is 4 bytes),
DOOR_BODY = 2 * M.MAIL_MAX     # and at most 2 MiB is read after it (one too big is read to here, so its sender hears why)
BOX_LETTERS = 2000    # ours (line alt-door-1212): a mailbox takes no new letter while it holds 2000 unread ones ...
BOX_BYTES = 32 << 20  # ... or 32 MiB of unread letters (their JSON); it takes them again once some are read


def deliver(to, data, procs=None, cwd=None, timeout=30):
    """mail rule 4, the sender's side (mail send): run the receiver's delivery program with the letter (data) on
    stdin -- its door's .exec, else (no door: a receiver from before it) its agent/mail/.exec; a door that is there but
    cannot be looked at, or fails, is not gone around. What comes back is not believed as it is (line alt-door-1212):
    the exit code says taken or not; the output is read to M.REPLY_MAX bytes within timeout s, and shown only as one
    line, cut, labeled as the receiver's (M.said_text) -- unless it is the known "not running" line.
    -> (exit code, the line to show or ''). Kept in one function: whoever changes how a sender delivers changes this."""
    prog = os.path.join(door_dir(to), '.exec')
    try:
        os.lstat(prog)
    except (FileNotFoundError, NotADirectoryError):      # no door: a receiver from before it
        prog = os.path.join(to, 'agent', 'mail', '.exec')
    except OSError as e:      # there, but not to be looked at (a folder of mode 000, ...): not gone around
        return 1, (f'cannot look at {prog} ({e.strerror or e}); not tried another way (mail rule 4). Whoever runs '
                   f'{to} can fix its mail door (its folder must be readable and searchable).')
    ran = {}
    rc, said = L.run_capture(prog, ['put'], data, timeout=timeout, procs=procs, cwd=cwd, nostart=ran,
                             maxout=M.REPLY_MAX)
    said = said or ''
    if rc == 0:
        line = said.strip('\n')
        return 0, ('' if not line else line if line == M.not_running_text(to) else M.said_text(to, line))
    if ran or said in (f'timed out after {timeout:g} s\n', f'its output was longer than {M.REPLY_MAX} bytes: stopped, '
                       'the rest not read\n'):      # run_capture's own words: it could not be run, or it was stopped
        return rc, said.strip('\n')
    return rc, M.said_text(to, said)


def door_dir(proc):
    return os.path.join(proc, 'agent', 'mail', 'door')


def packed():
    """The bytes of door/.exec: a shebang line, then a zip of mail-door (as __main__.py) and the modules it imports (all
    standard library underneath); the same bytes each time (fixed dates), so a start that finds it as it is leaves it."""
    b = io.BytesIO()
    b.write(b'#!/usr/bin/env python3\n')
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, path in PACKED:
            with open(path, 'rb') as fh:
                data = fh.read()
            zi = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data, zipfile.ZIP_DEFLATED)
    return b.getvalue()


def place_door(proc):
    """X/agent/mail/door/ when the agent starts (the same time as X/agent/mail/.exec): .exec (written whole, then renamed
    in; left as it is when it is already the same) and spool/; X/agent/mail/spool too (where ./mail-exec, and mail-door
    for a sender that can write it, put a letter): both are taken in (DoorMixin.spool_dirs), nothing put before is lost."""
    d = door_dir(proc)
    if os.path.islink(d) or (os.path.lexists(d) and not os.path.isdir(d)):
        os.unlink(d)
    os.makedirs(os.path.join(d, 'spool'), exist_ok=True)
    os.makedirs(M.spool_dir(proc), exist_ok=True)      # X/agent/mail/spool too: a sender that can write it puts letters there
    e, want = os.path.join(d, '.exec'), packed()
    try:
        with open(e, 'rb') as fh:
            same = not os.path.islink(e) and fh.read() == want
    except OSError:
        same = False
    if not same or not os.access(e, os.X_OK):
        tmp = os.path.join(d, f'.exec.{os.getpid()}.tmp')
        try:
            with open(tmp, 'wb') as fh:
                fh.write(want)
            os.chmod(tmp, 0o755)
            os.replace(tmp, e)
        except OSError as x:      # shut in by a namespace: the kernel put its own there, read-only (kernns.mail_guard)
            L.logline('agent', f'warning: {e} is left as the kernel put it ({x.strerror or x})')
            try:
                os.unlink(tmp)
            except OSError:
                pass


class DoorMixin:
    """The door's .sock and taking in the spool (a mixin of agent.Agent)."""

    def mail_box_use(self):
        """(with self.cv held) [the unread letters received, the bytes of their JSON] (a size is worked out once)."""
        sizes = self.__dict__.setdefault('mail_sizes', {})      # n -> the bytes of its JSON
        use = [0, 0]
        for r in self.mail['box']:
            if r['dir'] == 'in' and not r['seen']:
                if r['n'] not in sizes:
                    sizes[r['n']] = len(json.dumps(r['letter'], ensure_ascii=False).encode())
                use[0], use[1] = use[0] + 1, use[1] + sizes[r['n']]
        return use

    def mail_full_why(self, more=0, use=None):
        """(with self.cv held) Why the mailbox takes no new letter (more = the size of the one coming), or None: the
        unread letters received are BOX_LETTERS already, or would be over BOX_BYTES with it."""
        n, b = use or self.mail_box_use()
        if n >= BOX_LETTERS or b + more > BOX_BYTES:
            return (f'the mailbox is full ({n} unread letters, {b} bytes; it keeps at most {BOX_LETTERS} unread letters '
                    f'or {BOX_BYTES} bytes of them): it takes letters again once some are read')
        return None

    def spool_dirs(self):
        """door/spool (the door's) and X/agent/mail/spool (./mail-exec's, and an older agent's): both read the same way."""
        return [M.door_spool_dir(self.proc), M.spool_dir(self.proc)]

    def mail_take_spool(self):
        """agent rule 58: take in what was put in the spool while it was stopped (in the order it came), read as input
        nobody vouches for (mailspool.spool_take). One it cannot read is deleted: no number, no event, nobody told; one
        English line in X/log, the reason only (mail rule 5). -> the rows taken in."""
        rows = []
        with self.cv:
            use = self.mail_box_use()
            if self.mail_full_why(use=use):      # the mailbox is full: the letters wait in the spool until some are read
                self.door_note(('full',), 'the mailbox is full: letters left in the spool until some are read')
                return rows
        g = M.spool_take(self.spool_dirs())
        try:
            return self.mail_take_from(g, rows, use)
        finally:
            g.close()

    def mail_take_from(self, g, rows, use):
        for raw, what in g:
            if raw is None:      # not a plain file, or too big: what it did, one line (the name is not said: anyone may pick it)
                self.door_note(('spool', what), what)
                continue
            try:
                letter, why = M.check_letter(raw, new=False)      # put before: taken as the .exec took it (mail 0.6.0, 0.7.0 rule 4)
            except Exception as e:      # whatever a sender wrote there must not stop the agent from starting
                letter, why = None, f'cannot be read ({type(e).__name__})'
            if why:
                why = why.split(' (')[0]
                self.door_note(('spool', why), f'deleted a letter it could not read ({why})')
                continue
            with self.cv:
                row = {'n': self.mail_alloc(), 'dir': 'in', 'seen': False, 'letter': letter}
                self.mail['box'].append(row)
                size = self.mail_sizes[row['n']] = len(json.dumps(letter, ensure_ascii=False).encode())
                use[0], use[1] = use[0] + 1, use[1] + size
                full = self.mail_full_why(use=use)
            rows.append(row)
            if full:      # the rest wait in the spool (taken when some are read: every mail command takes the spool in)
                self.door_note(('full',), 'the mailbox is full: letters left in the spool until some are read')
                break
        return rows

    def door_serve(self):
        """X/agent/mail/door/.sock (taken away with the others the moment it starts to stop: agent rule 60)."""
        self.door_notes, self.door_lock = {}, threading.Lock()
        lim = L.SockLimits(line_max=DOOR_LINE, wait=DOOR_WAIT, conns=DOOR_CONNS, body_max=DOOR_BODY, whole=True)
        self.srvs.append(L.serve(os.path.join(door_dir(self.proc), '.sock'), self.door_call, 'agent', lim))

    def door_call(self, argv, stdin, out):
        """The door takes put (one letter on stdin, at most MAIL_MAX bytes), handled as any put (mail rule 4); nothing else."""
        if argv != ['put']:
            if argv:      # an empty call is someone looking whether it answers (mail-door, mail-exec): not said
                self.door_refused(argv, stdin)
            out.write(L.err_text(f'{door_dir(self.proc)} is a mail door: it takes letters only (put, the letter on stdin: '
                                 'mail rule 4). Nothing was done; this call is not passed on to the agent'))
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
        """One line in X/log (mail rule 11's form), at most once in NOTE_EVERY s for the same key and NOTE_MAX lines in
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
