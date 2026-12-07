# aoslib.py: shared pieces of the agent-1207 prototype -- call format v0.0.8 (rule 4 lookup: down only, shallow first or "deep" from .aosm; self-exec, .sock, .in/.out FIFOs, a plain file prints itself), a tiny unix-socket server (no exit code goes back: a failure is "error: " on stdout line 1), an argparse that raises, the absolute-unix-path check, a daemon's own log file, the find-a-file rule, role-JSON reading, a small JSON Schema subset, tooldef reading.
import argparse, json, os, re, select, signal, socket, stat, subprocess, sys, threading, time

ERR = 'error: '      # agent v0.1.0 #5 / kernel: a failed command's stdout starts with this (no exit code over .sock)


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


def err_text(text):
    """The stdout of a failed command: line 1 starts with "error: " (added unless it is there already)."""
    text = text if text.endswith('\n') else text + '\n'
    return text if text.startswith(ERR) else ERR + text


def failed(rc, text):
    """A call failed: exit code non-0 (self-exec) or stdout line 1 "error: " (.sock, where no code comes back)."""
    return rc != 0 or text.startswith(ERR)


def path_check(what, t, not_unix):
    """Commands that take absolute paths only (kernel exec/add, llm set, tools add, hook add). user-advice 12-07 (4th round):
    one with "://" in it is not a unix path; starting with "/" is absolute; anything else (./x, ../x, x) is relative.
    not_unix: the English for the first case. -> (exit code, English stdout) or None."""
    if '://' in t:
        return 1, f'{what}: "{t}" is not a unix path (it has "://"); {not_unix}'
    if not t.startswith('/'):
        return 2, (f'{what}: "{t}" is a relative path; only absolute paths are taken here (a relative one would be read '
                   f'from the cwd of whoever runs this, not yours). Give an absolute path instead, e.g. $(realpath {t})')
    return None


def open_log(path):
    """A daemon's own log goes into its own file (user-advice 12-07, 4th round: a kernel does not keep its targets' output,
    and a process log is not "a command printing to stderr"): fd 2 and sys.stderr both go to path (appended)."""
    f = open(path, 'a', buffering=1)
    os.dup2(f.fileno(), 2)
    sys.stderr = f


# ---------- call format v0.0.8 ----------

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
    """"shallow" (the default) or "deep" when ROOT/.aosm (JSON) says {"lookup": "deep"}. Only the given root's .aosm is read."""
    try:
        with open(os.path.join(root, '.aosm'), encoding='utf-8') as fh:
            v = json.load(fh)
        return 'deep' if isinstance(v, dict) and v.get('lookup') == 'deep' else 'shallow'
    except (OSError, ValueError):
        return 'shallow'


def _name_ok(a):
    return bool(a) and '/' not in a and a not in ('.', '..')


def resolve(root, argv):
    """Rule 4: (N, a b c) == (N/a, b c). Down only, never up. Shallow (default): N callable -> all of argv to N; else
    N/a, and so on. Deep (.aosm "lookup": "deep"): from the deepest N/a/b/c, one level back while it cannot be called.
    Where the search ends on a plain file (no exec bit, not a socket), calling it = printing it; the rest of argv and
    stdin are ignored. Returns (kind, target, rest_argv) with kind exec|sock|inout|file, or None."""
    root = os.path.abspath(root)
    if lookup_mode(root) == 'deep':
        chain, p = [(root, 0)], root
        for k, a in enumerate(argv):
            if not os.path.isdir(p) or not _name_ok(a):
                break
            p = os.path.join(p, a)
            chain.append((p, k + 1))
        last = chain[-1][0]
        for p, k in reversed(chain):
            m = method(p)
            if m:
                return m[0], m[1], list(argv[k:])
            if p == last and is_plain_file(p):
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


def _read1(f):
    return f.read1(65536) if hasattr(f, 'read1') else f.read(65536)


def inout_call(base, argv, data, end=None, cancel=None):
    """Rule 3b: write the argv line + stdin to BASE+"in" and close it (closing = the end of the input; our own, rule 7),
    then read the reply from BASE+"out" until the server closes it. BASE is "N/." or "N." (both FIFOs). Gives up at end
    (time.time()) or on cancel -> TimeoutError; no reader on .in within 5 s -> OSError."""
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
        os.write(wfd, (' '.join(argv) + '\n').encode() + data)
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


def call_stream(root, argv, in_file, write, r=None):
    """One call, streaming both ways (stdin from in_file, output to write). Returns the exit code: the callee's when
    self-executed; over .sock or .in/.out none comes back (rule 6), so 0 once there was a reply.
    127 = nothing to call, 126 = cannot connect / cannot run. r: an already resolved (kind, target, rest)."""
    r = r or resolve(root, argv)
    if not r:
        write(nothing_to_call(root).encode())
        return 127
    kind, target, rest = r
    if kind == 'file':
        with open(target, 'rb') as fh:
            for b in iter(lambda: fh.read(65536), b''):
                write(b)
        return 0
    if kind == 'inout':
        data = in_file.read() if in_file is not None else b''
        try:
            write(inout_call(target, rest, data))
        except (OSError, TimeoutError) as e:
            write(err_text(f'cannot use {target}in / {target}out: {e}').encode())
            return 126
        return 0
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
        c.connect(target)
        c.settimeout(None)
    except OSError as e:
        write(err_text(f'cannot connect to {target}: {e}').encode())
        return 126
    c.sendall((' '.join(rest) + '\n').encode())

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
    while True:
        try:
            b = c.recv(65536)
        except OSError:
            b = b''
        if not b:
            break
        write(b)
    c.close()
    return 0          # rule 6: over .sock the caller only knows it got a reply


def killpg(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass


def call_capture(root, argv, data=b'', timeout=None, cancel=None, env=None, procs=None, cwd=None):
    """One call with all of stdin given and all output collected: (exit code, text). Over .sock / .in/.out no exit
    code comes back (rule 6): 0 once there was a reply. 124 = timed out, 130 = cancelled (both kill the callee's
    process group when we started it)."""
    r = resolve(root, argv)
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
        with open(target, 'rb') as fh:
            return 0, fh.read().decode('utf-8', 'replace')
    if kind == 'inout':
        try:
            return 0, inout_call(target, rest, data, end, cancel).decode('utf-8', 'replace')
        except TimeoutError:
            return why()
        except OSError as e:
            return 126, err_text(f'cannot use {target}in / {target}out: {e}')
    if kind == 'exec':
        try:
            p = subprocess.Popen([target] + rest, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, start_new_session=True, env=env, cwd=cwd)
        except OSError as e:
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
                        return why()
            td.join(1)
        finally:
            if procs is not None:
                procs.discard(p)
        return p.returncode, b''.join(buf).decode('utf-8', 'replace')
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        c.settimeout(5)
        c.connect(target)
        c.sendall((' '.join(rest) + '\n').encode() + data)
        c.shutdown(socket.SHUT_WR)
    except OSError as e:
        c.close()
        return 126, err_text(f'cannot connect to {target}: {e}')
    c.settimeout(0.05)
    chunks = []
    while True:
        if expired():
            c.close()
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
    return 0, b''.join(chunks).decode('utf-8', 'replace')


# ---------- server side of .sock ----------

class Out:
    """What a handler writes to: str or bytes, straight down the connection (stdout and stderr are one stream, rule 7).
    Keeps the first bytes so the server can check a failure starts with "error: "."""
    def __init__(self, c):
        self.c = c
        self.head = b''

    def write(self, s):
        if isinstance(s, str):
            s = s.encode()
        if len(self.head) < 16:
            self.head += s[:16]
        try:
            self.c.sendall(s)
        except OSError:
            pass


def serve(path, handler, name=''):
    """Serve path as a unix socket: first line = argv (split on whitespace), the rest = stdin; handler(argv, stdin, out)
    -> exit code. No exit code goes back (rule 6, agent v0.1.0 #5): a failed command writes "error: ..." as line 1.
    A non-0 return whose output does not start so is a bug of ours: logged as "BUG" (run.sh looks for it)."""
    if os.path.lexists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(path)
    s.listen(64)

    def one(c):
        try:
            f = c.makefile('rb')
            argv = f.readline().decode('utf-8', 'replace').split()
            out = Out(c)
            try:
                rc = handler(argv, f, out)
            except UsageError as e:
                out.write(err_text(str(e)))
                rc = 2
            except Exception as e:      # a bug must not kill the server
                out.write(err_text(f'internal error: {e!r}'))
                rc = 1
            if rc and not out.head.startswith(ERR.encode()):
                sys.stderr.write(f'BUG {name or path}: {" ".join(argv)!r} returned {rc} without "error: " on line 1\n')
                sys.stderr.flush()
        finally:
            try:
                c.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            c.close()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return s


def stop_serving(s, path):
    try:
        s.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    s.close()
    try:
        os.unlink(path)
    except OSError:
        pass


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
    """Folder: X/tooldef.json and X itself callable. File: `X tooldef` prints the JSON. Raises ValueError."""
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
        rc, out = call_capture(target, ['tooldef'], b'', timeout=timeout)
        if rc != 0:
            raise ValueError(f'`{target} tooldef` exited {rc}: {out.strip()[:200]}')
        try:
            td = json.loads(out)
        except ValueError as e:
            raise ValueError(f'`{target} tooldef` did not print JSON: {e}')
    if not isinstance(td, dict) or not isinstance(td.get('name'), str) or not td['name'] \
            or not isinstance(td.get('description'), str) or not isinstance(td.get('inputSchema'), dict):
        raise ValueError(f'{target}: tooldef needs "name" (string), "description" (string), "inputSchema" (object)')
    return td
