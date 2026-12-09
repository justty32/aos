#!/usr/bin/env python3
# llrun.py: run a command under Landlock (no root): llrun.py [--hide] W1[:W2...] -- cmd...; writes only in W*, --hide also denies reads outside W* and system dirs (p9-ns-probe-1209).
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
SYS_CREATE, SYS_ADD, SYS_RESTRICT = 444, 445, 446
EXECUTE, WRITE_FILE, READ_FILE, READ_DIR = 1, 2, 4, 8
REMOVE_DIR, REMOVE_FILE, MAKE_CHAR, MAKE_DIR, MAKE_REG, MAKE_SOCK, MAKE_FIFO, MAKE_BLOCK, MAKE_SYM = [1 << i for i in range(4, 13)]
REFER, TRUNCATE = 1 << 13, 1 << 14
READS = EXECUTE | READ_FILE | READ_DIR
WRITES = WRITE_FILE | REMOVE_DIR | REMOVE_FILE | MAKE_CHAR | MAKE_DIR | MAKE_REG | MAKE_SOCK | MAKE_FIFO | MAKE_BLOCK | MAKE_SYM | REFER | TRUNCATE
class Attr(ctypes.Structure):
    _fields_ = [('handled_access_fs', ctypes.c_uint64)]
class Beneath(ctypes.Structure):
    _pack_ = 1
    _fields_ = [('allowed_access', ctypes.c_uint64), ('parent_fd', ctypes.c_int32)]
def die(what):
    e = ctypes.get_errno(); sys.exit(f'llrun: {what}: {os.strerror(e)}')
def allow(rfd, path, access):
    if not os.path.isdir(path):
        access &= EXECUTE | WRITE_FILE | READ_FILE | TRUNCATE
    fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
    b = Beneath(access, fd)
    if libc.syscall(SYS_ADD, rfd, 1, ctypes.byref(b), 0) < 0:
        die(f'add {path}')
    os.close(fd)
def main():
    a = sys.argv[1:]
    hide = a[0] == '--hide'
    if hide: a = a[1:]
    dirs, cmd = a[0].split(':'), a[a.index('--') + 1:]
    handled = WRITES | (READS if hide else 0)
    attr = Attr(handled)
    rfd = libc.syscall(SYS_CREATE, ctypes.byref(attr), ctypes.sizeof(attr), 0)
    if rfd < 0: die('create')
    for d in dirs:
        allow(rfd, d, handled)
    if hide:
        for d in ('/usr', '/etc', '/bin', '/lib', '/lib64', '/proc', '/dev'):
            if os.path.exists(d): allow(rfd, d, READS & handled)
    allow(rfd, '/dev/null', (WRITE_FILE | READ_FILE) & handled)
    if libc.prctl(38, 1, 0, 0, 0) < 0: die('no_new_privs')
    if libc.syscall(SYS_RESTRICT, rfd, 0) < 0: die('restrict')
    os.execvp(cmd[0], cmd)
main()
