# kernmailguard.py: the parts of a shut-in proc's instance its mail senders run or write, made by the kernel before each start.
# Senders, outside, run R/agent/mail/.exec and the door's .exec (aos-spec/agent/mail): a proc shut in could put its own
# program there for them to run. So the kernel writes them fresh, outside, and kernns.py binds them over themselves
# inside: a mountpoint cannot be renamed or deleted, and agent/mail is read only. Done for every proc shut in, agent or
# not (one that is not could make an agent/mail/door/.exec of its own). Nothing in the instance is followed (kernfd.py).
import os, stat

import kernfd
from nslist import NsError

HERE = os.path.dirname(os.path.realpath(__file__))
# (parts, kind), a folder before what is in it; X/agent stays writable (its save.json, status ...) but cannot be renamed
# away; agent/mail is read only (no .exec, no door of its own making there).
MAIL_GUARD = ((('agent',), 'rw'), (('agent', 'mail'), 'ro'), (('agent', 'mail', 'spool'), 'rw'),
              (('agent', 'mail', 'door'), 'rw'), (('agent', 'mail', 'door', 'spool'), 'rw'),
              (('agent', 'mail', 'door', '.exec'), 'ro'))
MAIL_EXEC = os.path.join(HERE, 'mail-exec')


def mail_guard(pfd, proc, below, keep):
    """Before a shut-in proc starts (any proc, an agent or not: one that is not could make an agent/mail/door/.exec of
    its own for a sender to run): X/agent/mail/{spool, door/spool} made if missing, door/.exec written fresh (this
    kernel's mail door: maildoor.packed()), agent/mail/.exec made the link to this kernel's mail-exec; nothing in X is
    followed through a link (below: kernfd). -> [(real path, kind, fd)] to bind over themselves (MAIL_GUARD)."""
    import maildoor
    where = 'the mail door of the proc'
    mfd = below(pfd, ['agent', 'mail'], where, True)
    for parts in (['spool'], ['door', 'spool']):
        below(mfd, parts, where, True)
    dfd = below(mfd, ['door'], where)
    tmp = f'.exec.{os.getpid()}.tmp'
    try:
        try:
            os.unlink(tmp, dir_fd=dfd)
        except FileNotFoundError:
            pass
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o755, dir_fd=dfd)
        try:
            b = maildoor.packed()
            while b:
                b = b[os.write(fd, b):]
            os.fchmod(fd, 0o755)
        finally:
            os.close(fd)
        os.rename(tmp, '.exec', src_dir_fd=dfd, dst_dir_fd=dfd)      # a file or a link there is replaced
        st = os.stat('.exec', dir_fd=mfd, follow_symlinks=False)
        if not (stat.S_ISLNK(st.st_mode) and os.readlink('.exec', dir_fd=mfd) == MAIL_EXEC):
            if stat.S_ISDIR(st.st_mode):
                raise IsADirectoryError(f'{proc}/agent/mail/.exec is a folder')
            os.unlink('.exec', dir_fd=mfd)
            raise FileNotFoundError
    except FileNotFoundError:
        os.symlink(MAIL_EXEC, '.exec', dir_fd=mfd)
    except OSError as x:
        raise NsError(f'{where}: cannot make {proc}/agent/mail/door/.exec and agent/mail/.exec ({x}); move what is '
                      'there away and start it again')
    out = []
    for parts, kind in MAIL_GUARD:
        try:
            fd = keep(kernfd.walk(pfd, list(parts), False, parts[-1] != '.exec'))
        except kernfd.LinkError as x:
            raise NsError(f'{where}: {x}')
        except OSError as x:
            raise NsError(f'{where}: {os.path.join(proc, *parts)}: {x.strerror or x} (chmod u+rwx it, or move it away '
                          'and start again)')
        out.append((kernfd.real(fd), kind, fd))
    return out

