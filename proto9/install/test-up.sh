#!/bin/bash
# test-up.sh: checks how aos9-up takes AOS9_CWD (user 12-14) on a scratch aos9 root (never ~/aos9) -- not set or empty: the folder it is run in; ., ./x, .., ../x from that folder, made absolute and normal with links kept as named; foo/bar, .hidden and a folder that is not there: exit 2 before any kernel starts; aos9-down leaves nothing -- all without a model CLI.
# usage: proto9/install/test-up.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/u-<time>-XXXX/ (left in place)
# It installs a home from the proto9 it is in. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-up.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-up.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 400 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
for v in $(env | grep -o '^AOS9_[A-Za-z0-9_]*'); do unset "$v"; done
unset TMUX
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
# scratch_ok DIR: the scratch folder may be anywhere but in the live aos9 (~/aos9 itself, its run, home, home-*, persist,
# mnt or any other part of it), except inside ~/aos9/scratch/ -- checked on DIR as given and with its links resolved
scratch_ok() {
  local l9 r p
  [ -n "$1" ] && l9=$(realpath -m "$HOME/aos9") && r=$(realpath -m -- "$1") || return 1
  for p in "$1" "$r"; do
    case $p in "$HOME"/aos9/scratch/?*|"$l9"/scratch/?*) case /$p/ in */../*|*/./*) ;; *) continue;; esac;; esac
    case $p in "$HOME"/aos9|"$HOME"/aos9/*|"$l9"|"$l9"/*) return 1;; esac
  done
  return 0
}
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}
if [ "${1:-}" = --check-scratch ]; then scratch_ok "${2:-}" && { echo ok; exit 0; }; echo refused; exit 2; fi   # the guard alone (makes nothing)
scratch_ok "$SCR" || { echo "refused: the scratch folder $SCR is in the live ~/aos9 (there only ~/aos9/scratch/<a folder> is fine)"; exit 2; }
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/u-$(date +%m%d-%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-up.sh "$RUN" || exit 2
echo "scratch: $W"
mkdir -p "$RUN" "$W/tmux" "$A/conf" || exit 2
export TMUX_TMPDIR=$W/tmux
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
down() { AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
  for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null
}
trap cleanup EXIT
"$HERE/install" "$A/home-t" > "$W/install.out" 2>&1 && ln -s home-t "$A/home" || { echo "install failed: $(tail -3 "$W/install.out")"; exit 2; }

# the folders: d, d/sub, d/x, d/sub/foo/bar, d/.hidden; ln -> d/sub (a link: its name is kept, so ln/.. is W, not d)
D=$W/d
mkdir -p "$D/sub/foo/bar" "$D/x" "$D/.hidden" "$D/foo/bar" && ln -s d/sub "$W/ln" || exit 2
# upin DIR NAME [AOS9_CWD]: conf/NAME.env, then aos9-up run in DIR (cd, links kept) with AOS9_CWD set (or not, when
# only two arguments); OUT its output, rc its exit. The kernels up already are left alone, so only NAME starts. No name
# is the start of another (k01, not k1 next to k10): aos9-down looks for what is left of a kernel by its root as a substring.
upin() {
  : > "$A/conf/$2.env"
  if [ $# -ge 3 ]; then OUT=$(cd "$1" && AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$3 "$A/home/bin/aos9-up" 2>&1); rc=$?
  else OUT=$(cd "$1" && AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-up" 2>&1); rc=$?; fi
}
# ecacwd NAME: the cwd the kernel NAME has for its eca (its registry.json)
ecacwd() { python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); print(*[v.get("cwd") for v in (r.values() if isinstance(r, dict) else r)])' "$RUN/$1/kernel/registry.json" 2>/dev/null; }
# good N NAME WANT DIR [AOS9_CWD]: aos9-up -> 0, the eca's cwd and the printed (cwd ...) are WANT
good() {
  local n=$1 name=$2 want=$3; shift 3
  upin "$1" "$name" "${@:2}"
  local got; got=$(ecacwd "$name")
  [ $rc = 0 ] && [ "$got" = "$want" ] && printf '%s\n' "$OUT" | grep -q "^aos9-up: started the eca: $RUN/$name/kernel/procs/[^ ]* (cwd $want)\$" \
    && ok "$n" || no "$n" "rc=$rc cwd=$got want=$want: $(printf '%s\n' "$OUT" | grep -E 'error|eca' | head -3)"
}
# bad N NAME DIR AOS9_CWD: aos9-up -> 2 with one error line, no kernel started, no kernel root made
bad() {
  local n=$1 name=$2; shift 2
  upin "$1" "$name" "$2"
  [ $rc = 2 ] && [ "$(printf '%s\n' "$OUT" | wc -l)" = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-up: AOS9_CWD ' \
    && [ -z "$(pgrep -f -- "$W")" ] && [ ! -e "$RUN/$name" ] && [ -z "$(ls -A "$RUN")" ] \
    && ok "$n" || no "$n" "rc=$rc: $OUT $(pgrep -af -- "$W") $(ls -A "$RUN")"
  rm -f "$A/conf/$name.env"
}

echo "# 1. refused before any kernel starts: exit 2, one error line, nothing running, nothing in run/"
bad "1.1 AOS9_CWD=foo/bar (relative, not ./): refused though d/foo/bar is there" bad1 "$D" foo/bar
printf '%s\n' "$OUT" | grep -q 'must be absolute or start with ./ or ../' && ok "1.2 ... its line says absolute or ./ ../" || no "1.2 the error line" "$OUT"
bad "1.3 AOS9_CWD=.hidden (a dot name, not . or ..): refused like foo/bar" bad2 "$D" .hidden
bad "1.4 AOS9_CWD=./nope (not there): refused" bad3 "$D" ./nope
printf '%s\n' "$OUT" | grep -qxF "error: aos9-up: AOS9_CWD $D/nope is not a folder (given: ./nope)" && ok "1.5 ... its line names the absolute path and what was given" || no "1.5 the error line" "$OUT"
bad "1.6 AOS9_CWD=$W/nope (absolute, not there): refused" bad4 "$D" "$W/nope"
: > "$D/install.out"; bad "1.7 AOS9_CWD=./install.out (a file, not a folder): refused" bad6 "$D" ./install.out

echo; echo "# 2. taken from the folder aos9-up is run in, made absolute and normal"
good "2.1 not set: the folder it is run in" k01 "$D" "$D"
good "2.2 empty: the same" k02 "$D" "$D" ""
good "2.3 AOS9_CWD=. -> d" k03 "$D" "$D" .
good "2.4 AOS9_CWD=./sub -> d/sub" k04 "$D/sub" "$D" ./sub
good "2.5 AOS9_CWD=.. from d/sub -> d" k05 "$D" "$D/sub" ..
good "2.6 AOS9_CWD=../x from d/sub -> d/x" k06 "$D/x" "$D/sub" ../x
good "2.7 AOS9_CWD=./sub/./foo/../ -> d/sub (. and .. taken out, no slash at the end)" k07 "$D/sub" "$D" ./sub/./foo/../
good "2.8 absolute with . and ..: made normal too" k08 "$D/x" "$D" "$D/sub/../x/."
echo; echo "# 3. links kept as named (run in W/ln, a link to d/sub)"
good "3.1 not set, run in ln: ln (not d/sub)" k09 "$W/ln" "$W/ln"
good "3.2 AOS9_CWD=./foo from ln -> ln/foo" k10 "$W/ln/foo" "$W/ln" ./foo
good "3.3 AOS9_CWD=.. from ln -> W (by the name, not d)" k11 "$W" "$W/ln" ..
good "3.4 AOS9_CWD=$W/ln (absolute link): kept" k12 "$W/ln" "$D" "$W/ln"

echo; echo "# 4. again and down"
upin "$D" k01 ./nope; [ $rc = 2 ] && ok "4.1 a bad AOS9_CWD is refused with kernels up too" || no "4.1 refused" "rc=$rc: $OUT"
upin "$D" k01 "$W"; [ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'started the eca' && [ "$(ecacwd k01)" = "$D" ] \
  && ok "4.2 aos9-up again: all up already, no new eca, k01 keeps its cwd" || no "4.2 again" "rc=$rc: $OUT"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "4.3 aos9-down -> 0, nothing left with the scratch folder in its command line" || no "4.3 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
