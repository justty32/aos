#!/usr/bin/env bash
# p-p9ft-hung.sh checks that aos-unmount and aos-mount end by themselves on a mount whose p9ft does not answer (kill -STOP), and which root aos-mount takes by default.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-hung "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
export AOS_HOME=$H
cd "$W" || exit 1
P=$H/lib/p9ft
R=$W/r
HUNG=(lazy lazy-held plain plain-held default again)
declare -A M
for c in "${HUNG[@]}" good stale; do M[$c]=$W/c-$c/mnt; done
M[default]=$W/aos/mnt          # $HOME/aos/mnt, with HOME=$W
MNTS=("${M[@]}" "$W/h1/aos/mnt" "$W/h2/aos/mnt" "$W/h3/aos/mnt")
SLEEPS=()

ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; if [ -n "$2" ] && [ -e "$2" ]; then sed 's/^/  output: /' "$2" | head -20; fi; }
mounted() { grep -qF " $1 fuse.p9ft " /proc/self/mounts; }
declare -A PIDS      # mount point -> the pids of the p9ft this test started there itself: the server and its watchdog
serve() {   # serve MNT ROOT VIEW: p9ft in the background (not through aos-mount, to know its pids); waits until mounted
  local m=$1 log=$W/serve-$((++SERVED)).log pid i
  mkdir -p "$m"
  "$P/p9ft" --root "$2" --view "$3" "$m" >"$log" 2>&1 </dev/null &
  pid=$!
  disown "$pid"      # no "Killed" line from the shell when the test ends it
  PIDS[$m]=$pid
  for ((i = 0; i < 200; i++)); do
    if grep -qs ' mounted ' "$log" && mounted "$m"; then
      PIDS[$m]="$pid $(cat "/proc/$pid/task/$pid/children" 2>/dev/null)"
      return 0
    fi
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.05
  done
  no "serve-${m#"$W/"}" "$log"
  return 1
}
# mine PID MNT: PID is still a process whose last argument is MNT, a mount point of this test
mine() {
  case "$2" in "$W/"*) ;; *) return 1 ;; esac
  [ "$(tr '\0' '\n' 2>/dev/null <"/proc/$1/cmdline" | tail -n 1)" = "$2" ]
}
left() {   # left MNT...: does a p9ft noted for one of them still run?
  local m p
  for m in "$@"; do
    for p in ${PIDS[$m]}; do mine "$p" "$m" && return 0; done
  done
  return 1
}
sig() {   # sig SIGNAL MNT...: to the noted pids only, each looked at again just before
  local s=$1 m p
  shift
  for m in "$@"; do
    for p in ${PIDS[$m]}; do
      if mine "$p" "$m"; then kill -"$s" "$p" 2>/dev/null; fi
    done
  done
}
SERVED=0
cleanup() {
  local m p
  sig CONT "${MNTS[@]}"
  sig KILL "${MNTS[@]}"
  for p in "${SLEEPS[@]}"; do      # only when it is ours still: started here, with HOME=$W
    if tr '\0' '\n' 2>/dev/null <"/proc/$p/environ" | grep -qxF -- "HOME=$W"; then kill "$p" 2>/dev/null; fi
  done
  sleep 0.2
  for m in "${MNTS[@]}"; do
    if mounted "$m"; then fusermount3 -u -z "$m" 2>/dev/null; fi
    rm -f "$m.ctl"
  done
}
trap cleanup EXIT
# start NAME CMD...: CMD in the background, at most 20 s, its output in NAME.out, its exit code in NAME.rc
start() { local n=$1; shift; rm -f "$W/$n.rc"; { timeout -k 1 20 "$@" >"$W/$n.out" 2>&1 </dev/null; echo $? >"$W/$n.rc"; } & }
ended() {   # ended NAME...: waits (at most 22 s) until each has ended; a command stuck in a mount does not end even when killed
  local i n left
  for ((i = 0; i < 440; i++)); do
    left=
    for n in "$@"; do [ -s "$W/$n.rc" ] || left=1; done
    [ -z "$left" ] && return 0
    sleep 0.05
  done
  return 1
}
rc_of() { cat "$W/$1.rc" 2>/dev/null || echo 124; }
hung_rc() { case "$(rc_of "$1")" in 124|137) return 0;; esac; return 1; }
run() { start "$@"; ended "$1"; }   # run NAME CMD...: one after another
rc_is() {   # rc_is CHECK NAME RC: the run NAME ended with RC
  if [ "$(rc_of "$2")" = "$3" ]; then ok "$1"; else no "$1" "$W/$2.out"; echo "  rc $(rc_of "$2"), want $3"; fi
}

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi
mkdir -p "$R/kernel/procs/a" "$W/aos"
for c in "${HUNG[@]}" good stale; do mkdir -p "$(dirname "${M[$c]}")"; done

# the normal cases
run mount-good "$P/aos-mount" "$R" "${M[good]}"
rc_is good-mount mount-good 0
run unmount-good "$P/aos-unmount" "${M[good]}"
rc_is good-unmount unmount-good 0
if ! mounted "${M[good]}" && [ ! -e "${M[good]}.ctl" ]; then ok good-gone-ctl-gone; else no good-gone-ctl-gone; fi

serve "${M[stale]}" "$R" normal
sig STOP "${M[stale]}"     # stopped first: the watchdog cannot take the mount away
sig KILL "${M[stale]}"
sleep 0.3
if mounted "${M[stale]}"; then ok stale-made; else no stale-made; fi
run unmount-stale "$P/aos-unmount" "${M[stale]}"
rc_is stale-unmount unmount-stale 0
if ! mounted "${M[stale]}"; then ok stale-gone; else no stale-gone "$W/unmount-stale.out"; fi

# the default root of aos-mount
mkdir -p "$W/h1/aos/run/root/kernel" "$W/h1/aos/run/kernel" "$W/h2/aos/run/kernel" "$W/h3/aos/run"
for x in h1:root:run/root h2:only-run:run; do
  h=${x%%:*}; rest=${x#*:}; name=${rest%%:*}; root=$W/$h/aos/${rest#*:}
  run "default-$name" env HOME="$W/$h" "$P/aos-mount"
  rc_is "default-$name-mounts" "default-$name" 0
  if mounted "$W/$h/aos/mnt"; then
    run "default-$name-real" readlink "$W/$h/aos/mnt/@real"
    if [ "$(cat "$W/default-$name-real.out")" = "$root" ]; then ok "default-$name-root"; else no "default-$name-root" "$W/default-$name-real.out"; fi
    run "default-$name-down" env HOME="$W/$h" "$P/aos-unmount"
    rc_is "default-$name-unmount" "default-$name-down" 0
  else
    no "default-$name-root"
  fi
done
run default-none env HOME="$W/h3" "$P/aos-mount"
rc_is default-none-rc default-none 2
if grep -qF 'aos/run/root' "$W/default-none.out" && grep -qE 'aos/run([^/A-Za-z0-9_-]|/([^A-Za-z]|$)|$)' "$W/default-none.out"; then
  ok default-none-names-both
else
  no default-none-names-both "$W/default-none.out"
fi

# hung mounts: all at once, so a program that hangs costs its 20 s only once
for c in "${HUNG[@]}"; do serve "${M[$c]}" "$R" normal; done
for c in lazy-held plain-held; do
  (cd "${M[$c]}" && exec sleep 60) >/dev/null 2>&1 &
  SLEEPS+=($!)
done
sleep 0.3
for c in "${HUNG[@]}"; do sig STOP "${M[$c]}"; done
start lazy "$P/aos-unmount" --lazy "${M[lazy]}"
start lazy-held "$P/aos-unmount" --lazy "${M[lazy-held]}"
start plain "$P/aos-unmount" "${M[plain]}"
start plain-held "$P/aos-unmount" "${M[plain-held]}"
[ "$HOME" = "$W" ] && start default "$P/aos-unmount"
start again "$P/aos-mount" "$R" "${M[again]}"
ended "${HUNG[@]}"

for c in lazy lazy-held plain default; do
  if hung_rc "$c"; then no "$c-ends" "$W/$c.out"; else ok "$c-ends"; fi
  if mounted "${M[$c]}"; then no "$c-gone" "$W/$c.out"; else ok "$c-gone"; fi
done
rc_is plain-held-rc plain-held 1
if grep -q 'not answer' "$W/plain-held.out" && grep -qF -- '--lazy' "$W/plain-held.out"; then ok plain-held-says; else no plain-held-says "$W/plain-held.out"; fi
if mounted "${M[plain-held]}"; then ok plain-held-still-mounted; else no plain-held-still-mounted "$W/plain-held.out"; fi
rc_is again-mount-exit-1 again 1

# woken up again, the p9ft of each mount taken away ends by itself (the shell of lazy-held still sits in it)
for c in lazy lazy-held plain default; do sig CONT "${M[$c]}"; done
for ((i = 0; i < 100; i++)); do
  left "${M[lazy]}" "${M[lazy-held]}" "${M[plain]}" "${M[default]}" || break
  sleep 0.05
done
for c in lazy lazy-held plain default; do
  if ! mounted "${M[$c]}" && ! left "${M[$c]}"; then ok "$c-p9ft-ends"; else no "$c-p9ft-ends"; fi
done
finish
