#!/usr/bin/env bash
# p-p9ft-meta.sh checks that broken registrations (meta.json too deep, too big, a lone surrogate) and a non-UTF-8 proc name do not break p9ft.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-meta "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
export AOS_HOME=$H  # --view agent looks in this install's spec/
cd "$W" || exit 1
P=$H/lib/p9ft
M=$W/mnt; V=$W/agents; MB=$W/big; VB=$W/big-agents
MNTS=("$M" "$V" "$MB" "$VB")
X=$'x\xff'

ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; if [ -e "$W/.out" ]; then sed 's/^/  output: /' "$W/.out" | head -12; fi; }
mounted() { grep -qF " $1 fuse.p9ft " /proc/self/mounts; }
cleanup() {   # no signals: a p9ft ends when its mount is gone
  local m
  for m in "${MNTS[@]}"; do
    if mounted "$m"; then fusermount3 -u -z "$m" 2>/dev/null; fi
    rm -f "$m.ctl"
  done
}
trap cleanup EXIT
run() { timeout -k 1 10 "$@" >"$W/.out" 2>&1 </dev/null; rc=$?; }      # output in .out, exit code in rc
is() {   # is NAME RC OUTPUT CMD...: CMD ends RC and prints exactly OUTPUT
  local name=$1 want=$2 out=$3
  shift 3
  run "$@"
  if [ "$rc" = "$want" ] && [ "$(cat "$W/.out")" = "$out" ]; then ok "$name"; else no "$name"; echo "  rc $rc, want $want"; fi
}
has() {   # has NAME RC TEXT CMD...: CMD ends RC and TEXT is in what it prints
  local name=$1 want=$2 text=$3
  shift 3
  run "$@"
  if [ "$rc" = "$want" ] && grep -aqF -- "$text" "$W/.out"; then ok "$name"; else no "$name"; echo "  rc $rc, want $want"; fi
}
reg() { mkdir -p "$1"; printf '%s\n' "$2" >"$1/meta.json"; }

K=$W/r/kernel/procs
reg "$K/c" '{"ext": ["agent"]}'    # after bad by name: the walk at mount time reaches bad first
mkdir -p "$K/bad/agent"
python3 -I -B -c 'import sys; open(sys.argv[1], "w").write("[" * 200000)' "$K/bad/meta.json"
reg "$K/sur" '{"ext":["\ud800","agent"],"ext-original":[]}'
reg "$K/$X" '{"ext": ["agent"]}'
echo running >"$K/$X/state"
B=$W/rb/kernel/procs
reg "$B/a" '{"ext": ["agent"]}'
mkdir -p "$B/huge"
python3 -I -B -c 'import sys; open(sys.argv[1], "w").write("{\"ext\": [\"agent\"]}".ljust(3000000))' "$B/huge/meta.json"

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi

is mount 0 "$M" "$P/aos-mount" "$W/r" "$M"
is top-ls 0 "$(printf '%s\n' @real bad c sur "$X")" env LC_ALL=C ls -N "$M"
is deep-ls 0 @real env LC_ALL=C ls "$M/bad"
is deep-have-view 0 "$(printf '%s\n' @real bad c sur "$X")" env LC_ALL=C ls -N "$M/@-have=agent"
is surrogate-ls 0 @real env LC_ALL=C ls "$M/sur"
has surrogate-missing-name 2 'No such file' env LC_ALL=C ls "$M/sur/nothing"
is name-readlink 0 "$W/r/kernel/procs/$X" readlink "$M/$X/@real"
has name-ls-long 0 "@real -> $W/r/kernel/procs/$X" env LC_ALL=C ls -lN "$M/$X"
is name-state 0 running cat "$M/$X/@state"

is view-agent-mount 0 "$V" "$P/aos-mount" --view agent "$W/r" "$V"
is view-agent-ls 0 "$(printf '%s\n' @real bad c sur "$X")" env LC_ALL=C ls -N "$V"

# a meta.json of 3 MB is not read: huge has no agent/ folder, so it is no agent
is big-mount 0 "$MB" "$P/aos-mount" "$W/rb" "$MB"
is big-ls 0 "$(printf '%s\n' @real a huge)" env LC_ALL=C ls "$MB"
is big-node-ls 0 @real env LC_ALL=C ls "$MB/huge"
is big-view-mount 0 "$VB" "$P/aos-mount" --view agent "$W/rb" "$VB"
is big-view-ls 0 "$(printf '%s\n' @real a)" env LC_ALL=C ls "$VB"

for m in "${MNTS[@]}"; do
  if mounted "$m"; then is "unmount-${m##*/}" 0 '' "$P/aos-unmount" "$m"; fi
done
finish
