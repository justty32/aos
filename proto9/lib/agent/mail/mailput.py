# mailput.py: a sender puts a letter into a receiver's mail door itself, in its own process, running nothing of the receiver's.
# "put" in aos-spec/agent/mail. put_to(R, raw): the letter checked first (1 MiB), then a walk from R (R itself may be a
# link; below it nothing is followed: O_NOFOLLOW at each name), R/agent/mail/door and door/spool must be real folders of
# this user, the letter handed to door/.sock (a unix socket or a pointer file, "sock" in aos-spec/base/req; 5 s to connect, 20 s for the answer, at most 64 KiB of it) or, when nobody
# answers there, written into door/spool (the very bytes checked, through the folder's fd, 0600, a cap on the whole
# spool). R with a NUL, a lone surrogate or a ".." part is refused; whatever goes wrong on the way is a Put, never an
# exception; R and paths in what it says are made fit to print (mailspool.shown). deliver(to, data): mail send's way in
# (put_to). Standard library, mailspool, kernfd, aos_box, aos_real, aos_wire and aos_sock only.
import errno, os, socket, stat, time
from collections import namedtuple

import aos_box
import aos_real
import kernfd
import mailspool as M
try:
    from aos_wire import argv_line, unframe
except ImportError:      # aos_wire is in base/req, not on the path yet: aos_path puts it there
    import aos_path      # noqa: F401
    from aos_wire import argv_line, unframe
try:
    import aos_sock
except ImportError:      # same: base/req
    import aos_path      # noqa: F401
    import aos_sock

CONNECT_WAIT = 5      # ours: 5 s to connect to the receiver's .sock ...
REPLY_WAIT = 20       # ... and 20 s from then to hand the letter over and have the whole answer (at most M.REPLY_MAX bytes)
_s = M.shown_root     # a path nobody vouches for, made fit to print (one line, no control characters); M.shown: words, cut short

Put = namedtuple('Put', 'rc text kind')      # rc: exit code; text: English (ours) or what R said (M.said_text);
# kind: 'ok', 'not' (surely not in), 'said' (R said no), 'unsure' (it may be in: not to be sent again as it is)


class _No(Exception): """Not sent, for a reason of ours found on the way: (rc, English)."""


def unsure(R):
    return f'It is not sure whether the letter is in: before sending it again, ask {_s(R)} to look in its mailbox (mail ' \
        'ls), or it may get it twice.'


def busy(R, how):      # whatever the way it was told, it is surely not in
    return f'{_s(R)} is busy ({how}: too many senders at once?): the letter is not in; send it again in a little while'


def root_why(R):
    """R as given -> (its real path: no "." parts, doubled or trailing "/", and not through a stand-in folder (aos_real),
    None), or (None, English why not): no real path is found or nothing is there, not absolute,
    a NUL or a lone surrogate (no file name holds them), a ".." part (normpath folds it before a link on the way is
    followed: /a/link/../b would be taken for /a/b; so it is refused)."""
    if not isinstance(R, str) or not R.startswith('/'):
        return None, f'"{_s(R)}": a letter goes to the root of an agent (give an absolute path); not sent'
    if '\0' in R or any('\ud800' <= c <= '\udfff' for c in R):
        return None, f'"{_s(R)}" has a NUL or a lone surrogate in it: no folder is named so; not sent'
    if '..' in R.split('/'):
        return None, f'"{_s(R)}" has a ".." part: give the root as an absolute path without ".."; not sent'
    try:
        return aos_real.real_of(R), None
    except aos_real.NoReal as e:
        return None, f'{_s(e)}: not sent'


def _below(fd, n, path, R, want_dir=True):
    """(an O_PATH fd, its stat) of n in the folder fd, not followed. FileNotFoundError: not there; _No: a link, the
    wrong kind, or not to be looked at."""
    try:
        nfd = os.open(n, kernfd.PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        raise
    except OSError as e:
        raise _No(1, f'cannot look at {_s(path)} ({e.strerror or e}); not tried another way. Whoever runs {_s(R)} can fix '
                     'its mail door (each folder on the way must be readable and searchable)')
    try:      # nfd closed whatever goes wrong
        st = os.fstat(nfd)
        to = os.readlink(n, dir_fd=fd) if stat.S_ISLNK(st.st_mode) else None
        if to is not None or (want_dir and not stat.S_ISDIR(st.st_mode)):
            raise _No(1, f'{_s(path)} is ' + (f'a symbolic link (to {M.shown(to)})' if to is not None else
                                              f'{kernfd.what(st)}, not a folder') + ': below a receiver\'s root nothing '
                         f'is followed through a link and only a folder is gone into, so {_s(R)} does not look like a mail '
                         'door; not sent')
    except BaseException:
        os.close(nfd)
        raise
    return nfd, st


def _in_box(R, rfd):
    """R lies below the root of a proc shut in: what was opened must lie there too, else a link the proc made leads the
    letter to somebody else. Looked at on the opened folder, so a link put there meanwhile does not get past it."""
    try:
        real = os.readlink(f'/proc/self/fd/{rfd}')
    except OSError:      # no /proc: nothing is shut in here
        return
    b = os.path.dirname(os.path.normpath(R))
    while b != '/':
        if (os.path.basename(os.path.dirname(b)) == 'procs' or aos_box.is_instance(os.path.realpath(b))) and aos_box.record_shuts(b) and \
                not (real + '/').startswith(os.path.realpath(b) + '/'):
            raise _No(1, f'{_s(R)} leads out of {_s(b)}, which is shut in: not sent')
        b = os.path.dirname(b)


def _walk(R, fds):
    """The fds of R (followed: R itself may be a link), R/agent, R/agent/mail (not followed); each kept in fds."""
    try:
        rfd = os.open(R, os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    except FileNotFoundError:
        raise _No(127, f'nothing is at {_s(R)} (no such folder): not sent')
    except NotADirectoryError:
        raise _No(1, f'{_s(R)} is not a folder (a letter goes to the root of an agent): not sent')
    except OSError as e:
        raise _No(1, f'cannot look at {_s(R)} ({e.strerror or e}): not sent')
    fds.append(rfd)
    _in_box(R, rfd)
    for n, path in (('agent', os.path.join(R, 'agent')), ('mail', os.path.join(R, 'agent', 'mail'))):
        try:
            fds.append(_below(fds[-1], n, path, R)[0])
        except FileNotFoundError:
            raise _No(1, f'{_s(R)} has no mail door ({_s(path)} is not there): it does not look like an agent; not sent')
    return fds[-3:]


def _guarded(R, raw, way):
    """Root and letter checked first, then way(R normalised, fds) -> Put (fds closed after); never an exception."""
    R0, (R, why) = R, root_why(R)
    if why:
        return Put(2 if not isinstance(R0, str) or not R0.startswith('/') else 1, why, 'not')
    if len(raw) > M.MAIL_MAX:
        return Put(1, f'mail put: not taken: {M.too_big_why()} (nothing sent to {_s(R)})', 'not')
    why = M.check_letter(raw)[1]
    if why:
        return Put(1, f'mail put: not taken: {why} (checked before sending; nothing sent to {_s(R)})', 'not')
    fds = []
    try:
        return way(R, fds)
    except _No as e:
        return Put(e.args[0], e.args[1], 'not')
    except (OSError, ValueError, UnicodeError) as e:      # nothing on the way may stop the sender: said, not raised
        return Put(1, f'cannot put the letter into {_s(R)} ({_s(e)}): not sent', 'not')
    finally:
        for fd in fds:
            os.close(fd)


def put_to(R, raw):
    """The sender's side of "put" in aos-spec/agent/mail: the letter raw (bytes) into R's mail door by this process, nothing of R's run. ->
    Put. R/agent/mail/door not there: not sent."""
    def way(R, fds):
        mfd = _walk(R, fds)[2]
        door = os.path.join(R, 'agent', 'mail', 'door')
        try:
            dfd, dst = _below(mfd, 'door', door, R)
        except FileNotFoundError:
            raise _No(1, f'{_s(R)} has no mail door ({_s(door)} is not there): an agent from before mail 0.8.0; start '
                         'it again to give it one. Not sent')
        fds.append(dfd)
        try:
            sfd, sst = _below(dfd, 'spool', os.path.join(door, 'spool'), R)
        except FileNotFoundError:
            raise _No(1, f'{_s(door)} has no spool folder: {_s(R)} does not look like a mail door; not sent')
        os.close(sfd)
        if dst.st_uid != os.geteuid() or sst.st_uid != os.geteuid():      # not to write a folder of another user
            raise _No(1, f'{_s(door)} is not this user\'s (owner uid {dst.st_uid}): {_s(R)} does not look like a mail '
                         'door that takes this sender\'s letters; not sent')
        r = _hand_sock(dfd, os.path.join(door, '.sock'), ['put'], raw, R)
        return r if r is not None else _spool(R, dfd, os.path.join(door, 'spool'), raw)
    return _guarded(R, raw, way)


def deliver(to, data):
    """"Delivery" in aos-spec/agent/mail, the sender's side (mail send): put the letter (data) into the receiver's mail
    door in this process -- nothing of the receiver's is run (mailput.put_to). -> mailput.Put (rc, text, kind). Kept in one function: whoever changes how a
    sender delivers changes this."""
    return put_to(to, data)


def _hand_sock(fd, path, argv, raw, R):
    """Hand the letter to the sock .sock in the folder fd (not followed): a unix socket or a pointer file ("sock" in
    aos-spec/base/req). -> Put, or None: nobody there (no sock, it refuses or does not answer, or a plain file that is no
    pointer), so the caller puts it in the spool."""
    try:
        kfd = os.open('.sock', kernfd.PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise _No(1, f'cannot look at {_s(path)} ({e.strerror or e}); not sent')
    try:
        m = os.fstat(kfd).st_mode
        if stat.S_ISLNK(m):
            raise _No(1, f'{_s(path)} is a symbolic link (to {M.shown(os.readlink(".sock", dir_fd=fd))}): below a receiver\'s '
                         'root nothing is followed through a link; not sent')
        if stat.S_ISSOCK(m):
            return hand(kfd, argv, raw, R)
        if stat.S_ISREG(m):
            ptr = aos_sock.pointer(f'/proc/self/fd/{kfd}')
            return hand_tcp(ptr, argv, raw, R) if ptr is not None else None
        return None
    finally:
        os.close(kfd)


def hand(kfd, argv, raw, R):
    """argv and the letter on the socket kfd (O_PATH: through /proc/self/fd, no 107-byte limit); R's answer: at most
    M.REPLY_MAX bytes, all within REPLY_WAIT s. -> Put, or None when it refuses."""
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM | socket.SOCK_CLOEXEC)
    try:
        c.settimeout(CONNECT_WAIT)
        try:
            c.connect(f'/proc/self/fd/{kfd}')
        except (ConnectionRefusedError, FileNotFoundError):
            return None
        except socket.timeout:
            return Put(126, busy(R, f'it did not let the letter in within {CONNECT_WAIT} s'), 'not')
        except OSError as e:
            if e.errno in (errno.EAGAIN, errno.EWOULDBLOCK):      # its queue of callers waiting to be let in is full
                return Put(126, busy(R, 'it lets no more callers wait now'), 'not')
            return Put(126, f'cannot reach {_s(R)} ({e.strerror or e}): the letter is not in', 'not')
        return _talk(c, argv, raw, R)
    finally:
        c.close()


def hand_tcp(ptr, argv, raw, R):
    """As hand, over a pointer file's (port, token): TCP to 127.0.0.1, the token, "ok" within aos_sock.TCP_WAIT s. -> Put, or None
    when it cannot connect or says something else than "ok" (nothing of the letter was sent: the caller spools it). It says
    nothing in time: busy, not in."""
    c = socket.socket(socket.AF_INET, socket.SOCK_STREAM | socket.SOCK_CLOEXEC)
    try:
        c.settimeout(aos_sock.TCP_WAIT)
        try:
            c.connect(('127.0.0.1', ptr[0]))
        except (socket.timeout, OSError):
            return None
        try:
            aos_sock._hello(c, ptr[1])
        except aos_sock.NoAnswer:      # it runs (a stopped one takes no connection): in the spool the letter would lie unread
            return Put(126, busy(R, f'it did not let the letter in within {aos_sock.TCP_WAIT} s'), 'not')
        except aos_sock.NotOk:
            return None
        return _talk(c, argv, raw, R)
    finally:
        c.close()


def _talk(c, argv, raw, R):
    """On the connected socket c: argv and the letter, then R's whole answer (REPLY_WAIT s, at most M.REPLY_MAX bytes). -> Put."""
    end, got, sent = time.monotonic() + REPLY_WAIT, b'', False
    try:
        c.settimeout(REPLY_WAIT)
        c.sendall(argv_line(argv) + raw)
        c.shutdown(socket.SHUT_WR)
        sent = True
        while len(got) <= M.REPLY_MAX + 4096:      # + its frame heads (ours: 4 KiB for them)
            c.settimeout(max(end - time.monotonic(), 0.01))
            b = c.recv(65536)
            if not b:
                break
            got += b
        else:
            return Put(1, f'{_s(R)} answered more than {M.REPLY_MAX} bytes (not read on). ' + unsure(R), 'unsure')
    except socket.timeout:
        if not sent:      # not all of it went: R takes no letter cut short
            return Put(124, f'{_s(R)} did not read the letter within {REPLY_WAIT} s (frozen or busy?): the letter is '
                            'not in; send it again later', 'not')
        return Put(124, f'{_s(R)} did not answer within {REPLY_WAIT} s. ' + unsure(R), 'unsure')
    except OSError as e:
        if not got and (not sent or e.errno in (errno.ECONNRESET, errno.EPIPE)):      # closed unread: too many at once
            return Put(126, busy(R, 'it closed the connection without reading the letter'), 'not')
        if not got:
            return Put(125, f'{_s(R)} broke off the connection ({e.strerror or e}). ' + unsure(R), 'unsure')
    n, why, _, _, body = unframe(got)      # o and e in the order they came
    if len(body) > M.REPLY_MAX:
        return Put(1, f'{_s(R)} answered more than {M.REPLY_MAX} bytes (not read on). ' + unsure(R), 'unsure')
    if n is None:
        why = f'not in frames: {M.shown(why)}' if why else 'no closing frame "x N" at its end'
        return Put(125, f'{_s(R)} cut its answer short ({why}). ' + unsure(R), 'unsure')
    text = body.decode('utf-8', 'replace')
    if n:
        return Put(n, M.said_text(R, text), 'said')
    line = text.strip('\n')
    return Put(0, '' if not line else line if line == M.not_running_text(R) else M.said_text(R, line), 'ok')


def _spool(R, pfd, path, raw):
    """R is not running: raw (the very bytes checked: not written out again, that could make it larger) into the folder
    spool of the folder pfd (not followed; not made when it is not there). -> Put."""
    try:
        sfd = os.open('spool', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=pfd)
    except OSError as e:
        return Put(1, f'{_s(R)} is not running and its spool {_s(path)} cannot be opened ({e.strerror or e}); not sent',
                   'not')
    try:
        mfd = os.open('..', os.O_PATH | os.O_DIRECTORY, dir_fd=pfd)      # pfd is mail/door, not a link: its parent is mail
        try:
            limits = M.box_limits(mfd)
        finally:
            os.close(mfd)
        M.spool_put(sfd, raw, limits)
    except M.SpoolFull as e:
        return Put(1, f'{_s(R)} is not running and its spool {_s(path)} is full ({e}): wait until it starts and reads '
                      'them, then send it again; not sent', 'not')
    except OSError as e:
        return Put(1, f'{_s(R)} is not running and the letter cannot be put in its spool {_s(path)} ({e.strerror or e}); '
                      'not sent', 'not')
    finally:
        os.close(sfd)
    return Put(0, M.not_running_text(R), 'ok')
