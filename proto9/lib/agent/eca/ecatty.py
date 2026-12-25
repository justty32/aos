# ecatty.py: the relayed terminal of "eca open -a": the records both sides use, clean(), the leave keys, and relay(X), the caller's side ("open -a" in aos-spec/agent/eca).
# The other end may be a shut-in agent and is not trusted: the leave keys are seen here only, nothing here blocks on it, and the terminal is put back however this ends.
import math
import os
import re
import select
import signal
import socket
import struct
import termios
import time
import tty

import aos_path  # noqa: F401
import aos_req
from aos_sock import NotOk, connect
from aos_wire import NO_TRAILER, Unframe, argv_line

# ---------- records, caller -> agent: one kind byte, a 2-byte big-endian length, that many bytes; d = typed bytes, w = rows and cols ----------

DATA_MAX = 65535


def record(kind, data):
    """One record (kind b'd' or b'w'); data at most DATA_MAX bytes."""
    return kind + struct.pack('>H', len(data)) + data


def size_record(rows, cols):
    return record(b'w', struct.pack('>HH', rows, cols))


class Records:
    """The reading side: feed(bytes) yields (kind, data) for each record now whole; ValueError at anything else."""
    def __init__(self):
        self.buf = bytearray()

    def feed(self, b):
        self.buf += b
        i = 0
        try:
            while len(self.buf) - i >= 3:
                kind, n = bytes(self.buf[i:i + 1]), struct.unpack_from('>H', self.buf, i + 1)[0]
                if kind not in (b'd', b'w') or (kind == b'w' and n != 4):
                    raise ValueError(f'not a record: kind {kind!r}, length {n}')
                if len(self.buf) - i < 3 + n:
                    return
                data, i = bytes(self.buf[i + 3:i + 3 + n]), i + 3 + n
                yield kind, data
        finally:
            del self.buf[:i]


# whole escape sequences first (CSI; OSC, DCS, APC, PM, SOS up to BEL or ST; any other ESC x), then what is left of the control characters
_SEQ = re.compile(r'\x1b(?:\[[0-?]*[ -/]*[@-~]|[\]P_^X][^\x07\x1b]*(?:\x07|\x1b\\)|[ -/]*[0-~])')
_CTL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]')


def clean(text):
    """str or bytes from the other end -> str safe to print: no escape sequences, no control characters but newline and tab."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode('utf-8', 'replace')
    return _CTL.sub('', _SEQ.sub('', text))


# ---------- the leave keys: Ctrl-] then d, the first one the person's to choose ----------

LEAVE_ENV = 'AOS_ECA_LEAVE_KEY'      # read on the caller's side only, so the other side cannot keep the person in
LEAVE_KEY = 'C-]'                    # the first leave key when the person names none


def leave_key(text):
    """'C-x' (x a letter other than g h i j m; the last four a terminal sends for Backspace, Tab and Enter, or ] or \\; letters in any
    case) -> the same in tmux's spelling, C-a or C-]; anything else: None. C-g too: its byte, BEL, ends a string the terminal
    sends (a reported title), so a screen could keep the person in."""
    m = re.fullmatch(r'[Cc]-([a-fk-ln-zA-FK-LN-Z\]\\])', text)
    return 'C-' + m.group(1).lower() if m else None


def leave_why(named):
    """The line "eca open -a" prints for AOS_ECA_LEAVE_KEY=named when leave_key gave None."""
    if named in ('C-g', 'c-g', 'C-G', 'c-G'):
        why = 'C-g is also BEL (0x07), with which a screen could keep you in; choose another key'
    else:
        why = 'give C-x, x a letter other than g h i j m, or ] or \\'
    return clean(f'eca open -a: {LEAVE_ENV}={named[:40]!r} is not a leave key: {why}; nothing opened')


def old_agent(X):
    """The one sentence for a caller whose first leave key the agent at X does not know."""
    return f'eca open -a: the agent at {X} was started by an older aos and takes only Ctrl-] (start it again once, or unset {LEAVE_ENV})'


def key_name(key):
    """'C-a' -> 'Ctrl-A', as it is shown."""
    return 'Ctrl-' + key[2:].upper()


GROUND, ESC, CSI, SS3, STRING, MOUSE = range(6)
_C1 = {0x8f: SS3, 0x90: STRING, 0x98: STRING, 0x9b: CSI, 0x9d: STRING, 0x9e: STRING, 0x9f: STRING}      # one-character forms of ESC x (the others end what is read)
# one key typed after Ctrl-], as no terminal answers: a character other than d (none of the C1 controls, C2 80-9F), an arrow and the like, or Alt with a letter
# or digit (not O, P, X: ESC and one of those begins a sequence); feed leaves out the leave key itself
_KEY = re.compile(rb'[^\x1bd\x80-\xff]|\xc2[\xa0-\xbf]|[\xc3-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3}'
                  rb'|\x1b(?:\[[0-9]*(?:;[0-9]+)?[A-H~]|O[A-Z]|[A-NQ-WYZa-z0-9])')
_POINTER = re.compile(rb'\x1b\[(?:<[0-9;]+[Mm]|[IO])')      # mouse and focus reports: neither typed nor asked for


class LeaveKeys:
    """LeaveKeys(key).feed(typed bytes) -> (the bytes to pass on, left). key: the first leave key, as leave_key gives it; Ctrl-] below is that key.
    Nothing is held back: all is passed on as it comes, except the d that leaves (of a sequence split over
    reads, the part already passed on is gone) and what follows it. The screen may have switched the terminal to another key encoding, so CSI u, modifyOtherKeys
    and win32-input forms count too. A sequence that is not a key press (a reply to a query the screen made, mouse, focus) does not cancel the pending
    Ctrl-]: the screen cannot keep the person in by making the terminal talk. It may also have made the terminal send ESC [ and the like as one 8-bit
    character (S8C1T): as UTF-8 (C2 9B) or as the bare byte, both are read. Only an answerback text the person set up, or a reported title,
    cannot be told from typing. Against those there is hold, the time until which _loop writes nothing to the terminal, so that it is asked nothing new.
    It is set only after leaving was spoiled twice: a d that does not leave, also one lost in a string, at most HOLD s after a Ctrl-] (counted once
    per Ctrl-]; Ctrl-] twice is none; the time it takes to read a backlog of answers is left out, the d waits behind them). From the second one on a
    Ctrl-] sets hold 2, 4, 8 ... 64 s ahead, so at any pace a later try falls into one; HOLD_MAX s without any: counted anew. A person who only types is
    told by what the screen cannot forge, a Ctrl-] put to use: right after it one single key other than d and Ctrl-] is read, and then nothing for
    ALONE s (an answer is longer and comes in one go; mouse and focus reports do not matter). That ends the hold and the count, see settle; nothing
    else ends a hold. Without a hold no key waits for anything."""
    def __init__(self, key=LEAVE_KEY):
        ch = key[2:]
        self.ctl = ord(ch) & 0x1f      # the byte the key sends, and the codes of its key press with the ctrl bit
        self.codes = {ord(ch), ord(ch.upper())}
        self.state, self.pending, self.left, self.params, self.skip = GROUND, False, False, '', 0
        self.hold, self.c1 = 0, False
        self.last, self.spoiled, self.n = -math.inf, -math.inf, 0      # the last Ctrl-] not yet used up; the last spoiled leave; how many in a row
        self.at, self.used = 0, None      # the last read; set if it put a Ctrl-] to use, unless more follows at once
        self.late = 0      # of the time since last, what went by reading a backlog
        self.more, self.c2, self.c2_at = 0, False, 0      # bytes of a UTF-8 character still to come; its first byte was C2, and where

    def settle(self):
        """A Ctrl-] put to use, and nothing for ALONE s: the hold and the count are over. For _loop to call before it looks at hold."""
        if self.used and time.monotonic() - self.at >= ALONE:
            self.hold, self.last, self.n, self.used = 0, -math.inf, 0, None

    def feed(self, data):      # data: what one read gave
        if self.left:
            return b'', True
        self.settle()
        now, own = time.monotonic(), _POINTER.sub(b'', data)
        if own:
            after = self.pending == 1 and self.last == self.at and self.state == GROUND      # the last read ended in a Ctrl-]
            if now - self.at < ALONE or len(own) >= BULK:
                self.late += now - self.at
            lead = bytes([self.ctl])
            one = own[1:] if own[:1] == lead else own if after else b''
            self.at, self.used = now, one != lead and _KEY.fullmatch(one)
        start = 0      # where the sequence now being read began in data (0: in an earlier read)
        for i, c in enumerate(data):
            key, st, at = None, self.state, i
            if st == MOUSE and (c >= 0x20 or not c):      # a byte of an old mouse report: up to 255, or a UTF-8 character of 2 bytes, no control either way
                self.skip -= not (self.more and 0x80 <= c < 0xc0)
                self.more = int(0xc2 <= c < 0xe0)
                self.state = MOUSE if self.skip else GROUND
                continue
            c2, self.c2 = self.c2, False
            if 0x80 <= c < 0xc0 and self.more:      # inside a UTF-8 character: counted at its first byte, but for C2, which may start a C1 control
                self.more -= 1
                if not c2:
                    continue
                at = self.c2_at if i else 0
                c = c if c < 0xa0 else 0xc2
            else:
                self.more = 1 if 0xc2 <= c < 0xe0 else 2 if 0xe0 <= c < 0xf0 else 3 if 0xf0 <= c < 0xf5 else 0
                if c == 0xc2:
                    self.c2, self.c2_at = True, i
                    continue
            if 0x80 <= c < 0xa0:
                self.state, self.params, start, self.c1 = _C1.get(c, GROUND), '', at, True
            elif c == 0x1b:      # always starts a sequence anew (the ST that ends a string is one too)
                self.state, self.params, start, self.c1 = ESC, '', i, False
            elif c < 0x20:      # a control character ends whatever was being read and is a key: Ctrl-] is seen after any half sequence
                self.state, self.c1 = GROUND, False
                if not (st == STRING and c == 7):
                    key, start = ('lead' if c == self.ctl else 'other'), i
            elif st == GROUND:
                key, start = ('d' if c == 0x64 else 'other'), i
            elif st == ESC and c < 0x30:      # an intermediate byte, the final one follows (a VT52 answers ESC / Z)
                self.params = '/'
            elif st == ESC and self.params:
                self.state = GROUND
            elif st == ESC:
                self.state = CSI if c == 0x5b else SS3 if c == 0x4f else STRING if c in b']P_^X' else GROUND
                self.params = ''
            elif st == CSI:
                if c < 0x40:
                    self.params += chr(c) if len(self.params) < 64 else ''
                else:
                    self.state = GROUND
                    key = self._csi(chr(c)) if c < 0x7f else None
            elif st == SS3:
                self.state = SS3 if c in b'0123456789;' else GROUND
            if key == 'lead':
                kind = 2 if self.c1 else 1      # twice is two of a kind: after one that a title held, the person's own is a first one
                self.pending = 0 if self.pending == kind and self.last > -math.inf else kind      # used up: a d came between the two, lost in a string
                self.last, self.late = now if self.pending or self.c1 else -math.inf, 0      # an answer may hold 8-bit ones, also a pair: those forget nothing
                if self.n > 1 and now - self.spoiled <= HOLD_MAX:
                    self.hold = max(self.hold, now + (min(HOLD << self.n - 2, HOLD_MAX) if now >= self.hold else HOLD))      # in one already: for this try only
            elif key == 'd' and self.pending:
                self.left = True
                return data[:start], True
            elif key or st == STRING:
                if (key == 'd' or c == 0x64) and now - self.last <= HOLD + self.late:
                    self.n = min(self.n + 1, 7) if now - self.spoiled <= HOLD_MAX else 1
                    self.spoiled, self.last = now, -math.inf
                if key:
                    self.pending = False
        return data, False

    def _csi(self, final):
        """-> 'lead' (the first leave key), 'd', 'other' (another key press) or None (no key press: does not count)."""
        p = self.params
        if final == 'M' and not p and not self.c1:      # old mouse report: three raw bytes follow, any of which may be a d (an 8-bit one may be a title's)
            self.state, self.skip = MOUSE, 3
            return None
        if p[:1] in ('<', '=', '>', '?'):
            return None
        f = [x.split(':') for x in p.split(';')]

        def num(i, j=0, d=0):
            return int(f[i][j]) if i < len(f) and j < len(f[i]) and f[i][j].isdigit() else d
        if final == '_':      # win32-input-mode: Vk;Sc;Uc;Kd;Cs;Rc
            code, mods = num(2), 5
            if not num(3) or not code:
                return None
            return 'lead' if code == self.ctl else 'd' if code == 100 else 'other'
        if final == 'u':
            code, mods = num(0), num(1, 0, 1)
            if num(1, 1, 1) == 3 or 57441 <= code <= 57454:      # a release, or a modifier key alone
                return None
        elif final == '~' and num(0) == 27 and len(f) == 3:
            code, mods = num(2), num(1, 0, 1)
        else:
            return None
        if code in self.codes and (mods - 1) & 4:
            return 'lead'
        return 'd' if code == 100 else 'other'


# ---------- the caller's side ----------

ANSWER_WAIT = 20        # the first line "relay" comes within this, or nothing is opened
SEND_MAX = 8 << 20      # typed bytes waiting for an agent that does not read: over this they are dropped (the leave keys are still seen)
SHOW_MAX = 256 << 10    # screen bytes waiting for the terminal: over this the socket is not read
HOLD, HOLD_MAX = 2, 64  # s: see LeaveKeys (a spoiled leave; for how long nothing is written to the terminal after that: at first, at most)
ALONE = 0.03            # s: see LeaveKeys (nothing comes this long after a key that was typed)
BULK = 256              # bytes: one read of so many is no typing; on a slow link a backlog comes in such pieces, over ALONE s apart
NOTE_MAX = 64 << 10     # a reply that is no relay: at most this much of it is kept

# CAN and ST first: whatever half sequence the screen's bytes ended in does not swallow the rest.
# ESC < leaves VT52 mode, ESC SP F has keys sent as 7-bit again. Kitty keyboard stacks are per screen: popped before and after
# leaving the alternate one. ESC 7 before ?1049l: on the normal screen already, the cursor stays where it is. DECSTBM homes the cursor, so it is saved around it.
_KEYS_OFF = b'\x1b[<99u\x1b[=0u\x1b[>4m'
RESET = (b'\x18\x1b\\\x1b<\x1b F' + _KEYS_OFF + b'\x1b7\x1b[?1049l' + _KEYS_OFF
         + b'\x1b[?25h\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1005l\x1b[?1006l\x1b[?1015l\x1b[?1004l\x1b[?2004l\x1b[?9001l\x1b[?2026l'
         + b'\x1b[?1l\x1b>\x0f\x1b(B\x1b)0\x1b[0m\x1b[4l\x1b[2l\x1b[?5l\x1b[?7h\x1b7\x1b[r\x1b8')


def _size():
    """-> (rows, cols) of this terminal, 24 x 80 for what it does not tell."""
    try:
        s = os.get_terminal_size(1)
    except OSError:
        return 24, 80
    return min(s.lines or 24, 9999), min(s.columns or 80, 9999)


def _wait_answer(c, u, got, err, head):
    """Send head and read until the reply's stdout starts with the line "relay" (True) or the reply is over or too long or too slow (False)."""
    end = time.monotonic() + ANSWER_WAIT
    out = bytearray(head)
    while u.n is None and u.bad is None:
        t = end - time.monotonic()
        if t <= 0 or len(got) + len(err) > NOTE_MAX:
            return False
        r, w, _ = select.select([c], [c] if out else [], [], t)
        if w:
            try:
                del out[:c.send(out)]
            except BlockingIOError:
                pass
            except OSError:
                out.clear()
        if r:
            try:
                b = c.recv(65536)
            except BlockingIOError:
                continue
            except OSError:
                b = b''
            if not b:
                return False
            u.feed(b)
            if got.startswith(b'relay\n'):
                del got[:6]
                return True
    return False


class _Term:
    """The terminal's output: queued, written without blocking through a description of our own (the shell's stdout keeps its flags)."""
    def __init__(self):
        try:
            self.fd, self.own = os.open(os.ttyname(1), os.O_WRONLY | os.O_NONBLOCK | os.O_NOCTTY), True
        except OSError:
            self.fd, self.own = 1, False
        self.q = bytearray()

    def write_some(self):
        try:
            del self.q[:os.write(self.fd, self.q[:4096])]
        except BlockingIOError:
            pass
        except OSError:      # the terminal is gone
            self.q.clear()

    def drain(self, wait):
        end = time.monotonic() + wait
        while self.q and time.monotonic() < end:
            if select.select([], [self.fd], [], max(end - time.monotonic(), 0))[1]:
                self.write_some()

    def close(self):
        if self.own:
            os.close(self.fd)


def _loop(c, u, term, wake, key):
    """The raw terminal and the socket until the leave keys (-> 0), a signal (-> 128+n) or the end of the reply (-> None)."""
    keys, send, can_send = LeaveKeys(key), bytearray(), True
    while True:
        if u.n is not None or u.bad is not None:
            return None
        r = [0, wake] + ([c] if len(term.q) < SHOW_MAX else [])
        keys.settle()
        hold = max(keys.hold - time.monotonic(), 0)
        r, w, _ = select.select(r, ([c] if send and can_send else []) + ([term.fd] if term.q and not hold else []), [], min(hold, ALONE if keys.used else hold) or None)
        if wake in r:
            sigs = os.read(wake, 512)
            for s in sigs:
                if s != signal.SIGWINCH:
                    return 128 + s
            if len(send) < SEND_MAX:
                send += size_record(*_size())
        if 0 in r:
            try:
                b = os.read(0, 65536)
            except OSError:
                b = b''
            if not b:      # the terminal is gone
                return 128 + signal.SIGHUP
            on, left = keys.feed(b)
            if on and can_send and len(send) < SEND_MAX:
                for i in range(0, len(on), DATA_MAX):
                    send += record(b'd', on[i:i + DATA_MAX])
            if left:
                _leave(c, u, term, send if can_send else b'')
                return 0
        if c in w:
            try:
                del send[:c.send(send[:65536])]
            except BlockingIOError:
                pass
            except OSError:      # it reads no more; what it still sends is read
                can_send = False
                send.clear()
        if term.fd in w and 0 not in r and time.monotonic() >= keys.hold:      # its answers are read first
            term.write_some()
        if c in r:
            try:
                b = c.recv(65536)
            except BlockingIOError:
                continue
            except OSError:
                b = b''
            if not b:
                return None
            u.feed(b)


def _leave(c, u, term, send):
    """What was typed before the keys goes out, our side of the input ends, and the reply is read on for at most 1 s."""
    send, shut, end, more = bytearray(send), False, time.monotonic() + 1, NOTE_MAX

    def show(b):      # tmux putting the terminal back fits; a flood is not passed on any more
        nonlocal more
        if more > 0:
            term.q.extend(b)
            more -= len(b)
    u.out = u.err = show
    while u.n is None and u.bad is None and time.monotonic() < end:
        try:
            if not send and not shut:
                c.shutdown(socket.SHUT_WR)
                shut = True
            r, w, _ = select.select([c], ([c] if send else []) + ([term.fd] if term.q else []), [], max(end - time.monotonic(), 0))
            if c in w:
                del send[:c.send(send[:65536])]
            if term.fd in w:
                term.write_some()
            if r:
                b = c.recv(65536)
                if not b:
                    return
                u.feed(b)
        except BlockingIOError:
            pass
        except OSError:
            if not send:
                return
            send.clear()


def _swallow():
    """Read away the terminal's replies to the screen's last queries (a terminal that is behind still sends them) until it is quiet for 0.2 s, at most 3 s."""
    end = time.monotonic() + 3
    while time.monotonic() < end and select.select([0], [], [], 0.2)[0]:
        if not os.read(0, 65536):
            return


def _raw(c, u, got, key):
    """_loop with the terminal raw; whatever happens, the terminal is put back."""
    saved = termios.tcgetattr(0)
    term = _Term()
    rd, wr = os.pipe()
    os.set_blocking(rd, False)
    os.set_blocking(wr, False)
    sigs = (signal.SIGWINCH, signal.SIGTERM, signal.SIGHUP, signal.SIGINT, signal.SIGQUIT)
    old_wake = signal.set_wakeup_fd(wr, warn_on_full_buffer=False)
    old = {s: signal.signal(s, lambda *_: None) for s in sigs}
    old[signal.SIGTTOU] = signal.signal(signal.SIGTTOU, signal.SIG_IGN)      # restoring from the background must not stop us
    try:
        tty.setraw(0, termios.TCSADRAIN)
        term.q += got
        got.clear()
        u.out = u.err = term.q.extend
        return _loop(c, u, term, rd, key)
    finally:
        try:
            del term.q[:-4096]      # a flood still queued is not waited for
            term.q += RESET
            term.drain(2)
            _swallow()
            termios.tcflush(0, termios.TCIFLUSH)
        except (OSError, termios.error):
            pass
        finally:
            try:
                termios.tcsetattr(0, termios.TCSANOW, saved)      # not TCSADRAIN: a terminal that stopped reading would hold us
            except termios.error:
                pass
            signal.set_wakeup_fd(old_wake)
            for s, h in old.items():
                signal.signal(s, h if h is not None else signal.SIG_DFL)
            os.close(rd)
            os.close(wr)
            term.close()


def relay(X, key=LEAVE_KEY):
    """This terminal on the screen of the agent at X through the request "eca tty"; returns the exit code (0 after leaving by the keys).
    key: the first leave key (leave_key); the agent is told of it when it is not Ctrl-], so that the screen's prefix is the same."""
    t = aos_req.find(X)
    if t is None or t[0] != 'sock':
        print(f'error: {X} takes no requests over a sock now: no screen to show')
        return 127
    try:
        c = connect(t[1])
    except OSError as e:
        print(clean(f'error: {X} is not running (cannot connect: {e.strerror or e})'))
        return 126
    except NotOk as e:
        print(clean(f'error: {X}: {e}'))
        return NO_TRAILER
    got, err = bytearray(), bytearray()
    u = Unframe(got.extend, err.extend)
    rows, cols = _size()
    term = os.environ.get('TERM', '')
    term = term if re.fullmatch(r'[A-Za-z0-9._+-]{1,64}', term) else 'xterm'
    try:
        c.setblocking(False)
        try:
            ok = _wait_answer(c, u, got, err, argv_line(['eca', 'tty', str(rows), str(cols), term] + ([key] if key != LEAVE_KEY else [])) + size_record(rows, cols))
        except KeyboardInterrupt:
            return 130
        if not ok:
            text = clean(got[:NOTE_MAX] + err[:NOTE_MAX])
            n = u.end()[0]
            if key != LEAVE_KEY and n == 2 and 'usage: eca tty' in text and '<key>' not in text:      # an agent from before the key
                print(f'{old_agent(X)}; the screen is open, this terminal was not put on it')
                return 1
            print(text, end='' if text.endswith('\n') or not text else '\n')
            if n is None:
                print(clean(f'error: no whole reply from {X}: nothing opened'))
            return NO_TRAILER if n is None else n
        rc = _raw(c, u, got, key)
    finally:
        c.close()
    if rc is not None:
        print(f'[left the screen of {X}; it stays open]')
        return rc
    print(f'[the relay from {X} ended]')
    n = u.end()[0]
    return NO_TRAILER if n is None else n
