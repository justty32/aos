#!/usr/bin/env bash
# p-p9ft-sock.sh checks that p9ft's control socket <mount point>.ctl works when its path is over 107 bytes: serve and call, aos-unmount's cleanup, a real mount.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-sock "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
cd "$W" || exit 1
P=$H/lib/p9ft
D=$W/$(printf 'd%.0s' {1..60})/$(printf 'e%.0s' {1..60})
M=$D/mnt
PID=
mounted() { grep -qF " $M fuse.p9ft " /proc/self/mounts; }
running() { [ -n "$PID" ] && tr '\0' '\n' 2>/dev/null <"/proc/$PID/cmdline" | grep -qxF -- "$M"; }
cleanup() {
  if mounted; then fusermount3 -u -z "$M"; fi
  if running; then kill "$PID"; fi
}
trap cleanup EXIT

ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; }
check() {   # check NAME CMD...: CMD ends 0
  local name=$1
  shift
  if "$@" >"$W/$name.out" 2>&1; then ok "$name"; else no "$name"; sed 's/^/  output: /' "$W/$name.out"; fi
}

mkdir -p "$D" "$M" "$W/root/kernel" || exit 1
check long-path-is-long test "$(printf %s "$M.ctl" | wc -c)" -gt 107

cat >"$W/case.py" <<'P'
import errno
import importlib.util
import os
import socket
import stat
import subprocess
import sys
import threading
from importlib.machinery import SourceFileLoader

prog, case, mnt = sys.argv[1:4]
sys.path.insert(0, prog)
path = mnt + '.ctl'


class Tree:      # what a "view" request reads
    flat, have, nohave = None, [], []

    def list_views(self):
        return [('normals', None)]


def short(op):
    """op (bind, connect) on path through its folder's fd, so a long path fits."""
    fd = os.open(os.path.dirname(path) or '.', os.O_RDONLY | os.O_DIRECTORY)
    try:
        op(f'/proc/self/fd/{fd}/{os.path.basename(path)}')
    finally:
        os.close(fd)


def bound(listen, backlog=4):
    """A socket file at path, made without the code under test; listened on, or left behind."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    short(s.bind)
    if listen:
        s.listen(backlog)
        return s
    s.close()


def fill():
    """Connect without letting anyone in until the listener's queue is full -> the held connections."""
    held = []
    for _ in range(16):
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.setblocking(False)
        try:
            short(c.connect)
        except OSError as e:
            assert e.errno == errno.EAGAIN, e
            c.close()
            return held
        held.append(c)
    raise AssertionError('the queue did not fill')


def left_alone():
    """serve gives up on the listener at path and keeps its socket file."""
    import ctl
    was = os.lstat(path).st_ino
    try:
        ctl.serve(path, Tree(), print)
    except OSError as e:
        assert 'did not answer' in str(e), e
    else:
        raise AssertionError('serve took the socket of a live listener')
    assert os.lstat(path).st_ino == was


def client(want):
    r = subprocess.run([os.path.join(prog, 'p9ft'), '--ctl', mnt, 'view'], capture_output=True, text=True, timeout=20)
    assert r.returncode == 1 and want in r.stdout, (r.returncode, r.stdout, r.stderr)


if os.path.lexists(path):      # left by a case that failed
    os.unlink(path)
if case in ('serve', 'replace'):
    import ctl
    if case == 'replace':
        bound(False)
    s = ctl.serve(path, Tree(), print)
    assert stat.S_ISSOCK(os.lstat(path).st_mode) and os.lstat(path).st_mode & 0o777 == 0o600
    rc, out = ctl.call(path, ['view'])
    assert rc == 0 and out.startswith('normals\n'), (rc, out)
    try:
        ctl.serve(path, Tree(), print)
    except OSError as e:
        assert 'answers already' in str(e), e
    else:
        raise AssertionError('a second serve took a live socket')
    ctl.stop(s, path)
    assert not os.path.lexists(path)
elif case == 'full':
    s = bound(True, 0)
    held = fill()
    left_alone()
    client('it may be busy: try again')
    os.unlink(path)
elif case == 'cut':      # lets the caller in and closes without a reply
    s = bound(True)

    def hang_up():
        while True:
            c, _ = s.accept()
            c.recv(100)
            c.close()
    threading.Thread(target=hang_up, daemon=True).start()
    left_alone()
    client('it may be busy: try again')
    os.unlink(path)
elif case == 'refused':
    bound(False)
    client('no p9ft is running')
    os.unlink(path)
else:
    loader = SourceFileLoader('unmount_prog', os.path.join(prog, 'aos-unmount'))
    unmount = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(unmount)
    held = bound(case == 'keep')
    unmount.drop_ctl(mnt)
    assert os.path.lexists(path) == (case == 'keep'), 'there' if os.path.lexists(path) else 'removed'
    if held:
        held.close()
        os.unlink(path)
P
# the short one is relative, so it stays short wherever the work folder is
for case in serve replace full cut refused stale keep; do
  check "$case-short" timeout -k 1 30 python3 -I -B "$W/case.py" "$P" "$case" short
  check "$case-long" timeout -k 1 30 python3 -I -B "$W/case.py" "$P" "$case" "$M"
done
rm -f "$M.ctl" short.ctl

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi
"$P/p9ft" --root "$W/root" "$M" >"$W/p9ft.log" 2>&1 </dev/null &
PID=$!
for _ in $(seq 100); do      # the log line comes after the control socket is up (or has been given up)
  if grep -q ' mounted ' "$W/p9ft.log" || ! running; then break; fi
  sleep 0.1
done
check mount-up mounted
check mount-ctl-there test -S "$M.ctl"
check mount-view timeout -k 1 30 "$P/p9ft" --ctl "$M" view
check mount-unmount timeout -k 1 30 "$P/aos-unmount" "$M"
check mount-gone eval '! mounted'
check mount-ctl-gone eval '[ ! -e "$M.ctl" ]'
finish
