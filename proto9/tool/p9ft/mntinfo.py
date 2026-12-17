# mntinfo: what the system shows of a p9ft mount (the mount table, the p9ft processes' command lines), for aos-mount and aos-unmount.
import errno
import os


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
            there = any(ln.split()[1:3] == [mnt, 'fuse.p9ft'] for ln in fh if len(ln.split()) > 2)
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
