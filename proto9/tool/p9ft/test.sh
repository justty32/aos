#!/usr/bin/env bash
# test.sh: tries p9ft on a scratch aos kernel tree (fake model only, real model CLIs off PATH): both views, reads after a proc comes and goes, calling a proc from inside its node folder, a clean unmount on SIGTERM, Ctrl-C, kill -9 and a shell sitting inside; then test-more.sh on fake folder trees and p9ft.sh.
# usage: test.sh [SCRATCH [PROTO]]   (SCRATCH default ~/.aos/scratch/p9ft-test, wiped and made again; PROTO: the agent-1207
#   prototype to use as it is -- default: a copy of it put in SCRATCH, by git archive HEAD when this folder is in a git
#   work tree, else copied from ../../experiments/agent-1207; ../../py is taken the same way for one check)
set -u
if [ ! -c /dev/fuse ] || ! command -v fusermount3 > /dev/null 2>&1; then
  echo "SKIP: p9ft needs /dev/fuse and fusermount3 (not on this machine); nothing tested"
  echo "TOTAL: 0 PASS, 0 FAIL (skipped)"; exit 0
fi
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
G0=${H0%/*}/../../experiments/agent-1207/tests/nocli.sh     # the guard, before any outside command when the prototype sits next to this pack (no dirname); again below from the copy that is used
[ ! -f "$G0" ] || { . "$G0" && nocli_path test.sh || exit 2; }
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
HERE=$(cd "${H0%/*}" && pwd)
S=${1:-$HOME/.aos/scratch/p9ft-test}
case $S in /*) ;; *) S=$PWD/$S ;; esac
grep -qF " $S/" /proc/self/mounts && { echo "error: something is still mounted under $S; unmount it first"; exit 2; }
rm -rf "$S/repo" "$S/defs" "$S/K" "$S/F" "$S/F2" "$S/home" "$S/fs.log" "$S/sm.log" "$S/sm.pid"
mkdir -p "$S/repo/proto9/experiments" "$S/defs" "$S/tmnt" "$S/home" || exit 2
if [ -n "${2:-}" ]; then
  P=$2 PY=$(cd "$2/../../py" 2> /dev/null && pwd)
else
  P=$S/repo/proto9/experiments/agent-1207 PY=$S/repo/proto9/py
  if REPO=$(git -C "$HERE" rev-parse --show-toplevel 2> /dev/null); then
    git -C "$REPO" archive HEAD proto9/experiments/agent-1207 proto9/py proto9/aos | tar -x -C "$S/repo"
  else
    cp -r "$HERE/../../experiments/agent-1207" "$S/repo/proto9/experiments/" && { [ ! -d "$HERE/../../py" ] || cp -r "$HERE/../../py" "$S/repo/proto9/"; }
  fi
fi
. "$P/tests/nocli.sh"
nocli_path test.sh || exit 2
AOSD=$(cd "$P/../../aos" 2> /dev/null && pwd) || { echo "error: no $P/../../aos (the aos command)"; exit 2; }
export PATH=$AOSD:$P:$PATH        # aos, kernel
K=$S/K M=$S/tmnt PASS=0 FAIL=0 KPID= FPID=
ROOT=$K
ok() { if eval "$2"; then PASS=$((PASS + 1)); echo "PASS: $1"; else FAIL=$((FAIL + 1)); echo "FAIL: $1"; fi; }
T() { timeout -k 2 10 "$@"; }
soon() { for _ in $(seq 25); do eval "$1" && return 0; sleep 0.1; done; return 1; }     # within the 1 s cache (and some)
mounted() { grep -qF " $M fuse.p9ft " /proc/self/mounts; }
start_fs() { "$HERE/p9ft" --root "$ROOT" "$@" "$M" >> "$S/fs.log" 2>&1 & FPID=$!
  for _ in $(seq 50); do mounted && return 0; sleep 0.1; done; return 1; }
wait_gone() { for _ in $(seq 60); do kill -0 "$FPID" 2> /dev/null || break; sleep 0.1; done
  for _ in $(seq 30); do mounted || return 0; sleep 0.1; done; return 1; }
show() { echo "\$ $*"; (eval "$*") 2>&1 | sed 's/^/    /'; }
ours() { [ -n "$1" ] && grep -q "$HERE/p9ft" "/proc/$1/cmdline" 2> /dev/null; }     # a pid we started that still runs p9ft
cleanup() { ours "$FPID" && kill -9 "$FPID"; mounted && fusermount3 -u -z "$M"
  SP=$(cat "$S/sm.pid" 2> /dev/null); ours "$SP" && kill -9 "$SP"
  grep -qF " $S/sm fuse.p9ft " /proc/self/mounts && fusermount3 -u -z "$S/sm"
  [ -n "$KPID" ] && kill "$KPID" 2> /dev/null && wait "$KPID" 2> /dev/null; }
trap cleanup EXIT

# names as in user paragraph 128: a source folder's basename is its proc id, so the defs are linked under those names
for n in department-a group-1; do ln -s "$P/defs/kernel" "$S/defs/$n"; done
for n in workman-1 lead-a helper-1; do ln -s "$P/defs/alice" "$S/defs/$n"; done      # alice carries as-kernel: agent and kernel
for n in workman-2 boss; do ln -s "$P/defs/human" "$S/defs/$n"; done                  # human does not: an agent only
kernel "$K" > /dev/null 2>&1 & KPID=$!
for _ in $(seq 50); do [ -S "$K/.sock" ] && break; sleep 0.1; done
X() { T aos req "$@" > /dev/null 2>&1; }
X "$K" kernel exec "$S/defs/department-a"; X "$K" kernel exec "$S/defs/boss"
D=$K/kernel/procs/department-a
for _ in $(seq 50); do [ -S "$D/kernel/.sock" ] && break; sleep 0.1; done
X "$D" kernel exec "$S/defs/group-1"; X "$D" kernel exec "$S/defs/lead-a"
G=$D/kernel/procs/group-1
for _ in $(seq 50); do [ -S "$G/kernel/.sock" ] && [ -S "$D/kernel/procs/lead-a/.sock" ] && break; sleep 0.1; done
X "$G" kernel exec "$S/defs/workman-1"; X "$G" kernel exec "$S/defs/workman-2"
X "$D/kernel/procs/lead-a" kernel exec "$S/defs/helper-1"
sleep 1
ok "scratch tree is up" "[ -S $G/kernel/procs/workman-1/.sock ] && [ -S $D/kernel/procs/lead-a/kernel/procs/helper-1/.sock ]"

echo "== views"
ok "mounts" start_fs
show "cd $M && ls"
show "cd $M/normals && ls"
show "cd $M/normals/department-a && ls -l"
show "cd $M/normals/department-a/group-1 && ls"
show "cd $M/agents && ls"
show "cd $M/agents/lead-a && ls -A"
ok "normals: kernel department-a holds group-1 and lead-a" "[ \"\$(ls $M/normals/department-a | tr '\n' ' ')\" = '@real @state group-1 lead-a ' ]"
ok "normals: path of paragraph 128 (department-a/group-1/workman-1)" "[ -d $M/normals/department-a/group-1/workman-1 ]"
ok "normals: an agent carrying as-kernel has its procs under it" "[ -d $M/normals/department-a/lead-a/helper-1 ]"
ok "normals: a leaf agent (no kernel/procs) has no children" "[ \"\$(ls $M/normals/boss | tr '\n' ' ')\" = '@real @state ' ]"
ok "agents: kernels that are not agents are left out, what is under them lifted" "[ \"\$(ls $M/agents | tr '\n' ' ')\" = '@real @state boss helper-1 lead-a workman-1 workman-2 ' ] || [ \"\$(ls $M/agents | tr '\n' ' ')\" = '@real @state boss lead-a workman-1 workman-2 ' ]"
ok "agents: an agent's procs stay under it" "[ -d $M/agents/lead-a/helper-1 ]"
ok "@real points to the real root" "[ \"\$(readlink $M/normals/department-a/group-1/workman-1/@real)\" = $G/kernel/procs/workman-1 ]"
ok "cd @real lands in the real root" "[ \"\$(cd -P $M/agents/workman-1/@real && pwd)\" = $G/kernel/procs/workman-1 ]"
ok "cat @state" "[ \"\$(cat $M/agents/workman-1/@state)\" = running ]"
ok "a name that is not there: ENOENT" "! ls $M/normals/nobody > /dev/null 2>&1"
ok "read-only: mkdir refused" "! mkdir $M/normals/x 2> /dev/null"
ok "read-only: a file cannot be made" "! touch $M/normals/x 2> /dev/null"

echo "== calling from inside a node folder (.sock link)"
show "cd $M/normals/department-a/group-1/workman-1 && aos req . agent say 'hello, how are you'; echo exit \$?"
ok "aos req . agent ask from inside the node" "(cd $M/normals/department-a/group-1/workman-1 && T aos req . agent ask 'hi there') | grep -q ."
ok "aos req . kernel ls from a kernel node" "[ \"\$(cd $M/normals/department-a && T aos req . kernel ls | sort | tr '\n' ' ')\" = 'group-1 lead-a ' ]"
ok "cat ./@state" "[ \"\$(cd $M/agents/boss && T cat ./@state)\" = running ]"

echo "== reads after a change (within the 1 s cache)"
X "$G" kernel exec "$P/defs/alice"
ok "a new proc shows up" "soon '[ -d $M/normals/department-a/group-1/alice ] && [ -d $M/agents/alice ]'"
X "$G" kernel kill workman-2
ok "a stopped proc stays (kernel keeps it) but its @state and .sock go" "soon '[ -d $M/normals/department-a/group-1/workman-2 ] && [ ! -e $M/normals/department-a/group-1/workman-2/@state ] && [ ! -e $M/normals/department-a/group-1/workman-2/.sock ]'"
X "$G" kernel rm --kill alice
ok "a removed proc goes" "soon '[ ! -e $M/normals/department-a/group-1/alice ] && [ ! -e $M/agents/alice ]'"
X "$G" kernel add "$D/kernel/procs/lead-a"
ok "an added proc (a link) shows up; @real is the link under procs" "soon '[ -d $M/normals/department-a/group-1/lead-a ]'"
show "ls $M/normals/department-a/group-1"
ok "same root twice under one view: shown once" "[ \$(ls $M/agents | grep -c '^lead-a') = 1 ]"
X "$G" kernel rm lead-a
ok "a node folder you stand in goes away: ls says so" "(cd $M/normals/boss && X $K kernel rm --kill boss && soon '! ls . > /dev/null 2>&1')"

echo "== unmount"
kill -TERM "$FPID"; ok "SIGTERM: unmounted, process gone" wait_gone
ok "mounts again" start_fs
fusermount3 -u "$M"; ok "fusermount3 -u from outside: the process ends by itself" wait_gone
ls1() { ls "$1" | tr '\n' ' '; }
echo "== --have / --nohave / --view lists"
ok "--have agent,kernel: only procs fitting both (one --view: the mount point is its tree)" "start_fs --have agent,kernel --view both && [ \"\$(ls1 $M)\" = '@real @state lead-a workman-1 ' ] && [ \"\$(ls1 $M/lead-a)\" = '@real @state helper-1 ' ]"
show "ls $M"
kill -TERM "$FPID"; wait_gone
ok "--nohave kernel: fitting any one is left out, what is under it lifted" "start_fs --nohave llm,kernel --view nk && [ \"\$(ls1 $M)\" = '@real @state workman-2 ' ]"
show "ls $M"
kill -TERM "$FPID"; wait_gone
ok "--have agent with NAME=kernel: both apply; comma list and a repeated --view" "start_fs --have agent --view a,k=kernel --view c && [ \"\$(ls1 $M)\" = 'a c k ' ] && [ \"\$(ls1 $M/a)\" = '@real @state lead-a workman-1 workman-2 ' ] && [ \"\$(ls1 $M/k)\" = '@real @state lead-a workman-1 ' ] && [ \"\$(ls1 $M/a/lead-a)\" = '@real @state helper-1 ' ]"
show "ls $M $M/a $M/k"
kill -TERM "$FPID"; wait_gone
ok "one --view: the mount point is the root node; aos req . kernel ls there (its .sock) answers as the kernel" "start_fs --view t && [ -L $M/.sock ] && [ -n \"\$(T aos req $K kernel ls)\" ] && [ \"\$(cd $M && T aos req . kernel ls | sort)\" = \"\$(T aos req $K kernel ls | sort)\" ]"
kill -TERM "$FPID"; wait_gone
bad() { local out; out=$("$HERE/p9ft" --root "$K" "$@" "$M"); [ $? = 2 ] && echo "    $out" && ! mounted; }
ok "--have with a bad name: 2, says which" "bad --have agent,a/b | grep -q 'bad interface name \"a/b\"'"
ok "--nohave with an empty name: 2" "bad --nohave agent, | grep -q 'bad interface name'"
ok "--view a=b=c: 2" "bad --view 'x,y=b=c' | grep -q 'bad item \"y=b=c\"'"
ok "--view x=a+b (two interfaces in one folder): 2" "bad --view 'x=a+b' | grep -q 'bad item'"
ok "--view the same name twice: 2" "bad --view a,b --view a | grep -q 'same name'"
ok "the same interface in --have and --nohave: 2" "bad --have agent --nohave kernel,agent | grep -q 'in both'"
ok "--view x=agent with --nohave agent: 2" "bad --view x=agent --nohave agent | grep -q 'would keep nothing'"
echo "== view / unview while mounted; folders named as rules"
C() { "$HERE/p9ft" --ctl "$M" "$@"; }
ok "mounts (default folders)" start_fs
(cd "$M/agents" && sleep 2 && ls1 . > "$S/inside.txt") & SH=$!
ok "view with no words lists the folders" "[ \"\$(C view | tr '\n' ' ')\" = 'normals agents=agent have: - nohave: - ' ]"
ok "view agents=kernel: the folder's rule changes at once" "C view agents=kernel > /dev/null && [ \"\$(ls1 $M/agents)\" = '@real @state department-a ' ]"
wait "$SH"; ok "a shell standing in it sees the new rule at its next ls" "[ \"\$(cat $S/inside.txt)\" = '@real @state department-a ' ]"
ok "view tmp=agent,plain: two folders added at once" "C view tmp=agent,plain > /dev/null && [ \"\$(ls1 $M)\" = 'agents normals plain tmp ' ] && [ -d $M/tmp/workman-2 ]"
ok "view agents (no =): not filtered any more" "C view agents > /dev/null && [ -d $M/agents/department-a/group-1 ]"
ok "unview tmp,plain" "C unview tmp,plain > /dev/null && [ \"\$(ls1 $M)\" = 'agents normals ' ] && [ ! -e $M/tmp ]"
ok "unview a folder that is not there: 1, says which are" "C unview nope | grep -q 'there are: normals,agents'; [ \${PIPESTATUS[0]} = 1 ]"
ok "unview the last folders: refused" "! C unview normals,agents > /dev/null && [ \"\$(ls1 $M)\" = 'agents normals ' ]"
ok "view with a bad interface: 2, nothing changed" "C view 'x=a+b' > /dev/null; [ \$? = 2 ] && [ ! -e $M/x ]"
ok "view with a bad name: 2" "C view '@x' > /dev/null; [ \$? = 2 ]"
ok "have=agent works without being declared, not listed" "[ \"\$(ls1 $M/have=agent)\" = '@real @state lead-a workman-1 workman-2 ' ] && [ \"\$(ls1 $M)\" = 'agents normals ' ]"
ok "have=agent,kernel: both" "[ \"\$(ls1 $M/have=agent,kernel)\" = '@real @state lead-a workman-1 ' ]"
ok "nohave=kernel" "[ \"\$(ls1 $M/nohave=kernel)\" = '@real @state workman-2 ' ]"
ok "'have=agent;nohave=kernel' (quoted) and have=agent,nohave=kernel give the same" "[ \"\$(ls1 '$M/have=agent;nohave=kernel')\" = '@real @state workman-2 ' ] && [ \"\$(ls1 $M/have=agent,nohave=kernel)\" = '@real @state workman-2 ' ]"
ok "cd into a rule folder, @real there" "(cd $M/have=agent,kernel/lead-a && [ -L @real ] && [ -d helper-1 ])"
ok "a bad rule name: No such file" "! ls $M/have=a+b 2> /dev/null && ! ls $M/have= 2> /dev/null && ls $M/nohave=x,have= 2>&1 | grep -q 'No such file'"
kill -TERM "$FPID"; wait_gone
ok "not mounted: view says so, 1" "C view | grep -q 'no p9ft is running'; [ \${PIPESTATUS[0]} = 1 ]"
ok "a rule folder stacks on --have" "start_fs --have kernel && [ \"\$(ls1 $M/have=agent)\" = '@real @state lead-a workman-1 ' ]"
kill -TERM "$FPID"; wait_gone
ok "mounts again (custom views)" "start_fs --view all --view kernels=kernel --view agents=agent"
show "ls $M $M/kernels"
ok "kernels=kernel keeps only kernels" "[ \"\$(ls $M/kernels | tr '\n' ' ')\" = '@real @state department-a ' ]"
kill -INT "$FPID"; ok "Ctrl-C (SIGINT): unmounted" wait_gone
ok "mounts again" start_fs
(cd "$M/normals" && sleep 3) & SH=$!
sleep 0.3; kill -TERM "$FPID"; ok "SIGTERM with a shell sitting inside: lazy unmount, process ends, $M.ctl gone" "wait_gone && [ ! -e $M.ctl ]"
wait "$SH" 2> /dev/null
ok "mounts again" start_fs
kill -9 "$FPID"; ok "kill -9: p9ft's watchdog takes the mount away" wait_gone
mounted && fusermount3 -u "$M"
ok "kernel stopped: mounts, the root still lists what the kernel keeps" "start_fs && kill $KPID && wait $KPID; KPID=; ls $M/normals | grep -q department-a"
ok "kernel stopped: no @state, no .sock at the top" "[ ! -e $M/normals/@state ] && [ ! -e $M/normals/.sock ]"
kill -TERM "$FPID"; ok "unmounted" wait_gone
ok "bad args: 2" "$HERE/p9ft --view a/b $M > /dev/null; [ \$? = 2 ]"
ok "mount point not empty: refused" "! $HERE/p9ft --root $K $S > /dev/null"
. "$HERE/test-more.sh"
ok "no Traceback, no error line in the logs" "! grep -h 'Traceback\|: error' $S/fs.log $S/sm.log"
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
