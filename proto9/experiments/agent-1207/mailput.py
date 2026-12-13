# mailput.py: a sender puts a letter into a receiver's mail door itself, in its own process, running nothing of the receiver's (line alt-mailb-1213, mail fix b step 1) -- put_to(R, raw): the letter checked first (1 MiB), then a walk from R (R itself may be a link; below it nothing is followed: O_NOFOLLOW at each name), R/agent/mail/door and door/spool must be real folders of this user, the letter handed to door/.sock (5 s to connect, 20 s for the answer, at most 64 KiB of it) or, when nobody answers there, written into door/spool (through the folder's fd, 0600, a cap on the whole spool). old_put(R, raw) and OLD_WAY: for a receiver from before the door (no door, agent/mail/.exec a link to mail-exec, not shut in), the same done this runtime's way on R/agent/.sock and R/agent/mail/spool; it goes once every agent has a door. Standard library, mailspool, kernfd and aoswire only: packed into door/.exec too (maildoor.packed).
import errno, json, os, socket, stat, time
from collections import namedtuple

import kernfd
import mailspool as M
try:
    from aoswire import argv_line, split_trailer
except ImportError:      # run from the prototype's folder (mail-put): proto9/aos holds it
    import aospath      # noqa: F401
    from aoswire import argv_line, split_trailer

OLD_WAY = True        # the way back for a receiver from before the door (old_put); a later commit takes it away
CONNECT_WAIT = 5      # ours: 5 s to connect to the receiver's .sock ...
REPLY_WAIT = 20       # ... and 20 s from then to hand the letter over and have the whole answer (at most M.REPLY_MAX bytes)
REG_MAX = 4 << 20     # a kernel's registry.json is read to 4 MiB (looking whether the receiver is shut in)
OLD_LINE = ('used the old delivery way for {R}: it has no mail door (an agent from before mail 0.8.0; start it again to '
            'give it one)')

# rc: the exit code; text: English (ours) or what R said (M.said_text); kind: 'ok', 'not' (surely not in: ours),
# 'said' (R said no), 'unsure' (it may or may not be in: do not just send it again); old: the old way was taken
Put = namedtuple('Put', 'rc text kind old')


class _No(Exception):
    """Not sent, for a reason of ours found on the way: (rc, English)."""


def unsure(R):
    return (f'It is not sure whether the letter is in: before sending it again, ask {R} to look in its mailbox (mail ls), '
            'or it may get it twice.')


def _below(fd, n, path, R, want_dir=True):
    """(an O_PATH fd, its stat) of the name n in the folder fd, not followed. FileNotFoundError when it is not there;
    _No for a link, the wrong kind, or one that cannot be looked at."""
    try:
        nfd = os.open(n, kernfd.PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        raise
    except OSError as e:
        raise _No(1, f'cannot look at {path} ({e.strerror or e}); not tried another way. Whoever runs {R} can fix its '
                     'mail door (each folder on the way must be readable and searchable)')
    st = os.fstat(nfd)
    if stat.S_ISLNK(st.st_mode) or (want_dir and not stat.S_ISDIR(st.st_mode)):
        to = os.readlink(n, dir_fd=fd) if stat.S_ISLNK(st.st_mode) else None
        os.close(nfd)
        raise _No(1, f'{path} is ' + (f'a symbolic link (to {to})' if to is not None else f'{kernfd.what(st)}, not a folder')
                     + f': below a receiver\'s root nothing is followed through a link and only a folder is gone into, so '
                     f'{R} does not look like a mail door; not sent')
    return nfd, st


def _walk(R, fds):
    """The fds of R (followed: R itself may be a link), R/agent, R/agent/mail (not followed); each kept in fds."""
    try:
        rfd = os.open(R, os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    except FileNotFoundError:
        raise _No(127, f'nothing is at {R} (no such folder): not sent')
    except NotADirectoryError:
        raise _No(1, f'{R} is not a folder (a letter goes to the root of an agent): not sent')
    except OSError as e:
        raise _No(1, f'cannot look at {R} ({e.strerror or e}): not sent')
    fds.append(rfd)
    out, fd, path = [rfd], rfd, R
    for n in ('agent', 'mail'):
        path = os.path.join(path, n)
        try:
            fd = _below(fd, n, path, R)[0]
        except FileNotFoundError:
            raise _No(1, f'{R} has no mail door ({path} is not there): it does not look like an agent; not sent')
        fds.append(fd)
        out.append(fd)
    return out


def put_to(R, raw, old_way=None):
    """mail rule 4, the sender's side: put the letter raw (bytes) into R's mail door, in this process; nothing of R's is
    run. -> Put. R/agent/mail/door not there (only that: one that cannot be looked at is not gone around): old_put
    (old_way: default OLD_WAY), else not sent."""
    old_way = OLD_WAY if old_way is None else old_way
    if not isinstance(R, str) or not R.startswith('/'):
        return Put(2, f'"{R}": a letter goes to the root of an agent (give an absolute path); not sent', 'not', False)
    R = os.path.normpath(R)
    if len(raw) > M.MAIL_MAX:
        return Put(1, f'mail put: not taken: {M.too_big_why()} (nothing sent to {R})', 'not', False)
    letter, why = M.check_letter(raw)
    if why:
        return Put(1, f'mail put: not taken: {why} (checked before sending; nothing sent to {R})', 'not', False)
    fds = []
    try:
        mfd = _walk(R, fds)[2]
        door = os.path.join(R, 'agent', 'mail', 'door')
        try:
            dfd, dst = _below(mfd, 'door', door, R)
        except FileNotFoundError:
            if not old_way:
                return Put(1, f'{R} has no mail door ({door} is not there): an agent from before mail 0.8.0; start it '
                              'again to give it one. Not sent', 'not', False)
            dfd = None
        if dfd is None:
            for fd in fds:
                os.close(fd)
            fds = []
            return old_put(R, raw)
        fds.append(dfd)
        try:
            sfd, sst = _below(dfd, 'spool', os.path.join(door, 'spool'), R)
        except FileNotFoundError:
            raise _No(1, f'{door} has no spool folder: {R} does not look like a mail door; not sent')
        os.close(sfd)
        if dst.st_uid != os.geteuid() or sst.st_uid != os.geteuid():      # not to write a folder of another user
            raise _No(1, f'{door} is not this user\'s (owner uid {dst.st_uid}): {R} does not look like a mail door that '
                         'takes this sender\'s letters; not sent')
        r = _hand_sock(dfd, os.path.join(door, '.sock'), ['put'], raw, R)
        if r is not None:
            return r
        return _spool(R, dfd, os.path.join(door, 'spool'), letter, False)
    except _No as e:
        return Put(e.args[0], e.args[1], 'not', False)
    finally:
        for fd in fds:
            os.close(fd)


def old_put(R, raw):
    """The way back (OLD_WAY; mail fix b, plan section 3.2): R/agent/mail/door not there (not followed), R/agent/mail a
    real folder, R/agent/mail/.exec a link whose name is mail-exec (only its text is read; it is not run), R not shut
    in (its kernel's registry, when it can be read, has no "ns" for it). Then what mail-exec did, done here: R/agent/.sock
    (not followed) answers -> the request "mail put"; nobody there -> R/agent/mail/spool (written as put_to writes the
    door's). -> Put, old=True once R is known to be one from before the door."""
    letter, why = M.check_letter(raw) if len(raw) <= M.MAIL_MAX else (None, M.too_big_why())
    if why:
        return Put(1, f'mail put: not taken: {why} (checked before sending; nothing sent to {R})', 'not', False)
    fds = []
    try:
        rfd, afd, mfd = _walk(R, fds)
        door, mail = os.path.join(R, 'agent', 'mail', 'door'), os.path.join(R, 'agent', 'mail')
        try:
            fds.append(_below(mfd, 'door', door, R)[0])
            raise _No(1, f'{R} has a mail door now: not sent the old way (send it again)')
        except FileNotFoundError:
            pass
        try:
            st = os.lstat('.exec', dir_fd=mfd)
            to = os.readlink('.exec', dir_fd=mfd) if stat.S_ISLNK(st.st_mode) else None
        except OSError:
            to = None
        if to is None or os.path.basename(to) != 'mail-exec':
            raise _No(1, f'{R} has no mail door ({door} is not there) and is not an agent from before the door either '
                         f'({mail}/.exec is not a link to mail-exec): it does not look like an agent that takes letters; '
                         'not sent')
        reg = shut_in(R, rfd)
        if reg:
            raise _No(1, f'{R} has no mail door, but {reg} says it is shut in by a namespace (one shut in always has '
                         'one, put there by its kernel): not sent the old way. Whoever runs it can start it again')
        r = _hand_sock(afd, os.path.join(R, 'agent', '.sock'), ['mail', 'put'], raw, R)
        r = r if r is not None else _spool(R, mfd, os.path.join(mail, 'spool'), letter, True)
        return r._replace(old=True)
    except _No as e:
        return Put(e.args[0], e.args[1], 'not', False)
    finally:
        for fd in fds:
            os.close(fd)


def shut_in(R, rfd):
    """The registry.json of the kernel that says R (K/kernel/procs/<id>: as given, or where it really is) is shut in by
    a namespace ("ns" in its entry), or None (not so, or not to be read: a sender shut in itself cannot see it)."""
    for p in dict.fromkeys((R, kernfd.real(rfd))):
        procs = os.path.dirname(p)
        kdir = os.path.dirname(procs)
        if os.path.basename(procs) != 'procs' or os.path.basename(kdir) != 'kernel':
            continue
        reg = os.path.join(kdir, 'registry.json')
        try:
            fd = os.open(reg, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
            try:
                d = json.loads(os.read(fd, REG_MAX)) if stat.S_ISREG(os.fstat(fd).st_mode) else None
            finally:
                os.close(fd)
        except (OSError, ValueError, RecursionError):
            continue
        e = d.get(os.path.basename(p)) if isinstance(d, dict) else None
        if isinstance(e, dict) and e.get('ns'):
            return reg
    return None


def _hand_sock(fd, path, argv, raw, R):
    """Hand the letter to the socket named .sock in the folder fd (not followed). -> Put, or None when nobody is there
    (no socket, or it refuses: request spec rule 3) -- then the caller puts it in the spool."""
    try:
        kfd = os.open('.sock', kernfd.PATH_FLAGS, dir_fd=fd)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise _No(1, f'cannot look at {path} ({e.strerror or e}); not sent')
    try:
        st = os.fstat(kfd)
        if stat.S_ISLNK(st.st_mode):
            raise _No(1, f'{path} is a symbolic link (to {os.readlink(".sock", dir_fd=fd)}): below a receiver\'s root '
                         'nothing is followed through a link; not sent')
        if not stat.S_ISSOCK(st.st_mode):
            return None
        return hand(kfd, argv, raw, R)
    finally:
        os.close(kfd)


def hand(kfd, argv, raw, R):
    """Send argv and the letter on the socket kfd (an O_PATH fd: connected through /proc/self/fd, so no 107-byte limit);
    read R's answer: at most M.REPLY_MAX bytes, all of it within REPLY_WAIT s. -> Put, or None when it refuses."""
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM | socket.SOCK_CLOEXEC)
    try:
        c.settimeout(CONNECT_WAIT)
        try:
            c.connect(f'/proc/self/fd/{kfd}')
        except (ConnectionRefusedError, FileNotFoundError):
            return None
        except socket.timeout:
            return Put(126, f'{R} did not let the letter in within {CONNECT_WAIT} s (busy?): the letter is not in; send it '
                            'again in a little while', 'not', False)
        except OSError as e:
            return Put(126, f'cannot reach {R} ({e.strerror or e}): the letter is not in', 'not', False)
        end, got, sent = time.monotonic() + REPLY_WAIT, b'', False
        try:
            c.settimeout(REPLY_WAIT)
            c.sendall(argv_line(argv) + raw)
            c.shutdown(socket.SHUT_WR)
            sent = True
            while len(got) <= M.REPLY_MAX + 16:      # + its trailer
                c.settimeout(max(end - time.monotonic(), 0.01))
                b = c.recv(65536)
                if not b:
                    break
                got += b
            else:
                return Put(1, f'{R} answered with more than {M.REPLY_MAX} bytes (not read on). ' + unsure(R), 'unsure', False)
        except socket.timeout:
            if not sent:      # not all of it went: R takes no letter cut short
                return Put(124, f'{R} did not read the letter within {REPLY_WAIT} s (frozen or busy?): the letter is not '
                                'in; send it again later', 'not', False)
            return Put(124, f'{R} did not answer within {REPLY_WAIT} s. ' + unsure(R), 'unsure', False)
        except OSError as e:
            if not got and (not sent or e.errno in (errno.ECONNRESET, errno.EPIPE)):      # closed unread: too many at once
                return Put(126, f'{R} is busy (it closed the connection without reading the letter: too many senders at '
                                'once?): the letter is not in; send it again in a little while', 'not', False)
            if not got:
                return Put(125, f'{R} broke off the connection ({e.strerror or e}). ' + unsure(R), 'unsure', False)
    finally:
        c.close()
    body, n = split_trailer(got)
    if n is None:
        return Put(125, f'{R} cut its answer short (no exit code at its end). ' + unsure(R), 'unsure', False)
    text = body.decode('utf-8', 'replace')
    if n:
        return Put(n, M.said_text(R, text), 'said', False)
    line = text.strip('\n')
    return Put(0, '' if not line else line if line == M.not_running_text(R) else M.said_text(R, line), 'ok', False)


def _spool(R, pfd, path, letter, old):
    """R is not running: write the letter into the folder spool of the folder pfd (not followed; not made when it is not
    there). -> Put."""
    try:
        sfd = os.open('spool', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=pfd)
    except FileNotFoundError:
        return Put(1, f'{path} is not there: {R} does not look like a mail door; not sent', 'not', old)
    except OSError as e:
        return Put(1, f'{R} is not running and its spool {path} cannot be opened ({e.strerror or e}); not sent', 'not', old)
    try:
        M.spool_put(sfd, json.dumps(letter, ensure_ascii=False).encode())
    except M.SpoolFull as e:
        return Put(1, f'{R} is not running and its spool {path} is full ({e}): wait until it starts and reads them, then '
                      'send it again; not sent', 'not', old)
    except OSError as e:
        return Put(1, f'{R} is not running and the letter cannot be put in its spool {path} ({e.strerror or e}); not '
                      'sent', 'not', old)
    finally:
        os.close(sfd)
    return Put(0, M.not_running_text(R), 'ok', old)
