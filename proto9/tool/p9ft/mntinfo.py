# mntinfo: what p9ft's programs share about a p9ft mount (the mount table, its p9ft processes, reaching its control socket): aos-mount, aos-unmount, ctl.
import errno
import os


def unescape(s):
    """A path as the mount table writes it (\\040 for a space, ...) -> the path."""
    out, i = '', 0
    while i < len(s):
        if s[i] == '\\' and i + 3 < len(s) and s[i + 1:i + 4].isdigit():
            out += chr(int(s[i + 1:i + 4], 8))
            i += 4
        else:
            out += s[i]
            i += 1
    return out


def unix_addr(path, op):
    """op(addr) for a unix socket path (bind or connect); over 107 bytes goes through /proc/self/fd/<the folder's fd>/<name>."""
    # same as unix_addr in proto9/lib/base/req/aos_sock.py, copied: p9ft imports only its own folder, aos-unmount needs no install
    while True:
        try:
            if len(os.fsencode(path)) < 100:
                return op(path)
            fd = os.open(os.path.dirname(path) or '.', os.O_RDONLY | os.O_DIRECTORY)
            try:
                return op(f'/proc/self/fd/{fd}/{os.path.basename(path)}')
            finally:
                os.close(fd)
        except InterruptedError:
            continue


def p9ft_pids(mnt):
    """[(pid, argv)] of the p9ft processes serving mnt (the server and its watchdog share one command line)."""
    out = []
    for n in (x for x in os.listdir('/proc') if x.isdigit()):
        try:
            with open(f'/proc/{n}/cmdline', 'rb') as fh:
                a = [w.decode('utf-8', 'replace') for w in fh.read().split(b'\0')[:-1]]
        except OSError:
            continue
        if len(a) > 2 and os.path.basename(a[1]) == 'p9ft' and a[-1] == mnt:
            out.append((int(n), a))
    return sorted(out)


def mounted(mnt):
    """-> None (no p9ft mount on mnt), ('stale', None), or ('up', the root it serves, or None when not found)."""
    try:
        with open('/proc/self/mounts', encoding='utf-8', errors='replace') as fh:
            there = any([unescape(w[1]), w[2]] == [mnt, 'fuse.p9ft']
                        for w in (ln.split() for ln in fh) if len(w) > 2)
    except OSError:
        there = False
    if not there:
        return None
    try:
        os.stat(mnt)
    except OSError as e:
        if e.errno == errno.ENOTCONN:
            return ('stale', None)
    for _, a in p9ft_pids(mnt):
        if '--root' in a[:-1]:
            return ('up', os.path.realpath(a[a.index('--root') + 1]))
    try:                                   # not started by us (or its command line is not readable): ask the mount
        return ('up', os.path.realpath(os.readlink(os.path.join(mnt, '@real'))))
    except OSError:
        return ('up', None)
