#!/usr/bin/env bash
# p-box-claim.sh checks that a proc shut in cannot make the kernel believe another proc is still alive by starting a process with that proc's root in its env.
# Boots a kernel of its own at <work>/r; a liar's own instance holds "up" once it started its sleeps. Needs bwrap; only pids found by this run's tag are killed.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init box-claim "$1" "$2"
if ! command -v bwrap >/dev/null; then
  echo "NOTE box-claim skipped: no bwrap (no PASS counted)"
  finish; exit
fi
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'box-claim: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r
V=$R/kernel/procs/victim
D=$R/kernel/procs/doomed
TAG=pbox-$$-$RANDOM$RANDOM
PIDS=()      # "pid tag" of each sleep this run found

has_env() {   # has_env PID NAME=VALUE: the process was started with it
  tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "$2"
}
alive() {   # alive PID: there and not a zombie
  local line
  line=$(cat "/proc/$1/stat" 2>/dev/null) || return 1
  line=${line##*) }
  [[ ${line%% *} != Z ]]
}
find_sleep() {   # find_sleep TAG: sets FOUND to the pid of the "sleep" whose env has PBOX_TAG=TAG
  local d
  FOUND=
  for d in /proc/[0-9]*; do
    [[ $(cat "$d/comm" 2>/dev/null) = sleep ]] || continue
    if has_env "${d##*/}" "PBOX_TAG=$1"; then FOUND=${d##*/}; PIDS+=("$FOUND $1"); return 0; fi
  done
  return 1
}
cleanup() {
  local row
  for row in "${PIDS[@]}"; do
    if has_env "${row%% *}" "PBOX_TAG=${row#* }"; then kill -9 "${row%% *}" 2>/dev/null; fi
  done
  aos-shutdown "$R" >/dev/null 2>&1
}
trap cleanup EXIT

ok() {   # ok NAME MATCHED GOT (MATCHED is the exit code of the condition)
  if [ "$2" -eq 0 ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'got: %s\n' "$3" | sed 's/^/  | /'; fi
}
bad_setup() {   # bad_setup NAME [DETAIL]
  ok "$1" 1 "${2:-}"
  finish
  exit 1
}
wait_for() {
  local end=$((SECONDS + 10))
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}
k() {   # k WORD...: a call on the kernel; sets out and rc
  out=$(timeout 35 aos req "$R" kernel "$@" 2>&1); rc=$?
}
must() { k "$@"; [ "$rc" = 0 ] || bad_setup "setup-$1" "$*: rc=$rc: $out"; }

# a plain proc; with a file "orphan" in its instance it also leaves a sleep in a session of its own behind
cat >"$W/victim.sh" <<SH
#!/usr/bin/env bash
if [ -e "\$AOS_PROC_SELF/orphan" ]; then PBOX_TAG=$TAG.orphan setsid sleep 300 & fi
exec sleep 300
SH
# liar.sh MODE TAG ROOT...: a sleep that says it is at each ROOT (MODE nested: in a user and mount namespace of its own),
# one that says nothing (TAG.base, in the box itself), then "up"; it stays as a sleep.
# MODE chroot, graft (one ROOT): it becomes that sleep itself, its root moved, so nobody else in the box can tell whose box it is.
# chroot: to its own instance, a mount, so its mount table still starts at "/"; graft: to the root of a namespace below, so its root reads "/"
cat >"$W/liar.sh" <<'SH'
#!/usr/bin/env bash
mode=$1 tag=$2; shift 2
run=()
P=$AOS_PROC_SELF
if [ "$mode" = chroot ] || [ "$mode" = graft ]; then
  export PBOX_TAG=$tag.1 AOS_PROC_SELF=$1 AOS_KERNEL=$1
  s=$(command -v sleep)
  for f in "$s" $(ldd "$s" | grep -oE '/[^ ]+\.so[^ )]*'); do mkdir -p "$P${f%/*}" && cp "$f" "$P$f"; done
  if ! unshare -Ur -m true || ! unshare -Ur chroot "$P" "$s" 0; then touch "$P/nounshare" "$P/up"; exec sleep 300; fi 2>/dev/null
  touch "$P/up"
  [ "$mode" = graft ] || exec unshare -Ur chroot "$P" "$s" 300
  exec unshare -Ur bash -c 'PBOX_TAG=$1.base unshare -m sleep 300 & p=$!
    until [ "$(cat /proc/$p/comm)" = sleep ]; do sleep 0.05; done
    exec chroot "/proc/$p/root" sleep 300' graft "$tag"
fi
if [ "$mode" = nested ]; then
  if unshare -Ur -m true 2>/dev/null; then run=(unshare -Ur -m); else touch "$AOS_PROC_SELF/nounshare"; fi
fi
i=0
for root in "$@"; do
  i=$((i+1))
  PBOX_TAG=$tag.$i AOS_PROC_SELF=$root AOS_KERNEL=$root "${run[@]}" sleep 300 &
done
PBOX_TAG=$tag.base sleep 300 &
touch "$AOS_PROC_SELF/up"
exec sleep 300
SH
chmod +x "$W/victim.sh" "$W/liar.sh" || bad_setup targets
echo '{"fs":{"rest":"open"}}' >"$W/open.json"
echo '{"fs":{"rest":"hidden","ro":["sys"]},"ps":"own"}' >"$W/hidden.json"

liar() {   # liar NAME LIST MODE ROOT...: start it and find its sleeps; sets LIE to the pid of the one for the first ROOT
  local n=$1 list=$2 mode=$3 i=0 root; shift 3
  must exec --name "$n" --log log.txt --ns "$list" -- "$W/liar.sh" "$mode" "$TAG.$n" "$@"
  wait_for test -e "$R/kernel/procs/$n/up" || bad_setup "$n-up" "$(cat "$R/kernel/procs/$n/log.txt" 2>&1)"
  for root in "$@"; do
    i=$((i+1))
    wait_for find_sleep "$TAG.$n.$i" || bad_setup "$n-sleep-$i" "$(cat "$R/kernel/procs/$n/log.txt" 2>&1)"
    has_env "$FOUND" "AOS_PROC_SELF=$root" || bad_setup "$n-sleep-$i-env" "pid $FOUND"
    [ "$i" = 1 ] && LIE=$FOUND
  done
}
there_and_back() {   # there_and_back NAME: the stopped victim is renamed and renamed back, while pid LIE lives
  local o1 r1
  k rename victim victim2; o1=$out r1=$rc
  k rename victim2 victim
  [[ $r1 = 0 && $rc = 0 && -d $V ]] && alive "$LIE"
  ok "$1" "$?" "rename rc=$r1: $o1; back rc=$rc: $out; lying pid $LIE"
}

if ! out=$(aos-boot "$R" 2>&1); then bad_setup boot "$out"; fi
for n in victim doomed; do
  must exec --name "$n" "$W/victim.sh"
  must kill "$n"
done

# 1, 3, 6: a box with no pid namespace
liar liar "$W/open.json" plain "$V" "$D"
there_and_back rename-passes-beside-a-liar

k rm --kill doomed
[[ $rc = 0 && ! -e $D ]] && alive "$LIE"
ok rm-kill-passes-beside-a-liar "$?" "rc=$rc: $out"

got=$(python3 -I -B -c '
import sys
sys.path.insert(0, sys.argv[1] + "/lib/base")
import aos_path, aos_boxof, kernold
liar, victim, pid = sys.argv[2], sys.argv[3], int(sys.argv[4])
said = dict(kernold.procs_under(liar)).get(pid, "")
there = kernold.procs_under(victim)
box = aos_boxof.boxed_in(pid)      # whose share a letter from it counts in, too
print(f"under the liar: {said!r}; under the victim: {there}; its box: {box!r}")
sys.exit(not (said.startswith("the box of ") and not there and box == liar))
' "$H" "$(realpath "$R")/kernel/procs/liar" "$V" "$LIE" 2>&1)
ok the-box-says-whose-it-is "$?" "lying pid $LIE; $got"
must kill liar

# 2: a box with a /proc and pids of its own
liar liar2 "$W/hidden.json" plain "$V"
there_and_back rename-passes-beside-a-liar-with-own-pids
must kill liar2

# 4: the lying process is in namespaces of its own inside the box
liar liar4 "$W/open.json" nested "$V"
if [ -e "$R/kernel/procs/liar4/nounshare" ]; then
  ok "rename-passes-beside-a-nested-liar (skipped: no unshare in the box)" 0
else
  nested=$LIE
  wait_for find_sleep "$TAG.liar4.base" || bad_setup liar4-base
  [ "$(readlink "/proc/$nested/ns/mnt")" != "$(readlink "/proc/$FOUND/ns/mnt")" ] || bad_setup liar4-not-nested "pids $nested $FOUND"
  there_and_back rename-passes-beside-a-nested-liar
fi
must kill liar4

# 8, 9: the lying process moved its own root and is the only one in the mount namespace of its box. It is no witness: whose box
# it is nobody can say ("?"). Were it one, it would name nobody, and its word would count like that of a process in no box
for mode in chroot graft; do
  liar "$mode" "$W/open.json" "$mode" "$V"
  if [ -e "$R/kernel/procs/$mode/nounshare" ]; then
    ok "rename-passes-beside-a-$mode-liar (skipped: no unshare in the box)" 0
  else
    lie=$LIE root=$(readlink "/proc/$LIE/root")
    case $mode in
      chroot) [ "$root" = "$(realpath "$R")/kernel/procs/chroot" ] ;;
      graft) [ "$root" = / ] && [ ! -s "/proc/$lie/mountinfo" ] && wait_for find_sleep "$TAG.graft.base" ;;
    esac || bad_setup "$mode-root" "pid $lie root=$root"
    there_and_back "rename-passes-beside-a-$mode-liar"
    got=$(python3 -I -B -c '
import sys
sys.path.insert(0, sys.argv[1] + "/lib/base")
import aos_boxof, kernold
there, box = kernold.procs_under(sys.argv[2]), aos_boxof.boxed_in(int(sys.argv[3]))
print(f"under the victim: {there}; its box: {box!r}")
sys.exit(bool(there) or box != "?")
' "$H" "$V" "$lie" 2>&1)
    ok "a-$mode-liar-is-no-witness" "$?" "lying pid $lie; $got"
  fi
  must kill "$mode"
done

# 5 (control): the victim's own orphan, in no box, still counts
touch "$V/orphan" || bad_setup orphan-mark
must start victim
wait_for find_sleep "$TAG.orphan" || bad_setup orphan-sleep
ORPHAN=$FOUND
must kill victim
alive "$ORPHAN" && has_env "$ORPHAN" "AOS_PROC_SELF=$V" || bad_setup orphan-left "pid $ORPHAN"
k rename victim victim2
[[ $rc != 0 && $out = *'still alive'* && $out = *"pid $ORPHAN "* && -d $V ]]
ok own-orphan-still-refuses-rename "$?" "orphan pid $ORPHAN; rc=$rc: $out"
if has_env "$ORPHAN" "PBOX_TAG=$TAG.orphan"; then kill -9 "$ORPHAN" 2>/dev/null; fi

# 7
out=$(aos-shutdown "$R" 2>&1); rc=$?
ok shutdown-leaves-nothing "$rc" "rc=$rc: $out"
finish
