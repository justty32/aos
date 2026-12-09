# aoslib.py: shared pieces of the agent-1207 prototype -- the aos base spec's call rules (spec-1208 base.md section 2; was call format v0.0.9-v0.0.12) (rule 4 lookup, base spec 0.3.0: down only, deep first, a plain file last, "shallow" from .aosm; self-exec, .sock, .in/.out FIFOs, a plain file prints itself; rule 3a, base spec 0.4.0: the first line written and read by one pair, argv_line / read_argv_line, an argument with a blank, a newline or a leading " or an empty one goes as a JSON string; rule 6: a reply handed over ends with the trailer "\0exit N\n", the caller strips it and N is the exit code, no trailer = failed, 125), a tiny unix-socket server (sends the trailer; on stop, ends the input of the calls in flight and waits for them), long socket paths through /proc/self/fd, an argparse that raises, the unix-path check, a daemon's own log file, the find-a-file rule, role-JSON reading, a small JSON Schema subset, tooldef reading.
import argparse, json, os, re, select, signal, socket, stat, subprocess, sys, threading, time

ERR = 'error: '      # our habit only (no longer how a failure is told: that is the exit code, call format v0.0.9 rule 6)
NO_TRAILER = 125     # call format v0.0.9 rule 6: the reply ended without its trailer -> the caller's own exit code
HOLD = 16            # a streaming caller holds back the last 16 bytes until the reply ends (the trailer is at most 10)
TRAILER_RE = re.compile(rb'\0exit (0|[1-9][0-9]{0,2})\n')


class UsageError(Exception):
    pass


class AP(argparse.ArgumentParser):
    """argparse that raises UsageError instead of printing to stderr and exiting (a server must not exit)."""
    def __init__(self, prog, **kw):
        super().__init__(prog=prog, add_help=False, **kw)

    def error(self, message):
        raise UsageError(f'{self.prog}: {message}\n{self.format_usage().strip()}')

    def exit(self, status=0, message=None):
        raise UsageError(message or self.format_usage().strip())


def parse_words(p, argv, key='text'):
    """Words on argv (hole 179, choice a; agent 0.4.0 rule 1; agent say/ask, and the same for every subcommand that
    takes words: goal set, mail send, compact): a word starting with "-" is a flag wherever it is (a flag with a value
    eats the next word), the other words are the words; after the first "--" all is words. p has a positional key
    (nargs="*"). argparse's parse_intermixed_args does not keep what follows "--" as words (Python 3.12), so that part
    is cut off first."""
    head, tail = (argv[:argv.index('--')], argv[argv.index('--') + 1:]) if '--' in argv else (argv, [])
    a = p.parse_intermixed_args(head)
    setattr(a, key, list(getattr(a, key)) + list(tail))
    return a


class LineError(ValueError):
    """The first line (the argv) of a call over .sock or .in/.out is not well formed (base spec 0.4.0, call rule 3a)."""


BAD_LINE_RC = 2      # a first line that is not well formed: nothing done, exit 2 (rule 3a says "not 0"; ours, round 17)
_JSON = json.JSONDecoder()      # strict: a raw control character inside a quoted argument is not a JSON string


def _quoted(a):
    """Rule 3a, the caller: an argument with a blank (any white space: TAB, newline too), an empty one, or one starting
    with " is written as a JSON string; any other as it is."""
    if a == '' or a.startswith('"') or any(ch.isspace() for ch in a):
        return json.dumps(a, ensure_ascii=False)
    return a


def argv_line(argv):
    """Rule 3a (base spec 0.4.0), the caller's side: the first line written to .sock or .in -- the arguments joined with
    one blank, each written by _quoted, then a newline. Bytes. read_argv_line reads it back to the same list."""
    return (' '.join(_quoted(a) for a in argv) + '\n').encode()


def read_argv_line(line):
    """Rule 3a, the side that receives: the first line (str, its newline taken off or not) -> the argv list. Arguments
    are split on white space (a run of it is one gap, any at the ends is nothing: as it always was); a piece that starts
    with " is read as a JSON string up to its closing ", which must be followed by white space or the end of the line;
    a " anywhere else is a plain character (a"b is a"b). Raises LineError (English) when the quote is not closed, the
    closing " is followed by another character, or an escape is wrong -- also for an argument that would hold a NUL or
    a lone surrogate (\\u0000, \\ud800-\\udfff: no program can be given that; ours, round 17)."""
    line = line[:-1] if line.endswith('\n') else line
    argv, i, n = [], 0, len(line)
    while True:
        while i < n and line[i].isspace():
            i += 1
        if i >= n:
            return argv
        if line[i] != '"':
            j = i
            while j < n and not line[j].isspace():
                j += 1
            argv.append(line[i:j])
            i = j
            continue
        try:
            s, j = _JSON.raw_decode(line, i)
        except ValueError as e:
            what = getattr(e, 'msg', str(e))
            what = what[:-3] if what.endswith(' at') else what      # "Invalid control character at"
            if what.startswith('Unterminated string'):
                raise LineError(f'argument {len(argv) + 1} (character {i + 1}): its opening " is not closed before the '
                                'end of the line') from None
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): not a valid JSON string ({what} at '
                            f'character {getattr(e, "pos", i) + 1})') from None
        if j < n and not line[j].isspace():
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): its closing " is followed by '
                            f'{line[j]!r} at character {j + 1}; a blank or the end of the line must come next') from None
        if '\0' in s or any(0xd800 <= ord(ch) <= 0xdfff for ch in s):
            raise LineError(f'argument {len(argv) + 1} (character {i + 1}): holds a NUL or a lone surrogate, which no '
                            'program can be given as an argument')
        argv.append(s)
        i = j


def bad_line_text(why):
    """What the side that receives says about a first line that is not well formed (rule 3a): nothing was done."""
    return err_text(f'the first line (the argv) is not well formed: {why}. Nothing was done. An argument with a blank, '
                    f'a newline or a leading ", or an empty one, is written as a JSON string ("a b", "", "say \\"hi\\""); '
                    'only double quotes count (base spec, call rule 3a)')


def err_text(text):
    """The stdout of a failed command: line 1 starts with "error: " (added unless it is there already). Only a habit of
    ours since call format v0.0.9: the exit code tells failure, over .sock and .in/.out too."""
    text = text if text.endswith('\n') else text + '\n'
    return text if text.startswith(ERR) else ERR + text


def one_line(text, n=None):
    """Newlines and runs of blanks become one blank (a reason that has to fit on one line); cut at n characters."""
    t = ' '.join(str(text).split())
    return t if n is None else t[:n]


def path_check(what, t, not_unix):
    """Commands that take absolute paths only (kernel exec/add, llm set, tools add, hook add). user-advice 12-07 (part 97,
    decide page question 12 a): "/" first -- starting with "/" is an absolute unix path, "://" or not (/data/a://b is one);
    not starting with "/" and having "://" is not a unix path; anything else (./x, ../x, x) is relative.
    not_unix: the English for the second case. -> (exit code, English stdout) or None."""
    if t.startswith('/'):
        return None
    if '://' in t:
        return 1, f'{what}: "{t}" is not a unix path (it does not start with "/" and has "://"); {not_unix}'
    return 2, (f'{what}: "{t}" is a relative path; only absolute paths are taken here (a relative one would be read '
               f'from the cwd of whoever runs this, not yours). Give an absolute path instead, e.g. $(realpath {t})')


LOG_MAX, LOG_KEEP, LOG_SHOW_LINES, LOG_SHOW_BYTES = 1 << 20, 64 << 10, 20, 1024     # proc rules 13, 16


def now_ts():
    """proc rule 14: UTC, written 2026-12-07T14:46:38Z."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def logline(domain, msg):
    """proc rules 11, 14: a log line of aos's own programs is "<time> <domain>: <one sentence>", printed on the process's
    own stderr (whoever started it has joined that to X/log). Never the content of a conversation (proc rule 15)."""
    try:
        sys.stderr.write(f'{now_ts()} {domain}: {msg}\n')
        sys.stderr.flush()
    except (OSError, ValueError):
        pass


def trim_log(path):
    """proc rule 13: over 1 MiB -> keep only the last 64 KiB, starting at a whole line (in place: the inode stays, so
    whoever has it open for appending goes on)."""
    try:
        if os.path.getsize(path) <= LOG_MAX:
            return
        with open(path, 'r+b') as fh:
            fh.seek(-LOG_KEEP, os.SEEK_END)
            b = fh.read()
            i = b.find(b'\n')
            b = b[i + 1:] if i >= 0 else b''
            fh.seek(0)
            fh.write(b)
            fh.truncate()
    except OSError:
        pass


def open_proc_log(path, domain, target):
    """proc rules 12, 13: the one who starts a proc opens its X/log (the name with no extension; appending, O_APPEND;
    mode 0600), trims it (rule 13), writes the separator line "<time> <domain>: starting <target>", and gives back the open
    file (binary; its offset is where this start's lines begin)."""
    trim_log(path)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    os.fchmod(fd, 0o600)
    f = os.fdopen(fd, 'ab', buffering=0)
    f.write(f'{now_ts()} {domain}: starting {target}\n'.encode())
    return f


def open_log(path, domain='kernel', target=''):
    """A daemon nobody opened a log for (the top kernel, proc rule 12) joins its own stdout and stderr to its X/log."""
    f = open_proc_log(path, domain, target)
    os.dup2(f.fileno(), 1)
    os.dup2(f.fileno(), 2)
    sys.stderr = open(2, 'w', buffering=1, closefd=False)
    sys.stdout = open(1, 'w', buffering=1, closefd=False)


def log_tail(path):
    """proc rule 16: X log prints the last 20 lines; when those are over 1 KB (1024 bytes), only the last 1 KB starting at
    a whole line (when the last line alone is over 1 KB, that line's last 1 KB). -> bytes, or None when there is no file."""
    try:
        with open(path, 'rb') as fh:
            b = fh.read()
    except OSError:
        return None
    lines = b.splitlines(keepends=True)[-LOG_SHOW_LINES:]
    out, n = [], 0
    for x in reversed(lines):
        if n + len(x) > LOG_SHOW_BYTES:
            break
        out.append(x)
        n += len(x)
    if not out and lines:
        return lines[-1][-LOG_SHOW_BYTES:]
    return b''.join(reversed(out))


# ---------- call format v0.0.9 ----------

def unix_addr(path, op):
    """op(addr) for a unix socket path (bind or connect). An AF_UNIX path holds at most 107 bytes, and roots nest
    (K/kernel/procs/<id>/kernel/procs/<id>/...); a longer one goes through /proc/self/fd/<the folder's fd>/<name> (Linux)."""
    if len(path.encode()) < 100:
        return op(path)
    fd = os.open(os.path.dirname(path) or '.', os.O_RDONLY | os.O_DIRECTORY)
    try:
        return op(f'/proc/self/fd/{fd}/{os.path.basename(path)}')
    finally:
        os.close(fd)


def is_sock(p):
    try:
        return stat.S_ISSOCK(os.stat(p).st_mode)
    except OSError:
        return False


def is_fifo(p):
    try:
        return stat.S_ISFIFO(os.stat(p).st_mode)
    except OSError:
        return False


def is_exe_file(p):
    return os.path.isfile(p) and os.access(p, os.X_OK)


def method(p):
    """How p itself can be called (rules 2, 3, 5): ('exec', path) | ('sock', path) | ('inout', path-prefix) or None.
    Order: self-exec > .sock > .in/.out. N.sock == N/.sock and N.in/N.out == N/.in/N/.out (rule 4). .in/.out count
    only as two FIFOs (our own: what "write .in, read .out" means for a file is left to us, rule 7)."""
    if os.path.isdir(p):
        if is_exe_file(os.path.join(p, '.exec')):
            return ('exec', os.path.join(p, '.exec'))
    elif is_exe_file(p):
        return ('exec', p)
    if os.path.isdir(p) and is_sock(os.path.join(p, '.sock')):
        return ('sock', os.path.join(p, '.sock'))
    if is_sock(p):
        return ('sock', p)
    if is_sock(p + '.sock'):
        return ('sock', p + '.sock')
    if os.path.isdir(p) and is_fifo(os.path.join(p, '.in')) and is_fifo(os.path.join(p, '.out')):
        return ('inout', os.path.join(p, '.'))      # base: base+"in", base+"out"
    if is_fifo(p + '.in') and is_fifo(p + '.out'):
        return ('inout', p + '.')
    return None


def is_plain_file(p):
    """Rule 4, last part: a file that cannot be called (no exec bit, not a socket) is printed."""
    return os.path.isfile(p) and not os.access(p, os.X_OK)


def lookup_mode(root):
    """"deep" (the default since base spec 0.3.0 call rule 4) or "shallow" when ROOT/.aosm (JSON) says {"lookup": "shallow"}
    ("deep" there is the default too; a bad or missing .aosm is the default). Only the given root's .aosm is read."""
    try:
        with open(os.path.join(root, '.aosm'), encoding='utf-8') as fh:
            v = json.load(fh)
        return 'shallow' if isinstance(v, dict) and v.get('lookup') == 'shallow' else 'deep'
    except (OSError, ValueError):
        return 'deep'


def _name_ok(a):
    """Rule 4 (base spec 0.3.0): going down, only plain names: no "/", not starting with "-", not "." or "..", not empty."""
    return bool(a) and '/' not in a and a not in ('.', '..') and not a.startswith('-')


def _there(q):
    """Rule 4: going down stops where nothing is there; N/a.sock, or N/a.in with N/a.out, count as N/a being there."""
    return os.path.lexists(q) or method(q) is not None


def resolve(root, argv):
    """Rule 4 (base spec 0.3.0): (N, a b c) == (N/a, b c). Down only, never up. Deep (the default): walk down argv over
    plain names (_name_ok) while the next one is there, to the deepest N/a/b/c; try from there: callable (rules 2, 3:
    self-exec, .exec, .sock, .in/.out) -> the rest of argv to it; else one level back, and so on, N itself last. A plain
    file (no exec bit, not a socket) counts last: only when nothing on the way is callable and the deepest reached is such
    a file, calling it = printing it; the rest of argv and stdin are ignored. Shallow (N/.aosm "lookup": "shallow"): N
    callable -> all of argv to N; else N/a, and so on (a plain file met on the way is printed). .exec is nothing apart:
    N/a/.exec is N/a called. Returns (kind, target, rest_argv) with kind exec|sock|inout|file, or None."""
    root = os.path.abspath(root)
    if lookup_mode(root) == 'deep':
        chain, p = [(root, 0)], root
        for k, a in enumerate(argv):
            if not os.path.isdir(p) or not _name_ok(a):
                break
            q = os.path.join(p, a)
            if not _there(q):
                break
            p = q
            chain.append((p, k + 1))
        for p, k in reversed(chain):
            m = method(p)
            if m:
                return m[0], m[1], list(argv[k:])
        p, k = chain[-1]
        if is_plain_file(p):
            return 'file', p, list(argv[k:])
        return None
    p = root
    for k in range(len(argv) + 1):
        if k:
            if not os.path.isdir(p) or not _name_ok(argv[k - 1]):
                return None
            p = os.path.join(p, argv[k - 1])
        m = method(p)
        if m:
            return m[0], m[1], list(argv[k:])
        if is_plain_file(p):
            return 'file', p, list(argv[k:])
    return None


def nothing_to_call(root):
    return err_text(f'nothing to call at {root} (looked down only: no executable, .exec, .sock, .in/.out or plain file)')


# ----- rule 6 (v0.0.9): the trailer "\0exit N\n" at the very end of a reply handed over -----

def trailer(rc):
    """What a server sends last: NUL, "exit", a blank, N (decimal 0-255), a newline."""
    return b'\0exit %d\n' % (rc if isinstance(rc, int) and 0 <= rc <= 255 else 1)


def split_trailer(b):
    """(content, N) when b ends with a well-formed trailer, else (b, None). Only the last trailer counts: the last NUL in
    the last HOLD bytes; N over 255, a leading 0 or anything after it = no trailer. The same bytes inside the content
    stay content."""
    i = b.rfind(b'\0', max(0, len(b) - HOLD))
    if i < 0:
        return b, None
    m = TRAILER_RE.fullmatch(b, i)
    if not m or int(m.group(1)) > 255:
        return b, None
    return b[:i], int(m.group(1))


class Untrail:
    """A streaming caller's side of rule 6: pass the reply on as it comes, holding back what may still turn out to be the
    trailer until the end: only from the last NUL among the last HOLD bytes on (a trailer starts with a NUL and is at most
    10 bytes), so a short answer line with no NUL near it goes out at once (chat over .sock stays live).
    end() -> the exit code: N, or NO_TRAILER after writing the English note."""
    def __init__(self, write, target, root=None):
        self.write, self.target, self.root, self.buf, self.last = write, target, root, b'', b''

    def feed(self, b):
        self.buf += b
        i = self.buf.rfind(b'\0', max(0, len(self.buf) - HOLD))
        out, self.buf = (self.buf, b'') if i < 0 else (self.buf[:i], self.buf[i:])
        if out:
            self.last = out[-1:]
            self.write(out)

    def end(self):
        body, n = split_trailer(self.buf)
        if body:
            self.write(body)
            self.last = body[-1:]
        if n is not None:
            return n
        self.write(no_trailer_text(self.target, self.last not in (b'', b'\n'), self.root).encode())
        return NO_TRAILER


def root_of(target):
    """The root a .sock / .in-.out target belongs to (N/.sock, N.sock, N/., N. -> N): where its X/log would be."""
    for suf in ('/.sock', '.sock', '/.', '.'):
        if target.endswith(suf):
            return target[:-len(suf)]
    return target


def no_trailer_text(target, newline_first=False, root=None):
    """The English line a caller adds when a reply ended without its trailer (on a line of its own). root: the root the
    caller was given; when that root is itself the socket file (call format rule 3a), there is no root folder to find a
    log in, so no log path is made up (user-advice 12-07, AI-decided)."""
    head = (('\n' if newline_first else '') +
            f'error: the reply from {target} ended without its closing "exit N" (base spec, call rule 6), so this call '
            f'counts as failed (exit {NO_TRAILER}). The other side may have crashed or cut the reply short; ')
    if root is not None and os.path.abspath(root) == target:
        return head + 'the root is itself a socket file, so there is no <root>/log to point at; ask whoever runs it.\n'
    r = root_of(target)
    return head + f'see its log ("{r} log", the readable file {r}/log, proc rule 9, if it keeps one).\n'


def untrail_text(target, b, root=None):
    """A whole reply (bytes) -> (exit code, text): N and the content, or NO_TRAILER and the content plus the note."""
    body, n = split_trailer(b)
    text = body.decode('utf-8', 'replace')
    if n is not None:
        return n, text
    return NO_TRAILER, text + no_trailer_text(target, bool(text) and not text.endswith('\n'), root)


def _read1(f):
    return f.read1(65536) if hasattr(f, 'read1') else f.read(65536)


def inout_call(base, argv, data, end=None, cancel=None):
    """Rule 3b: write the argv line + stdin to BASE+"in" and close it (closing = the end of the input; our own, rule 7),
    then read the reply from BASE+"out" until the server closes it (v0.0.9: after its trailer). BASE is "N/." or "N."
    (both FIFOs). Gives up at end (time.time()) or on cancel -> TimeoutError; no reader on .in within 5 s -> OSError.
    Returns the raw reply (trailer and all)."""
    def expired():
        return (end is not None and time.time() > end) or (cancel is not None and cancel.is_set())
    t5 = time.time() + 5
    while True:
        try:
            wfd = os.open(base + 'in', os.O_WRONLY | os.O_NONBLOCK)    # ENXIO until the server has .in open
            break
        except OSError as e:
            if e.errno != 6 or time.time() > t5:
                raise
            if expired():
                raise TimeoutError(base + 'in')
            time.sleep(0.02)
    try:
        os.set_blocking(wfd, True)
        os.write(wfd, argv_line(argv) + data)      # rule 3a: blanks quoted back
    finally:
        os.close(wfd)
    box = {}

    def opener():
        try:
            box['fd'] = os.open(base + 'out', os.O_RDONLY)     # blocks until the server opens .out to reply
        except OSError as e:
            box['err'] = e
    th = threading.Thread(target=opener, daemon=True)
    th.start()
    while th.is_alive():
        th.join(0.05)
        if th.is_alive() and expired():
            try:      # unstick our own blocked open: be its writer for a moment
                os.close(os.open(base + 'out', os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
            th.join(1)
            if 'fd' in box:
                os.close(box['fd'])
            raise TimeoutError(base + 'out')
    if 'err' in box:
        raise box['err']
    fd, chunks = box['fd'], []
    try:
        while True:
            if expired():
                raise TimeoutError(base + 'out')
            r, _, _ = select.select([fd], [], [], 0.05)
            if not r:
                continue
            b = os.read(fd, 65536)
            if not b:
                break
            chunks.append(b)
    finally:
        os.close(fd)
    return b''.join(chunks)


def _read_file(target):
    """Rule 4, a plain file: its content, or (126, English) when it cannot be read."""
    try:
        with open(target, 'rb') as fh:
            return fh.read()
    except OSError as e:
        return 126, err_text(f'cannot read {target}: {e}')


def call_stream(root, argv, in_file, write, r=None):
    """One call, streaming both ways (stdin from in_file, output to write). Returns the exit code: the callee's when
    self-executed; over .sock or .in/.out the N of the reply's trailer, which is stripped (v0.0.9 rule 6; no trailer =
    125 and an English line). 127 = nothing to call, 126 = cannot connect / cannot run / cannot read.
    r: an already resolved (kind, target, rest)."""
    r = r or resolve(root, argv)
    if not r:
        write(nothing_to_call(root).encode())
        return 127
    kind, target, rest = r
    if kind == 'file':
        b = _read_file(target)
        if isinstance(b, tuple):
            write(b[1].encode())
            return b[0]
        write(b)
        return 0
    if kind == 'inout':
        data = in_file.read() if in_file is not None else b''
        try:
            raw = inout_call(target, rest, data)
        except (OSError, TimeoutError) as e:
            write(err_text(f'cannot use {target}in / {target}out: {e}').encode())
            return 126
        u = Untrail(write, target, root)
        u.feed(raw)
        return u.end()
    if kind == 'exec':
        try:
            p = subprocess.Popen([target] + rest, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as e:
            write(err_text(f'cannot run {target}: {e}').encode())
            return 126

        def pump():
            try:
                while in_file is not None:
                    b = _read1(in_file)
                    if not b:
                        break
                    p.stdin.write(b)
                    p.stdin.flush()
            except (OSError, ValueError):
                pass
            try:
                p.stdin.close()
            except OSError:
                pass
        threading.Thread(target=pump, daemon=True).start()
        for b in iter(lambda: p.stdout.read1(65536), b''):
            write(b)
        return p.wait()
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        c.settimeout(5)
        unix_addr(target, c.connect)
        c.settimeout(None)
    except OSError as e:
        write(err_text(f'cannot connect to {target}: {e}').encode())
        return 126
    c.sendall(argv_line(rest))      # rule 3a: an argument with a blank goes as a JSON string

    def pump():
        try:
            while in_file is not None:
                b = _read1(in_file)
                if not b:
                    break
                c.sendall(b)
        except (OSError, ValueError):
            pass
        try:
            c.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    threading.Thread(target=pump, daemon=True).start()
    u = Untrail(write, target, root)
    while True:
        try:
            b = c.recv(65536)
        except OSError:
            b = b''
        if not b:
            break
        u.feed(b)
    c.close()
    return u.end()          # v0.0.9 rule 6: the trailer's N, or 125


def killpg(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass


def cannot_start_why(root):
    """Why nothing could be started at root (hook rule 12's list): it is not there (a broken link too), or it is there but
    cannot be called (a plain file counts too here: hook rule 12 does not print it)."""
    if not os.path.lexists(root):
        return f'{root}: no such file'
    if not os.path.exists(root):
        return f'{root}: a broken link'
    if os.path.isdir(root):
        return f'{root}: a folder with no usable .exec, .sock or .in and .out'
    return f'{root}: not executable and not a socket'


def call_capture(root, argv, data=b'', timeout=None, cancel=None, env=None, procs=None, cwd=None, nostart=None,
                 partial=False, stderr=subprocess.STDOUT):
    """One call with all of stdin given and all output collected: (exit code, text). Over .sock / .in/.out the code is
    the N of the reply's trailer (stripped), 125 with an English line when there is none (base spec, call rule 6).
    124 = timed out, 130 = cancelled (both kill the callee's process group when we started it).
    nostart (a dict): for hooks and the llm, where "could not be started" is its own case (hook rule 12, agent rule 16):
    then nostart['why'] is set (English) -- nothing there, a plain file (not printed then), cannot exec, cannot connect.
    partial: on a timeout or a cancel, give what the callee had printed so far instead of "timed out" / "cancelled".
    stderr: where a self-executed callee's stderr goes (joined to stdout unless told; X tooldef: away, tooldef 0.3.0)."""
    r = resolve(root, argv)
    if nostart is not None and (not r or r[0] == 'file'):
        nostart['why'] = cannot_start_why(root)
        return 127, err_text(nostart['why'])
    if not r:
        return 127, nothing_to_call(root)
    kind, target, rest = r
    end = time.time() + timeout if timeout else None

    def expired():
        return (cancel is not None and cancel.is_set()) or (end is not None and time.time() > end)

    def why():
        if cancel is not None and cancel.is_set():
            return 130, 'cancelled\n'
        return 124, f'timed out after {timeout:g} s\n'
    if kind == 'file':
        b = _read_file(target)
        return b if isinstance(b, tuple) else (0, b.decode('utf-8', 'replace'))
    if kind == 'inout':
        try:
            return untrail_text(target, inout_call(target, rest, data, end, cancel), root)
        except TimeoutError:
            return why()
        except OSError as e:
            if nostart is not None:
                nostart['why'] = f'{target}in: {e.strerror or e}'
            return 126, err_text(f'cannot use {target}in / {target}out: {e}')
    if kind == 'exec':
        try:
            p = subprocess.Popen([target] + rest, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=stderr, start_new_session=True, env=env, cwd=cwd)
        except OSError as e:
            if nostart is not None:
                nostart['why'] = f'{target}: {e.strerror or e}'
            return 126, err_text(f'cannot run {target}: {e}')
        if procs is not None:
            procs.add(p)
        buf = []

        def feed():
            try:
                p.stdin.write(data)
                p.stdin.close()
            except OSError:
                pass

        def drain():
            for b in iter(lambda: p.stdout.read1(65536), b''):
                buf.append(b)
        threading.Thread(target=feed, daemon=True).start()
        td = threading.Thread(target=drain, daemon=True)
        td.start()
        try:
            while True:
                try:
                    p.wait(timeout=0.03)
                    break
                except subprocess.TimeoutExpired:
                    if expired():
                        killpg(p)
                        p.wait()
                        if partial:
                            td.join(1)
                            return why()[0], b''.join(buf).decode('utf-8', 'replace')
                        return why()
            td.join(1)
        finally:
            if procs is not None:
                procs.discard(p)
        return p.returncode, b''.join(buf).decode('utf-8', 'replace')
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        c.settimeout(5)
        unix_addr(target, c.connect)
        c.sendall(argv_line(rest) + data)      # rule 3a
        c.shutdown(socket.SHUT_WR)
    except OSError as e:
        c.close()
        if nostart is not None:
            nostart['why'] = f'{target}: {e.strerror or e}'
        return 126, err_text(f'cannot connect to {target}: {e}')
    c.settimeout(0.05)
    chunks = []
    while True:
        if expired():
            c.close()
            if partial:
                return why()[0], split_trailer(b''.join(chunks))[0].decode('utf-8', 'replace')
            return why()
        try:
            b = c.recv(65536)
        except socket.timeout:
            continue
        except OSError:
            b = b''
        if not b:
            break
        chunks.append(b)
    c.close()
    return untrail_text(target, b''.join(chunks), root)


# ---------- server side of .sock ----------

class Out:
    """What a handler writes to: str or bytes, straight down the connection (stdout and stderr are one stream, rule 7)."""
    def __init__(self, c):
        self.c = c

    def write(self, s):
        if isinstance(s, str):
            s = s.encode()
        try:
            self.c.sendall(s)
        except OSError:
            pass


class Server:
    """A served unix socket: the listening socket and the connections still being answered (stop_serving waits a bit
    for them, so a reply such as the one to "ctl stop" gets its trailer out before the process ends)."""
    def __init__(self, path, sock):
        self.path, self.sock = path, sock
        self.cv = threading.Condition()
        self.busy = 0
        self.conns = set()      # the connections being answered


def serve(path, handler, name=''):
    """Serve path as a unix socket: first line = argv (read_argv_line: split on white space, a piece starting with " is a
    JSON string, base spec 0.4.0 call rule 3a), the rest = stdin; handler(argv, stdin, out) -> exit code, sent back as
    the trailer "\0exit N\n" after the reply (call format v0.0.9 rule 6). A first line that is not well formed is not
    run: exit 2 (BAD_LINE_RC). A usage error is exit 2, a bug of ours exit 1 (all with an English "error: " text)."""
    if os.path.lexists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    unix_addr(path, s.bind)
    s.listen(64)
    srv = Server(path, s)

    def one(c):
        try:
            f = c.makefile('rb')
            out = Out(c)
            argv = []
            try:
                argv = read_argv_line(f.readline().decode('utf-8', 'replace'))     # rule 3a
                rc = handler(argv, f, out)
            except LineError as e:      # rule 3a: not well formed -> not run, not 0, English on stdout
                out.write(bad_line_text(str(e)))
                rc = BAD_LINE_RC
            except UsageError as e:
                out.write(err_text(str(e)))
                rc = 2
            except Exception as e:      # a bug must not kill the server
                out.write(err_text(f'internal error: {e!r}'))
                # proc rule 15: no conversation in the log -- only the command words, never the text that came with them
                logline(name or 'proc', f'BUG in {" ".join(argv[:2])!r}: {type(e).__name__}')
                rc = 1
            out.write(trailer(rc))
        finally:
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            c.close()
            with srv.cv:
                srv.busy -= 1
                srv.conns.discard(c)
                srv.cv.notify_all()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            with srv.cv:
                srv.busy += 1
                srv.conns.add(c)
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return srv


def stop_listening(srvs):
    """Take no new connections and take the socket files away now (agent rule 60: the moment it starts to stop); the
    calls in flight go on (stop_serving_all later ends them and waits)."""
    for srv in srvs:
        try:
            srv.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        srv.sock.close()
        try:
            os.unlink(srv.path)
        except OSError:
            pass


def stop_serving(srv, path=None, wait=0):
    stop_serving_all([srv], wait)


def stop_serving_all(srvs, wait=0):
    """Stop taking connections on all of them; end the input of the calls still being answered (a chat waiting for its
    next line sees the end of its stdin and finishes, user-advice 12-07: a stopping proc finishes its calls in flight);
    then wait at most `wait` s, for all of them together, for those replies (their trailers) to go out."""
    for srv in srvs:
        try:
            srv.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        srv.sock.close()
        try:
            os.unlink(srv.path)
        except OSError:
            pass
        with srv.cv:
            for c in list(srv.conns):
                try:
                    c.shutdown(socket.SHUT_RD)
                except OSError:
                    pass
    end = time.time() + wait
    for srv in srvs:
        with srv.cv:
            while srv.busy > 0 and time.time() < end:
                srv.cv.wait(max(min(end - time.time(), 0.05), 0.01))


# ---------- agent source v0.1.3: find-a-file rule, role JSON ----------

def find_named(d, name):
    """N > N.json > N.md > N.txt > other N.* (sorted). Only regular files count."""
    try:
        names = os.listdir(d)
    except OSError:
        return None

    def f(n):
        return n in names and os.path.isfile(os.path.join(d, n))
    for c in (name, name + '.json', name + '.md', name + '.txt'):
        if f(c):
            return os.path.join(d, c)
    rest = sorted(n for n in names if n.startswith(name + '.') and f(n))
    return os.path.join(d, rest[0]) if rest else None


def is_entry(v):
    return isinstance(v, dict) and isinstance(v.get('role'), str) and isinstance(v.get('text'), str)


def read_named(d, name):
    """(path, text, entries): entries is a list when the file is .json holding one entry or a list of entries, else None."""
    p = find_named(d, name)
    if not p:
        return None, '', None
    with open(p, encoding='utf-8', errors='replace') as fh:
        raw = fh.read()
    if p.endswith('.json'):
        try:
            v = json.loads(raw)
        except ValueError:
            return p, raw, None
        if is_entry(v):
            return p, raw, [v]
        if isinstance(v, list) and v and all(is_entry(x) for x in v):
            return p, raw, v
    return p, raw, None


# ---------- JSON Schema, a small subset ----------

def _type_ok(v, t):
    return {
        'object': lambda: isinstance(v, dict),
        'array': lambda: isinstance(v, list),
        'string': lambda: isinstance(v, str),
        'boolean': lambda: isinstance(v, bool),
        'null': lambda: v is None,
        'integer': lambda: isinstance(v, int) and not isinstance(v, bool),
        'number': lambda: isinstance(v, (int, float)) and not isinstance(v, bool),
    }.get(t, lambda: True)()


def validate(v, s, path='$'):
    """Supported: type (one or a list), enum, const, properties, required, additionalProperties (false or a schema),
    items (one schema), minimum, maximum, minLength, maxLength, minItems, maxItems. Everything else is ignored."""
    if not isinstance(s, dict):
        return []
    t = s.get('type')
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_type_ok(v, x) for x in ts):
            return [f'{path}: expected {"/".join(ts)}']
    errs = []
    if 'enum' in s and v not in s['enum']:
        errs.append(f'{path}: must be one of {json.dumps(s["enum"])}')
    if 'const' in s and v != s['const']:
        errs.append(f'{path}: must be {json.dumps(s["const"])}')
    if isinstance(v, dict):
        props = s.get('properties') or {}
        for r in s.get('required') or []:
            if r not in v:
                errs.append(f'{path}: missing required "{r}"')
        ap = s.get('additionalProperties', True)
        for k, x in v.items():
            if k in props:
                errs += validate(x, props[k], f'{path}.{k}')
            elif ap is False:
                errs.append(f'{path}: unexpected "{k}"')
            elif isinstance(ap, dict):
                errs += validate(x, ap, f'{path}.{k}')
    if isinstance(v, list):
        if isinstance(s.get('items'), dict):
            for i, x in enumerate(v):
                errs += validate(x, s['items'], f'{path}[{i}]')
        if 'minItems' in s and len(v) < s['minItems']:
            errs.append(f'{path}: fewer than {s["minItems"]} items')
        if 'maxItems' in s and len(v) > s['maxItems']:
            errs.append(f'{path}: more than {s["maxItems"]} items')
    if _type_ok(v, 'number'):
        if 'minimum' in s and v < s['minimum']:
            errs.append(f'{path}: less than {s["minimum"]}')
        if 'maximum' in s and v > s['maximum']:
            errs.append(f'{path}: more than {s["maximum"]}')
    if isinstance(v, str):
        if 'minLength' in s and len(v) < s['minLength']:
            errs.append(f'{path}: shorter than {s["minLength"]}')
        if 'maxLength' in s and len(v) > s['maxLength']:
            errs.append(f'{path}: longer than {s["maxLength"]}')
    return errs


# ---------- tooldef v0.1.0 ----------

def read_tooldef(target, timeout=10):
    """tooldef 0.3.0 rule 1. Folder: X/tooldef.json and X itself callable. File: callable (a plain file that cannot
    be run is no tool), `X tooldef` prints the JSON on stdout (stderr apart). Raises ValueError."""
    if os.path.isdir(target):
        if not method(target):
            raise ValueError(f'{target}: folder has no .exec or .sock (cannot be called)')
        try:
            with open(os.path.join(target, 'tooldef.json'), encoding='utf-8') as fh:
                td = json.load(fh)
        except (OSError, ValueError) as e:
            raise ValueError(f'{target}/tooldef.json: {e}')
    else:
        if not method(target):
            raise ValueError(f'{target}: not executable and not a socket')
        rc, out = call_capture(target, ['tooldef'], b'', timeout=timeout, stderr=subprocess.DEVNULL)   # stdout only (0.3.0)
        if rc != 0:
            raise ValueError(f'`{target} tooldef` exited {rc}: {out.strip()[:200]}')
        try:
            td = json.loads(out)
        except ValueError as e:
            raise ValueError(f'`{target} tooldef` did not print JSON: {e}')
    if not isinstance(td, dict) or not isinstance(td.get('name'), str) or not td['name'] \
            or not isinstance(td.get('description'), str) or not isinstance(td.get('inputSchema'), dict):
        raise ValueError(f'{target}: tooldef needs "name" (string), "description" (string, may be empty), '
                         f'"inputSchema" (object)')
    if not TOOL_NAME.fullmatch(td['name']):
        raise ValueError(f'{target}: tooldef "name" is 1-64 of A-Z a-z 0-9 _ - (tooldef 0.3.0 rule 1), not '
                         f'{json.dumps(td["name"])[:80]}')
    return td


TOOL_NAME = re.compile(r'[A-Za-z0-9_-]{1,64}')     # tooldef 0.3.0 rule 1
