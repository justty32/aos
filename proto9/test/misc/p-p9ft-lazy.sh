#!/usr/bin/env bash
# p-p9ft-lazy.sh checks that a p9ft unmounted lazily, still held by a shell, leaves a newer mount on the same path alone, and aos-mount's guard against an older p9ft.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-lazy "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
export AOS_HOME=$H  # --view agent looks in this install's spec/
cd "$W" || exit 1
P=$H/lib/p9ft
R=$W/r; R2=$W/r2
MNTS=("$W/m-lazy" "$W/m-raw" "$W/m-root" "$W/m-term" "$W/m-kill" "$W/m-old")

ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; if [ -n "$2" ] && [ -e "$2" ]; then sed 's/^/  output: /' "$2" | head -20; fi; }
check() { local n=$1 out=$2; shift 2; if "$@"; then ok "$n"; else no "$n" "$out"; fi; }   # check NAME OUTPUT CMD...
mounted() { grep -qF " $1 fuse.p9ft " /proc/self/mounts; }
gone() { ! mounted "$1"; }
declare -A PIDS AT      # key -> the pids of a process this test started itself (a p9ft: server, watchdog), and its mount point
# mine PID MNT: PID is still a process whose last argument is MNT, a mount point of this test
mine() {
  case "$2" in "$W/"*) ;; *) return 1 ;; esac
  [ "$(tr '\0' '\n' 2>/dev/null <"/proc/$1/cmdline" | tail -n 1)" = "$2" ]
}
left() {   # left KEY: does a process noted under KEY still run?
  local p
  for p in ${PIDS[$1]}; do mine "$p" "${AT[$1]}" && return 0; done
  return 1
}
sig() {   # sig SIGNAL KEY [PID...]: to the noted pids only (or the given ones of them), each looked at again just before
  local s=$1 k=$2 p
  shift 2
  for p in ${*:-${PIDS[$k]}}; do
    if mine "$p" "${AT[$k]}"; then kill -"$s" "$p" 2>/dev/null; fi
  done
}
within() {   # within TENTHS CMD...: CMD ends 0 before that much time has passed
  local i n=$1
  shift
  for ((i = 0; i < n; i++)); do "$@" && return 0; sleep 0.1; done
  return 1
}
ended() { ! left "$1"; }
serve() {   # serve KEY MNT ROOT VIEW: p9ft in the background (not through aos-mount, to know its pids); waits until mounted
  local k=$1 m=$2 log=$W/serve-$1.log pid i
  mkdir -p "$m"
  "$P/p9ft" --root "$3" --view "$4" "$m" >"$log" 2>&1 </dev/null &
  pid=$!
  disown "$pid"      # no "Killed" line from the shell when the test ends it
  PIDS[$k]=$pid; AT[$k]=$m
  for ((i = 0; i < 100; i++)); do
    if grep -qs ' mounted ' "$log" && mounted "$m"; then
      PIDS[$k]="$pid $(cat "/proc/$pid/task/$pid/children" 2>/dev/null)"
      return 0
    fi
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.05
  done
  no "serve-$k" "$log"
  return 1
}
hold() {   # hold KEY MNT: a process with its cwd in the mount; its last argument is MNT, as mine() wants
  (cd "$2" && exec python3 -I -c 'import time; time.sleep(40)' "$2") >/dev/null 2>&1 </dev/null &
  PIDS[$1]=$!; AT[$1]=$2
  disown "$!"
  within 30 test "/proc/${PIDS[$1]}/cwd" -ef "$2"
}
leave() { sig TERM "$1"; within 30 ended "$1"; }
cleanup() {
  local m k
  for m in "${MNTS[@]}"; do
    if mounted "$m"; then fusermount3 -u -z "$m" 2>/dev/null; fi
  done
  for k in "${!PIDS[@]}"; do sig KILL "$k"; done
  sleep 0.2
  for m in "${MNTS[@]}"; do
    if mounted "$m"; then fusermount3 -u -z "$m" 2>/dev/null; fi
    rm -f "$m.ctl"
  done
}
trap cleanup EXIT
run() { local n=$1; shift; timeout -k 1 12 "$@" >"$W/$n.out" 2>&1 </dev/null; echo $? >"$W/$n.rc"; }   # run NAME CMD...
rc_is() {   # rc_is CHECK NAME RC: the run NAME ended with RC
  local rc; rc=$(cat "$W/$2.rc")
  if [ "$rc" = "$3" ]; then ok "$1"; else no "$1" "$W/$2.out"; echo "  rc $rc, want $3"; fi
}
# new_is_whole CASE MNT: the newer mount (a flat view "agent" of R2) is there, answers, and its control socket is its own
new_is_whole() {
  check "$1-new-mounted" "$W/serve-new-$1.log" mounted "$2"
  run "$1-ls" env LC_ALL=C ls "$2"
  check "$1-new-answers" "$W/$1-ls.out" grep -qx in-r2 "$W/$1-ls.out"
  check "$1-new-ctl-there" "" test -S "$2.ctl"
  run "$1-view" "$P/p9ft" --ctl "$2" view
  check "$1-new-ctl-is-its-own" "$W/$1-view.out" grep -qx 'agent=agent (the mount point itself)' "$W/$1-view.out"
}

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi
node() { mkdir -p "$1"; printf '{"ext": ["agent"]}\n' >"$1/meta.json"; }
node "$R/kernel/procs/in-r"; node "$R2/kernel/procs/in-r2"

# lazy unmount (aos-unmount --lazy, or by hand), mounted again, then the shell leaves the old mount
for c in lazy raw; do
  M=$W/m-$c
  serve "old-$c" "$M" "$R" normal || continue
  hold "sh-$c" "$M"
  if [ "$c" = lazy ]; then run "$c-off" "$P/aos-unmount" --lazy "$M"; else run "$c-off" fusermount3 -u -z "$M"; fi
  rc_is "$c-off" "$c-off" 0
  serve "new-$c" "$M" "$R2" agent=agent || continue
  leave "sh-$c"
  check "$c-old-p9ft-ends" "" within 50 ended "old-$c"
  sleep 0.3
  new_is_whole "$c" "$M"
done

# aos-mount and aos-unmount while the old p9ft (of root R) still lives: they see the new mount (of R2) only
M=$W/m-root
if serve old-root "$M" "$R" normal; then
  hold sh-root "$M"
  run root-off "$P/aos-unmount" --lazy "$M"
  rc_is root-lazy root-off 0
  check root-lazy-takes-ctl "" test ! -e "$M.ctl"
  run root-new "$P/aos-mount" "$R2" "$M"
  rc_is root-mount-again root-new 0
  run root-same "$P/aos-mount" "$R2" "$M"
  rc_is root-same-is-mounted-already root-same 0
  check root-same-says "$W/root-same.out" grep -q 'mounted already' "$W/root-same.out"
  run root-other "$P/aos-mount" "$R" "$M"
  rc_is root-other-refused root-other 1
  check root-other-names-new-root "$W/root-other.out" grep -qF "another root ($R2)" "$W/root-other.out"
  SECONDS=0
  run root-down "$P/aos-unmount" "$M"
  rc_is root-unmount-new root-down 0
  check root-unmount-quick "$W/root-down.out" test "$SECONDS" -lt 4
  check root-old-still-lives "" left old-root
  check root-new-gone "" gone "$M"
  leave sh-root
  within 50 ended old-root
fi

# SIGTERM to the old server leaves the new mount alone
M=$W/m-term
if serve old-term "$M" "$R" normal; then
  hold sh-term "$M"
  run term-off "$P/aos-unmount" --lazy "$M"
  if serve new-term "$M" "$R2" agent=agent; then
    sig TERM old-term "${PIDS[old-term]%% *}"
    check term-old-p9ft-ends "" within 60 ended old-term
    sleep 0.3
    new_is_whole term "$M"
  fi
  leave sh-term
fi

# kill -9 of a server alone: its watchdog still unmounts
M=$W/m-kill
if serve kill "$M" "$R" normal; then
  sig KILL kill "${PIDS[kill]%% *}"
  check killed-server-unmounted "" within 50 gone "$M"
  check killed-server-watchdog-ends "" within 30 ended kill
fi

# a p9ft of an older version (a stand-in: comm python3) still there for an unmounted path: aos-mount does nothing
M=$W/m-old
mkdir -p "$M" "$W/x"
printf 'import time\ntime.sleep(40)\n' >"$W/x/p9ft"
python3 "$W/x/p9ft" --root "$R" "$M" >/dev/null 2>&1 </dev/null &
PIDS[stand]=$!; AT[stand]=$M
disown "$!"
within 30 mine "${PIDS[stand]}" "$M"
run old-guard "$P/aos-mount" "$R" "$M"
rc_is older-p9ft-refused old-guard 1
check older-p9ft-says "$W/old-guard.out" grep -qF "older version (pid ${PIDS[stand]})" "$W/old-guard.out"
check older-p9ft-nothing-mounted "$W/old-guard.out" gone "$M"
check older-p9ft-not-killed "" left stand
leave stand
run old-after "$P/aos-mount" "$R" "$M"
rc_is older-p9ft-gone-mounts old-after 0
run old-down "$P/aos-unmount" "$M"
rc_is older-p9ft-gone-unmounts old-down 0
finish
