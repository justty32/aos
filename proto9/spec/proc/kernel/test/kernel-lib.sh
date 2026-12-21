# kernel-lib.sh: shared helpers of the proc/kernel tests (main.sh, main-detail.sh, exec.sh): source it with `. "$AOS_SPEC/test/kernel-lib.sh"`; X is the kernel $AOS_OBJ.
# Makes a temp folder T, and children that are shell scripts running fakeep.py (the fake endpoint of base/req/test: it answers every request with the reply file, here `x 7`, so exit 7).
# kc ARGS: runs `X kernel ARGS` and sets OUT and RC; fails when stderr was not empty. child NAME: a target folder T/NAME. Cleanup: every id in $kids is `rm --kill`ed, pids killed, T removed.
exec </dev/null
T=$(mktemp -d) || { echo "kernel-lib: mktemp failed" >&2; exit 1; }
FE=$AOS_SPEC/../../base/req/test/fakeep.py
kids=""; pids=""
k() { aos req "$AOS_OBJ" kernel "$@"; }
cleanup() {
  for i in $kids; do { [ -e "$AOS_OBJ/kernel/procs/$i" ] || [ -L "$AOS_OBJ/kernel/procs/$i" ]; } && k rm --kill "$i" >/dev/null 2>&1; done
  for p in $pids; do kill "$p" 2>/dev/null; done
  rm -rf "$T"
}
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "$(basename "$0"): $1" >&2; exit 1; }
k ls >/dev/null 2>&1 || fail "probe: kernel ls does not exit 0"
[ -f "$FE" ] || fail "fakeep.py not found at $FE"
printf 'x 7\n' > "$T/reply7"; printf 'x 0\n' > "$T/reply0"
# kc ARGS...: OUT is stdout, RC the exit code; a word of the kernel that prints to stderr is a fault
kc() {
  OUT=$(k "$@" 2>"$T/err"); RC=$?
  case $1 in exec|add) [ $RC -ne 0 ] || kids="$kids $(printf '%s\n' "$OUT" | tail -n 1)" ;; esac
  [ ! -s "$T/err" ] || fail "kernel $*: printed to stderr: $(head -c 200 "$T/err")"
}
# want GOT EXPECTED WHAT
want() { [ "$1" = "$2" ] || fail "$3: got '$1', expected '$2'"; }
# ok WHAT: the last kc exited 0 with empty stdout; no WHAT: it exited non-zero with a reason on stdout
ok() { [ $RC -eq 0 ] && [ -z "$OUT" ] || fail "$1: exit $RC, stdout '$OUT' (want 0 and empty)"; }
no() { [ $RC -ne 0 ] && [ -n "$OUT" ] || fail "$1: exit $RC, stdout '$OUT' (want non-zero and a reason)"; }
# child NAME: T/NAME/.exec records its env in T/env-<id> and serves requests with fakeep at the relative .sock (reply `x 7`; a nested sock path can pass 107 bytes);
# it exits 3 at once while T/fail exists. NAME `term` waits, on TERM it takes 1 s to end and leaves T/bye; `quit` exits 3 at once; `idle` sleeps (no sock).
child() {
  mkdir -p "$T/$1"
  case $1 in
    term) cat <<SH ;;
#!/bin/sh
exec python3 -c "import signal, time, sys
def h(s, f):
    time.sleep(1); open('$T/bye', 'w').close(); sys.exit(0)
signal.signal(signal.SIGTERM, h)
while True: time.sleep(1)"
SH
    quit) printf '#!/bin/sh\nexit 3\n' ;;
    idle) printf '#!/bin/sh\nexec sleep 100\n' ;;
    *) cat <<SH ;;
#!/bin/sh
[ -e "$T/fail" ] && exit 3
id=\${AOS_PROC_SELF##*/}
{ echo "SELF=\$AOS_PROC_SELF"; echo "KERN=\$AOS_KERNEL"; echo "PWD=\$(pwd)"; echo "BUSY=\${AOS_MT_BUSY-unset}"
  echo "FOO=\${FOO-unset}"; echo "HOME=\$HOME"; echo "SEC=\${SEC-unset}"; echo "EMP=\${EMP-unset}"; } > "$T/env-\$id.tmp" && mv "$T/env-\$id.tmp" "$T/env-\$id"
cd "\$AOS_PROC_SELF" && exec python3 "$FE" unix .sock "$T/reply7" "$T/log-\$id"
SH
  esac > "$T/$1/.exec"
  chmod +x "$T/$1/.exec"
}
# up ID: wait (3 s) until X/kernel/procs/ID/.sock is a socket
up() { _n=0; while [ ! -S "$AOS_OBJ/kernel/procs/$1/.sock" ] && [ $_n -lt 60 ]; do sleep 0.05; _n=$((_n+1)); done; [ -S "$AOS_OBJ/kernel/procs/$1/.sock" ] || fail "$1: no .sock after 3 s"; }
# envfile ID: wait for T/env-ID (the child's env) and print it
envfile() { _n=0; while [ ! -f "$T/env-$1" ] && [ $_n -lt 60 ]; do sleep 0.05; _n=$((_n+1)); done; [ -f "$T/env-$1" ] || fail "$1: the child wrote no env file"; cat "$T/env-$1"; }
# status ID: the second column of ls -l (empty when not listed)
status() { k ls -l 2>/dev/null | awk -F'\t' -v i="$1" '$1==i {print $2}'; }
# fake DIR REPLYFILE LOG [MODE]: a fake endpoint (unix sock by default) at DIR/.sock or DIR/.in+.out (MODE fifo); its pid is killed at the end
fake() {
  mkdir -p "$1"; python3 "$FE" "${4:-unix}" "$([ "${4:-unix}" = fifo ] && echo "$1" || echo "$1/.sock")" "$2" "$3" & pids="$pids $!"
  _n=0; while [ ! -e "$1/.sock" ] && [ ! -e "$1/.out" ] && [ $_n -lt 60 ]; do sleep 0.05; _n=$((_n+1)); done
}
rr() { [ "$(cd "$1" 2>/dev/null && pwd -P)" = "$(cd "$2" 2>/dev/null && pwd -P)" ]; }
