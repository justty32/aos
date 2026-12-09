# aoscaller.py: one call from the caller's side (from aoslib.py, 12-09) -- streaming both ways (call_stream, aoscall) or all at once with a timeout, a cancel and "could not be started" (call_capture, hooks, tools, the llm).
import os, signal, socket, subprocess, threading, time

from aosargs import argv_line, err_text
from aosfind import nothing_to_call, resolve, unix_addr
from aostrail import Untrail, _read1, _read_file, inout_call, split_trailer, untrail_text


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
