#!/usr/bin/env bash
# p-p9ft-links.sh checks that links in a tree leading into any p9ft mount are left out, so that two mounts with links into each other do not hang.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-links "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
export AOS_HOME=$H  # --view agent looks in this install's spec/
cd "$W" || exit 1
P=$H/lib/p9ft
A=$W/A; B=$W/B; O=$W/O; L=$W/later; B2=$W/B2
MNTS=("$A" "$B" "$O" "$L" "$B2")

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
drop_all() {   # all at once: two p9ft waiting on each other end only when both are killed
  local m
  sig CONT "${MNTS[@]}"
  sig KILL "${MNTS[@]}"
  sleep 0.2
  for m in "${MNTS[@]}"; do
    if mounted "$m"; then fusermount3 -u -z "$m" 2>/dev/null; fi
    rm -f "$m.ctl"
  done
  PIDS=()
}
trap drop_all EXIT
# start NAME CMD...: CMD in the background under "timeout 5", its output in NAME.out, its exit code in NAME.rc
start() { local n=$1; shift; rm -f "$W/$n.rc"; { timeout -k 1 5 "$@" >"$W/$n.out" 2>&1 </dev/null; echo $? >"$W/$n.rc"; } & }
# ended NAME...: waits (at most 7 s) until each has ended; a command stuck in a mount does not even end when killed
ended() {
  local i n left
  for ((i = 0; i < 140; i++)); do
    left=
    for n in "$@"; do [ -s "$W/$n.rc" ] || left=1; done
    [ -z "$left" ] && return 0
    sleep 0.05
  done
  return 1
}
rc_of() { cat "$W/$1.rc" 2>/dev/null || echo 124; }
node() { mkdir -p "$1"; printf '{"ext": ["agent"]}\n' >"$1/meta.json"; }
# listed NAME DIR yes|no ENTRY: "ls DIR" answers, has the proc a, and has / does not have ENTRY
listed() {
  local name=$1 dir=$2 want=$3 entry=$4 has=no
  start "$name" env LC_ALL=C ls "$dir"
  if ! ended "$name" || [ "$(rc_of "$name")" != 0 ]; then no "$name" "$W/$name.out"; return; fi
  grep -qxF -- "$entry" "$W/$name.out" && has=yes
  if grep -qxF a "$W/$name.out" && [ "$has" = "$want" ]; then ok "$name"; else no "$name" "$W/$name.out"; fi
}

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi

# two mounts of one tree, links into both
R=$W/r1/kernel/procs
node "$R/a"; node "$R/a/kernel/procs/b"; node "$R/c"; mkdir -p "$R/c/kernel/procs"
serve "$A" "$W/r1" normal && serve "$B" "$W/r1" agent=agent
ln -s "$A/a" "$R/to-A"; ln -s "$B/a" "$R/to-B"
ln -s "$B/c" "$R/a/kernel/procs/deep-B"; ln -s "$A/c" "$R/c/kernel/procs/deep-A"
sleep 1.3
hung=
for i in $(seq 12); do
  start "round-A" ls "$A" "$A/a" "$A/c"
  start "round-B" ls "$B" "$B/a" "$B/c"
  if ! ended round-A round-B || [ "$(rc_of round-A)$(rc_of round-B)" != 00 ]; then hung=$i; break; fi
  sleep 0.1
done
if [ -z "$hung" ]; then ok pair-rounds; else no pair-rounds; echo "  round $hung: rc A $(rc_of round-A), B $(rc_of round-B)"; fi
start pair-A env LC_ALL=C ls "$A" "$A/a" "$A/c"
start pair-B env LC_ALL=C ls "$B" "$B/a" "$B/c"
ended pair-A pair-B
for x in A B; do
  M=$W/$x
  want=$(printf '%s\n' "$M:" @real a c '' "$M/a:" @real b '' "$M/c:" @real)
  if [ "$(rc_of pair-$x)" = 0 ]; then ok "pair-$x-answers"; else no "pair-$x-answers" "$W/pair-$x.out"; echo "  rc $(rc_of pair-$x)"; fi
  if [ "$(cat "$W/pair-$x.out")" = "$want" ]; then ok "pair-$x-links-not-listed"; else no "pair-$x-links-not-listed" "$W/pair-$x.out"; fi
done
drop_all

# links one way: into another mount of the same tree, of another tree, of one made later; into a plain folder
R=$W/r2/kernel/procs
node "$R/a"; node "$W/r3/kernel/procs/o"; node "$W/plain/p"; mkdir -p "$L"
if serve "$A" "$W/r2" normal && serve "$B" "$W/r2" normal && serve "$O" "$W/r3" normal; then
  ln -s "$B/a" "$R/to-twin"; ln -s "$O/o" "$R/to-other"; ln -s "$W/plain/p" "$R/outside"; ln -s "$L" "$R/later"
  sleep 1.3
  listed one-way-same-tree "$A" no to-twin
  listed one-way-other-root "$A" no to-other
  listed plain-folder-listed "$A" yes outside
  listed later-before-its-mount "$A" yes later
  if serve "$L" "$W/r3" normal; then
    sleep 2
    listed later-mount-noticed "$A" no later
  fi
fi
drop_all

# a root given through another mount's @real
R=$W/r5/kernel/procs
node "$R/w"; node "$R/w/kernel/procs/in"
if serve "$A" "$W/r5" normal; then
  serve "$B2" "$A/w/@real" normal
  start through env LC_ALL=C ls "$B2"
  if ended through && [ "$(rc_of through)" = 0 ] && [ "$(cat "$W/through.out")" = "$(printf '@real\nin')" ]; then
    ok root-through-another-mount
  else
    no root-through-another-mount "$W/through.out"
  fi
fi
finish
