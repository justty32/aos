# mailput.py: a sender puts a letter into a receiver's mail door itself, in its own process, running nothing of the receiver's (line alt-mailb-1213, mail fix b step 1) -- put_to(R, raw): the letter checked first (1 MiB), then a walk from R (R itself may be a link; below it nothing is followed: O_NOFOLLOW at each name), R/agent/mail/door and door/spool must be real folders of this user, the letter handed to door/.sock (5 s to connect, 20 s for the answer, at most 64 KiB of it) or, when nobody answers there, written into door/spool (the very bytes checked, through the folder's fd, 0600, a cap on the whole spool). old_put(R, raw) and OLD_WAY: for a receiver from before the door (no door, agent/mail/.exec a link to mail-exec, not shut in), the same done this runtime's way on R/agent/.sock and R/agent/mail/spool; it goes once every agent has a door. Line alt-mailb-1213b: R with a NUL, a lone surrogate or a ".." part is refused; whatever goes wrong on the way is a Put, never an exception; R and paths in what it says are made fit to print (mailspool.shown). Standard library, mailspool, kernfd and aoswire only: packed into door/.exec too (maildoor.packed).
import errno, json, os, socket, stat, time
from collections import namedtuple

import kernfd
import mailspool as M
try:
    from aoswire import argv_line, unframe
except ImportError:      # run from the prototype's folder (mail-put): proto9/aos holds it
    import aospath      # noqa: F401
    from aoswire import argv_line, unframe

OLD_WAY = True        # the way back for a receiver from before the door (old_put); a later commit takes it away
CONNECT_WAIT = 5      # ours: 5 s to connect to the receiver's .sock ...
REPLY_WAIT = 20       # ... and 20 s from then to hand the letter over and have the whole answer (at most M.REPLY_MAX bytes)
REG_MAX = 4 << 20     # a kernel's registry.json is read to 4 MiB (looking whether the receiver is shut in)
_s = M.shown          # a path or words nobody vouches for, made fit to print (one line, no control characters, cut)

Put = namedtuple('Put', 'rc text kind old')      # rc: exit code; text: English (ours) or what R said (M.said_text);
# kind: 'ok', 'not' (surely not in), 'said' (R said no), 'unsure' (it may be in: not to be sent again as it is); old: the old way


class _No(Exception): """Not sent, for a reason of ours found on the way: (rc, English)."""


def old_line(R):
    return f'used the old delivery way for {_s(R)}: it has no mail door (an agent from before mail 0.8.0; start it again ' \
        'to give it one)'


def unsure(R):
    return f'It is not sure whether the letter is in: before sending it again, ask {_s(R)} to look in its mailbox (mail ' \
        'ls), or it may get it twice.'


def busy(R, how):      # line alt-mailb-1213b: whatever the way it was told, it is surely not in
    return f'{_s(R)} is busy ({how}: too many senders at once?): the letter is not in; send it again in a little while'


def root_why(R):
    """R as given -> (R without "." parts and doubled or trailing "/", None), or (None, English why not): not absolute,
    a NUL or a lone surrogate (no file name holds them), a ".." part (normpath folds it before a link on the way is
    followed: /a/link/../b would be taken for /a/b; so it is refused)."""
    if not isinstance(R, str) or not R.startswith('/'):
        return None, f'"{_s(R)}": a letter goes to the root of an agent (give an absolute path); not sent'
    if '\0' in R or any('\ud800' <= c <= '\udfff' for c in R):
        return None, f'"{_s(R)}" has a NUL or a lone surrogate in it: no folder is named so; not sent'
    if '..' in R.split('/'):
        return None, f'"{_s(R)}" has a ".." part: give the root as an absolute path without ".."; not sent'
    return os.path.normpath(R), None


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
    try:      # nfd closed whatever goes wrong (line alt-mailb-1213b)
        st = os.fstat(nfd)
        to = os.readlink(n, dir_fd=fd) if stat.S_ISLNK(st.st_mode) else None
        if to is not None or (want_dir and not stat.S_ISDIR(st.st_mode)):
            raise _No(1, f'{_s(path)} is ' + (f'a symbolic link (to {_s(to)})' if to is not None else
                                              f'{kernfd.what(st)}, not a folder') + ': below a receiver\'s root nothing '
                         f'is followed through a link and only a folder is gone into, so {_s(R)} does not look like a mail '
                         'door; not sent')
    except BaseException:
        os.close(nfd)
        raise
    return nfd, st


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
        return Put(2 if not isinstance(R0, str) or not R0.startswith('/') else 1, why, 'not', False)
    if len(raw) > M.MAIL_MAX:
        return Put(1, f'mail put: not taken: {M.too_big_why()} (nothing sent to {_s(R)})', 'not', False)
    why = M.check_letter(raw)[1]
    if why:
        return Put(1, f'mail put: not taken: {why} (checked before sending; nothing sent to {_s(R)})', 'not', False)
    fds = []
    try:
        return way(R, fds)
    except _No as e:
        return Put(e.args[0], e.args[1], 'not', False)
    except (OSError, ValueError, UnicodeError) as e:      # nothing on the way may stop the sender: said, not raised
        return Put(1, f'cannot put the letter into {_s(R)} ({_s(e)}): not sent', 'not', False)
    finally:
        for fd in fds:
            os.close(fd)


def put_to(R, raw, old_way=None):
    """mail rule 4, the sender's side: the letter raw (bytes) into R's mail door by this process, nothing of R's run. ->
    Put. R/agent/mail/door not there (only that): old_put while old_way (default OLD_WAY), else not sent."""
    def way(R, fds):
        mfd = _walk(R, fds)[2]
        door = os.path.join(R, 'agent', 'mail', 'door')
        try:
            dfd, dst = _below(mfd, 'door', door, R)
        except FileNotFoundError:
            if not (OLD_WAY if old_way is None else old_way):
                raise _No(1, f'{_s(R)} has no mail door ({_s(door)} is not there): an agent from before mail 0.8.0; start '
                             'it again to give it one. Not sent')
            return None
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
        return r if r is not None else _spool(R, dfd, os.path.join(door, 'spool'), raw, False)
    return _guarded(R, raw, way) or old_put(R, raw)      # None (no door): the way back, its fds closed first


def old_put(R, raw):
    """The way back (OLD_WAY; plan-b 3.2): no R/agent/mail/door, R/agent/mail/.exec a link named mail-exec (only read),
    R not shut in (shut_in): then as mail-exec did, here: R/agent/.sock answers -> "mail put", else R/agent/mail/spool
    (as put_to writes the door's). -> Put, old=True once R is known to be one from before the door."""
    def way(R, fds):
        rfd, afd, mfd = _walk(R, fds)
        door, mail = os.path.join(R, 'agent', 'mail', 'door'), os.path.join(R, 'agent', 'mail')
        try:
            fds.append(_below(mfd, 'door', door, R)[0])
            raise _No(1, f'{_s(R)} has a mail door now: not sent the old way (send it again)')
        except FileNotFoundError:
            pass
        try:
            st = os.lstat('.exec', dir_fd=mfd)
            to = os.readlink('.exec', dir_fd=mfd) if stat.S_ISLNK(st.st_mode) else None
        except OSError:
            to = None
        if to is None or os.path.basename(to) != 'mail-exec':
            raise _No(1, f'{_s(R)} has no mail door ({_s(door)} is not there) and is not an agent from before the door '
                         f'either ({_s(mail)}/.exec is not a link to mail-exec): it does not look like an agent that takes '
                         'letters; not sent')
        why = shut_in(R, rfd)
        if why:
            raise _No(1, why)
        r = _hand_sock(afd, os.path.join(R, 'agent', '.sock'), ['mail', 'put'], raw, R)
        r = r if r is not None else _spool(R, mfd, os.path.join(mail, 'spool'), raw, True)
        return r._replace(old=True)
    return _guarded(R, raw, way)


def shut_in(R, rfd):
    """Why R may not take the old way, from its kernel's registry.json (R as given or where it really is: K/kernel/procs/
    <id>): "ns" in its entry, or one there that cannot be read (line alt-mailb-1213b: it cannot be told). None: not so,
    or no registry to be seen (not there, or not to be looked at: a sender shut in itself cannot see it). A kernel whose
    registry is off (K/kernel/conf.json, kernel rule 39) keeps none, so this cannot tell and the letter goes the old way;
    one left from before it was turned off is read as it is (it may be old). One shut in always has a door, so the gap is
    narrow."""
    for p in dict.fromkeys((R, kernfd.real(rfd))):
        procs, kdir, i = os.path.dirname(p), os.path.dirname(os.path.dirname(p)), os.path.basename(p)
        if os.path.basename(procs) != 'procs' or os.path.basename(kdir) != 'kernel':
            continue
        reg, d, why = os.path.join(kdir, 'registry.json'), None, None
        try:
            fd = os.open(reg, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
            try:
                b = os.read(fd, REG_MAX + 1) if stat.S_ISREG(os.fstat(fd).st_mode) else None
            finally:
                os.close(fd)
            why = ('not a plain file' if b is None else f'larger than {REG_MAX} bytes' if len(b) > REG_MAX else None)
            d = json.loads(b) if why is None else None
            why = why or (None if isinstance(d, dict) and isinstance(d.get(i, {}), dict) else
                          'not a JSON object' if not isinstance(d, dict) else f'its entry for {i} is not a JSON object')
        except OSError as e:
            if e.errno in (errno.ENOENT, errno.EACCES, errno.EPERM, errno.ENOTDIR):
                continue
            why = e.strerror or str(e)
        except (ValueError, RecursionError):
            why = 'not JSON'
        if why:
            return (f'{_s(R)} has no mail door, and {_s(reg)} cannot be read ({_s(why)}), so whether it is shut in by a '
                    'namespace cannot be told: not sent the old way. Whoever runs it can start it again (that gives it '
                    'a door)')
        if d.get(i, {}).get('ns'):
            return (f'{_s(R)} has no mail door, but {_s(reg)} says it is shut in by a namespace (one shut in always has '
                    'one, put there by its kernel): not sent the old way. Whoever runs it can start it again')
    return None


def _hand_sock(fd, path, argv, raw, R):
    """Hand the letter to the socket .sock in the folder fd (not followed). -> Put, or None: nobody there (no socket,
    or it refuses: request spec rule 3), so the caller puts it in the spool."""
    try:
        kfd = os.open('.sock', kernfd.PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise _No(1, f'cannot look at {_s(path)} ({e.strerror or e}); not sent')
    try:
        m = os.fstat(kfd).st_mode
        if stat.S_ISLNK(m):
            raise _No(1, f'{_s(path)} is a symbolic link (to {_s(os.readlink(".sock", dir_fd=fd))}): below a receiver\'s '
                         'root nothing is followed through a link; not sent')
        return hand(kfd, argv, raw, R) if stat.S_ISSOCK(m) else None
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
            return Put(126, busy(R, f'it did not let the letter in within {CONNECT_WAIT} s'), 'not', False)
        except OSError as e:
            if e.errno in (errno.EAGAIN, errno.EWOULDBLOCK):      # its queue of callers waiting to be let in is full
                return Put(126, busy(R, 'it lets no more callers wait now'), 'not', False)
            return Put(126, f'cannot reach {_s(R)} ({e.strerror or e}): the letter is not in', 'not', False)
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
                return Put(1, f'{_s(R)} answered more than {M.REPLY_MAX} bytes (not read on). ' + unsure(R), 'unsure', False)
        except socket.timeout:
            if not sent:      # not all of it went: R takes no letter cut short
                return Put(124, f'{_s(R)} did not read the letter within {REPLY_WAIT} s (frozen or busy?): the letter is '
                                'not in; send it again later', 'not', False)
            return Put(124, f'{_s(R)} did not answer within {REPLY_WAIT} s. ' + unsure(R), 'unsure', False)
        except OSError as e:
            if not got and (not sent or e.errno in (errno.ECONNRESET, errno.EPIPE)):      # closed unread: too many at once
                return Put(126, busy(R, 'it closed the connection without reading the letter'), 'not', False)
            if not got:
                return Put(125, f'{_s(R)} broke off the connection ({e.strerror or e}). ' + unsure(R), 'unsure', False)
    finally:
        c.close()
    n, why, _, _, body = unframe(got)      # o and e in the order they came
    if len(body) > M.REPLY_MAX:
        return Put(1, f'{_s(R)} answered more than {M.REPLY_MAX} bytes (not read on). ' + unsure(R), 'unsure', False)
    if n is None:
        why = f'not in frames: {_s(why)}' if why else 'no closing frame "x N" at its end'
        return Put(125, f'{_s(R)} cut its answer short ({why}). ' + unsure(R), 'unsure', False)
    text = body.decode('utf-8', 'replace')
    if n:
        return Put(n, M.said_text(R, text), 'said', False)
    line = text.strip('\n')
    return Put(0, '' if not line else line if line == M.not_running_text(R) else M.said_text(R, line), 'ok', False)


def _spool(R, pfd, path, raw, old):
    """R is not running: raw (the very bytes checked: not written out again, that could make it larger) into the folder
    spool of the folder pfd (not followed; not made when it is not there). -> Put."""
    try:
        sfd = os.open('spool', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=pfd)
    except OSError as e:
        return Put(1, f'{_s(R)} is not running and its spool {_s(path)} cannot be opened ({e.strerror or e}); not sent',
                   'not', old)
    try:
        M.spool_put(sfd, raw)
    except M.SpoolFull as e:
        return Put(1, f'{_s(R)} is not running and its spool {_s(path)} is full ({e}): wait until it starts and reads '
                      'them, then send it again; not sent', 'not', old)
    except OSError as e:
        return Put(1, f'{_s(R)} is not running and the letter cannot be put in its spool {_s(path)} ({e.strerror or e}); '
                      'not sent', 'not', old)
    finally:
        os.close(sfd)
    return Put(0, M.not_running_text(R), 'ok', old)
