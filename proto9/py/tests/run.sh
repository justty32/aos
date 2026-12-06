#!/bin/bash
# run.sh: start a kernel, a sleep and the alice agent from proto9/py, measure them by running the interface files of the demo, test and release modules, try ctl, kill, obey, clean up. usage: tests/run.sh > tests/out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
PY=$PWD; I=$(cd ../experiments/iface-modules-1205 && pwd)/iface
mkdir -p "$HOME/.aos/scratch/py-release-1205"
W=$(mktemp -d "$HOME/.aos/scratch/py-release-1205/run-XXXXXX") || exit 2
K=$W/K; PIDS=(); CGS=()
CG0=/sys/fs/cgroup$(sed -n 's/^0:://p' /proc/self/cgroup)
cleanup() {
  for p in "${PIDS[@]}"; do kill -9 "$p" 2>/dev/null; done
  wait 2>/dev/null
  for c in "${CGS[@]}"; do [ -d "$c" ] && { echo 1 > "$c/cgroup.kill"; sleep 0.2; rmdir "$c"; } 2>/dev/null; done
  rm -rf "$W"
}
trap cleanup EXIT
. tests/aos-home.sh "$W/home" || exit 2; IH=$AOS_HOME; unset AOS_HOME   # a scratch AOS_HOME, given only to interface files
ok=0; no=0
show() { sed "s|$CG0|CG|g; s|-$$\b|-N|g; s|$W/||g; s|$PY/||g"; }
check() {  # check <what> <wanted exit> <command...>
  local what=$1 want=$2 out e; shift 2
  out=$("$@" 2>&1); e=$?
  echo "\$ $what"
  [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
fits() { check "M/$2 $(echo "$1" | show)" "$3" env AOS_HOME="$IH" "$I/$2" "$1"; }   # fits <object> <module> <wanted exit>: run iface-modules-1205/iface/<module> (M/) on it

echo "# 0. start: a root kernel K, then K/exec sleep 60, K/exec alice (its source folder)"
./aos-kernel "$K" 2>"$W/kernel.log" & KP=$!; PIDS+=("$KP")
for i in $(seq 50); do [ -e "$K/exec" ] && break; sleep 0.1; done
"$K/exec" sleep 60 & PIDS+=("$!")
"$K/exec" "$PY/alice" 2>"$W/agent.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/procs/alice/say" ] && [ -e "$K/procs/sleep" ] && break; sleep 0.1; done
APID=$(sed -n 's/^aos_pid: //p' "$K/procs/alice/state"); SPID=$(readlink "$K/procs/sleep/.aos/proc"); SPID=${SPID#/proc/}
echo "\$ ls -A K K/procs K/procs/alice"
ls -A "$K" "$K/procs" "$K/procs/alice" | show | sed 's/^/  /'

echo; echo "# 1. demo: the four modules fit (want 0)"
fits "$K" kernel-demo 0
fits "$K/procs/sleep" proc-demo 0
fits "$K/procs/alice" proc-demo 0
fits "$PY/alice" agent-src-demo 0
fits "$K/procs/alice" agent-demo 0

echo; echo "# 2. demo: things that should not fit (want 1)"
fits "$PY/alice" agent-demo 1               # a source folder is not running
fits "$K/procs/sleep" agent-demo 1          # a plain program is no agent
fits "$K/procs/sleep" kernel-demo 1
mkdir -p "$W/Kbad/procs"; : > "$W/Kbad/exec"; chmod 644 "$W/Kbad/exec"
fits "$W/Kbad" kernel-demo 1                # exec not executable, no procs_ctl

echo; echo "# 3. demo: what the members do"
check "K/exec sh -c 'exit 3'" 3 "$K/exec" sh -c 'exit 3'
check "cat K/procs/alice/state" 0 sed 's/: [0-9][0-9]*$/: N/' "$K/procs/alice/state"
check "K/procs/alice/say hello" 0 sh -c "'$K/procs/alice/say' hello >/dev/null && echo '(an id)'"
check "K/procs/alice/ask 'use upper {\"text\": \"abc\"}'" 0 "$K/procs/alice/ask" 'use upper {"text": "abc"}'
check "K/procs/alice/ask 'use upper abc'   (args not JSON: the tool is not run, the model gets the error)" 0 "$K/procs/alice/ask" "use upper abc"
check "K/procs/alice/ask 'use upper {\"text\": 5}'   (args do not fit its inputSchema)" 0 "$K/procs/alice/ask" 'use upper {"text": 5}'
check "K/procs/alice/ask 'use nope {}'   (no such tool: 127)" 0 "$K/procs/alice/ask" "use nope {}"
check "aos-call K/procs/alice hi   (calling a running agent = ask)" 0 ./aos-call "$K/procs/alice" hi
check "K/procs/alice/ask 'LLMFAIL x'   (the model fails: no answer)" 1 "$K/procs/alice/ask" "LLMFAIL x"
check "K/procs_ctl frob" 2 "$K/procs_ctl" frob
echo "## aos-call on a folder runs only its .aos/.exec, which must be an executable file (else 126)"
mkdir -p "$W/F/.aos"; printf '#!/bin/sh\necho "entry: $(basename "$(dirname "$(dirname "$0")")") $*"\n' > "$W/F/.aos/.exec"; chmod 755 "$W/F/.aos/.exec"
check "aos-call F a b   (F/.aos/.exec, argv[0] names the folder)" 0 ./aos-call "$W/F" a b
mkdir -p "$W/Fnone"
check "aos-call Fnone   (no .aos/.exec)" 126 ./aos-call "$W/Fnone"
cp -a "$W/F" "$W/Fnox"; chmod 644 "$W/Fnox/.aos/.exec"
check "aos-call Fnox   (.aos/.exec not executable)" 126 ./aos-call "$W/Fnox"
mkdir -p "$W/Fdir/.aos/.exec/.aos"; cp -a "$W/F/.aos/.exec" "$W/Fdir/.aos/.exec/.aos/.exec"
check "aos-call Fdir   (.aos/.exec is a folder: not looked into)" 126 ./aos-call "$W/Fdir"
mkdir -p "$W/Ffile"; : > "$W/Ffile/.aos"
check "aos-call Ffile   (.aos is a file: it must be a folder)" 126 ./aos-call "$W/Ffile"
echo "## ...else its .exec (user 2026-12-06: \"A/.exec也認吧，但就只有A/.exec。\"): .aos/.exec first; the one found must be executable"
mkdir -p "$W/Fb"; printf '#!/bin/sh\necho "bare entry: $(basename "$(dirname "$0")") $*"\n' > "$W/Fb/.exec"; chmod 755 "$W/Fb/.exec"
check "aos-call Fb a b   (only Fb/.exec)" 0 ./aos-call "$W/Fb" a b
cp -a "$W/F" "$W/Fboth"; cp -a "$W/Fb/.exec" "$W/Fboth/.exec"
check "aos-call Fboth a   (both there: .aos/.exec runs)" 0 ./aos-call "$W/Fboth" a
cp -a "$W/Fb" "$W/Fbnox"; chmod 644 "$W/Fbnox/.exec"
check "aos-call Fbnox   (.exec not executable)" 126 ./aos-call "$W/Fbnox"
cp -a "$W/Fb" "$W/Fbx"; mkdir -p "$W/Fbx/.aos"; : > "$W/Fbx/.aos/.exec"
check "aos-call Fbx   (.aos/.exec there, not executable: .exec not tried)" 126 ./aos-call "$W/Fbx"
mkdir -p "$W/Fi"; cp -a "$W/Fb/.exec" "$W/Fi/.iface"
check "aos-call Fi   (only .iface: not an entry when called)" 126 ./aos-call "$W/Fi"

echo; echo "# 4. test and release: alice and K fit (want 0); a plain sleep stays proc-demo only (want 1)"
fits "$K/procs/alice" proc-test 0
fits "$K/procs/alice" agent-test 0
fits "$K/procs/alice" proc-release 0
fits "$K/procs/alice" agent-release 0
fits "$K" kernel-release 0
fits "$K" kernel-ns 0                       # DLC: K/ns, empty = procs see the kernel's own world
fits "$K/procs/alice" proc-state 0          # DLC: state has aos_name, aos_pid (content not measured)
fits "$K/procs/alice" agent-decl 0          # DLC: .aos/decl is a readable file (one JSON object)
check "K/ns is empty and read-only" 0 sh -c "[ ! -s '$K/ns' ] && [ -r '$K/ns' ] && [ ! -w '$K/ns' ]"
fits "$K/procs/sleep" proc-test 1
fits "$PY/alice" agent-test 1               # a source folder is not running
echo "## ctl: no word is required; a word it does not know = exit 2 and one line on stderr"
check "K/procs/alice/ctl frob   (a word it does not know)" 2 "$K/procs/alice/ctl" frob
check "K/procs/alice/ctl   (no word)" 2 "$K/procs/alice/ctl"
echo "## ctl stop, on a second alice: it ends after the step in hand, so its K/exec answers 0"
"$K/exec" "$PY/alice" 2>"$W/agent2.log" & A2=$!; PIDS+=("$A2")
for i in $(seq 50); do [ -e "$K/procs/alice-2/say" ] && break; sleep 0.1; done
A2PID=$(sed -n 's/^aos_pid: //p' "$K/procs/alice-2/state")
check "K/procs/alice-2/ctl stop" 0 "$K/procs/alice-2/ctl" stop
wait "$A2"; e=$?
check "wait <the K/exec of alice-2>   (its exit code)" 0 sh -c "exit $e"
check "test ! -e K/procs/alice-2" 0 test ! -e "$K/procs/alice-2"
echo "## an agent source folder whose entry is a bare .exec (-> agent): K/exec starts it the same way"
mkdir -p "$W/bare"; ln -s "$PY/agent" "$W/bare/.exec"; for m in llm prompts tools; do ln -s "$PY/alice/$m" "$W/bare/$m"; done
"$K/exec" "$W/bare" 2>"$W/agent3.log" & A3=$!; PIDS+=("$A3")
for i in $(seq 50); do [ -e "$K/procs/bare/say" ] && break; sleep 0.1; done
check "K/procs/bare/ask hi" 0 "$K/procs/bare/ask" hi
check "K/procs/bare/ctl stop" 0 "$K/procs/bare/ctl" stop
wait "$A3"; e=$?
check "wait <the K/exec of bare>   (its exit code)" 0 sh -c "exit $e"

echo; echo "# 5. kill: the cell is gone when procs_ctl answers 0"
check "K/procs_ctl kill sleep" 0 "$K/procs_ctl" kill sleep
check "test ! -e K/procs/sleep" 0 test ! -e "$K/procs/sleep"
check "K/procs_ctl kill alice" 0 "$K/procs_ctl" kill alice
check "test ! -e K/procs/alice" 0 test ! -e "$K/procs/alice"
check "K/procs_ctl kill alice   (not there = already done)" 0 "$K/procs_ctl" kill alice
check "ls -A K/procs   (empty)" 0 sh -c "[ -z \"\$(ls -A '$K/procs')\" ]"

echo; echo "# 6. obey (../spec/obey.md): add [words], K/exec --obey=..., procs_ctl kill takes it or refuses"
child() { for i in $(seq 50); do c=$(pgrep -P "$1" | head -1); [ -n "$c" ] && { echo "$c"; return; }; sleep 0.1; done; }
bg() {  # bg <command...>: run it under a subshell that outlives it (so bash prints no "Killed" line); BG = its PID
  ( "$@"; true ) 2>/dev/null & BG=$(child "$!"); PIDS+=("$BG")
}
plain() {  # plain <dir> [cgroup]: sh -c 'sleep 60 & wait' as an aos proc in <dir> (in <cgroup> if given); sets PP (sh) and PC (its sleep)
  mkdir -p "$1/.aos"
  bg sh -c '[ -z "$0" ] || echo $$ > "$0/cgroup.procs"; sleep 60 & wait' "$2"
  PP=$BG; PC=$(child "$PP"); PIDS+=("$PC"); ln -sfn "/proc/$PP" "$1/.aos/proc"
}
cell() { for i in $(seq 50); do [ -e "$1" ] && return; sleep 0.1; done; }
alive() { check "$1" "$2" kill -0 "$3"; }
gone_soon() { for i in $(seq 50); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.1; done; return 1; }
echo "## add, words"
plain "$W/P1"; check "K/procs_ctl add p1 P1   (no word = kill)" 0 "$K/procs_ctl" add p1 "$W/P1"
check "K/procs_ctl kill p1" 0 "$K/procs_ctl" kill p1
check "test ! -e K/procs/p1" 0 test ! -e "$K/procs/p1"
alive "kill -0 <the sleep p1 started>   (kill only: what it started runs on)" 0 "$PC"
plain "$W/P2"; check "K/procs_ctl add p2 P2 none" 0 "$K/procs_ctl" add p2 "$W/P2" none
check "K/procs_ctl kill p2   (refused)" 1 "$K/procs_ctl" kill p2
alive "kill -0 <p2>   (still alive)" 0 "$PP"
check "test -e K/procs/p2   (still on the roster)" 0 test -e "$K/procs/p2"
plain "$W/P3"; check "K/procs_ctl add p3 P3 stop" 0 "$K/procs_ctl" add p3 "$W/P3" stop
check "K/procs_ctl kill p3   (stop does not take kill)" 1 "$K/procs_ctl" kill p3
check "K/procs_ctl add p4 P3 kil   (unknown word)" 2 "$K/procs_ctl" add p4 "$W/P3" kil
check "K/procs_ctl add p4 P3 none kill   (none stands alone)" 2 "$K/procs_ctl" add p4 "$W/P3" none kill
check "K/procs_ctl add p4 P3 tree   (not a kernel, no cgroup given)" 1 "$K/procs_ctl" add p4 "$W/P3" tree
echo "## tree=<cgroup>: checked at add (it is in it, I can kill it, I am not in it); kill takes the whole cgroup"
CGT=$CG0/aos-obey-t-$$; CGE=$CG0/aos-obey-e-$$; CGK=$CG0/aos-obey-k-$$
if mkdir "$CGT" "$CGE" "$CGK" 2>/dev/null; then
  CGS+=("$CGT" "$CGE" "$CGK")
  plain "$W/P6" "$CGT"; P6C=$PC
  check "K/procs_ctl add p6 P6 tree=<a cgroup it is in>" 0 "$K/procs_ctl" add p6 "$W/P6" "tree=$CGT"
  check "K/procs_ctl kill p6" 0 "$K/procs_ctl" kill p6
  check "<the sleep p6 started> gone, cgroup empty" 0 sh -c "for i in \$(seq 50); do grep -q 'populated 0' '$CGT/cgroup.events' && ! kill -0 $P6C 2>/dev/null && exit 0; sleep 0.1; done; exit 1"
  plain "$W/P7"
  check "K/procs_ctl add p7 P7 tree=<a cgroup it is not in>" 1 "$K/procs_ctl" add p7 "$W/P7" "tree=$CGE"
  bg sh -c 'echo $$ > "$0/cgroup.procs"; exec ./aos-kernel "$1" 2>>"$1.log"' "$CGK" "$W/K3"; cell "$W/K3/procs_ctl"
  plain "$W/P8" "$CGK"
  check "K3/procs_ctl add p8 P8 tree=<a cgroup K3 is in too>" 1 "$W/K3/procs_ctl" add p8 "$W/P8" "tree=$CGK"
  echo 1 > "$CGK/cgroup.kill"
else
  echo "(skipped: cannot make a cgroup under $(echo "$CG0" | sed 's|/sys/fs/cgroup||') -- tree=<cgroup> not run on this machine)"
fi
echo "## tree on an added kernel: it clears its roster, then it goes; kill only: what it started runs on"
bg sh -c 'exec ./aos-kernel "$0" 2>>"$0.log"' "$W/K2"; K2P=$BG; cell "$W/K2/exec"
"$W/K2/exec" sleep 60 2>/dev/null & PIDS+=("$!"); cell "$W/K2/procs/sleep/.aos/proc"; S2=$(readlink "$W/K2/procs/sleep/.aos/proc"); S2=${S2#/proc/}
check "K/procs_ctl add k2 K2 tree   (a kernel: procs/ and procs_ctl)" 0 "$K/procs_ctl" add k2 "$W/K2" tree
check "K/procs_ctl kill k2" 0 "$K/procs_ctl" kill k2
check "ps -p <K2, the sleep K2 started>   (both gone)" 1 ps -o pid= -p "$K2P,$S2"
bg sh -c 'exec ./aos-kernel "$0" 2>>"$0.log"' "$W/K4"; cell "$W/K4/exec"
"$W/K4/exec" sleep 60 2>/dev/null & PIDS+=("$!"); cell "$W/K4/procs/sleep/.aos/proc"; S4=$(readlink "$W/K4/procs/sleep/.aos/proc"); S4=${S4#/proc/}
PIDS+=("$S4"); CGS+=("/sys/fs/cgroup$(sed -n 's/^0:://p' "/proc/$S4/cgroup")")
check "K/procs_ctl add k4 K4 kill" 0 "$K/procs_ctl" add k4 "$W/K4" kill
check "K/procs_ctl kill k4" 0 "$K/procs_ctl" kill k4
alive "kill -0 <the sleep K4 started>   (only K4 went)" 0 "$S4"
echo "## K/exec --obey=..."
"$K/exec" --obey=none sleep 60 & PIDS+=("$!"); cell "$K/procs/sleep/.aos/proc"; SN=$(readlink "$K/procs/sleep/.aos/proc"); SN=${SN#/proc/}
check "K/exec --obey=none sleep 60; K/procs_ctl kill sleep   (refused)" 1 "$K/procs_ctl" kill sleep
"$K/exec" sh -c 'sleep 60 & wait' & PIDS+=("$!"); cell "$K/procs/sh/.aos/proc"; X=$(readlink "$K/procs/sh/.aos/proc"); XC=$(child "${X#/proc/}")
check "K/exec sh -c 'sleep 60 & wait'; K/procs_ctl kill sh   (no --obey = all three)" 0 "$K/procs_ctl" kill sh
check "<the sleep sh started> gone" 0 gone_soon "$XC"
"$K/exec" --obey=kill sh -c 'sleep 60 & wait' & PIDS+=("$!"); cell "$K/procs/sh/.aos/proc"; X=$(readlink "$K/procs/sh/.aos/proc"); XC=$(child "${X#/proc/}")
check "K/exec --obey=kill sh ...; K/procs_ctl kill sh   (no tree: what it left is taken anyway)" 0 "$K/procs_ctl" kill sh
check "<the sleep sh started> gone" 0 gone_soon "$XC"
check "K/exec --obey=bogus sleep 1   (125: a kernel error, not the target's 2)" 125 "$K/exec" --obey=bogus sleep 1
check "test ! -e K/procs/sleep-2   (nothing started)" 0 test ! -e "$K/procs/sleep-2"
check "K/exec --obey=kill   (no target: a usage error)" 2 "$K/exec" --obey=kill
check "K/exec sh -c 'exit 2'   (the target's own 2 comes through)" 2 "$K/exec" sh -c 'exit 2'
check "K/exec --obey=tree=/x sleep 1   (no cgroup for its own)" 125 "$K/exec" --obey=tree=/x sleep 1

echo "## no writable cgroup (AOS_KERNEL_NO_CGROUP=1, a test switch; user 12-05 \"follow the recommendation\"): it refuses the ones it started, takes added ones as obey says"
bg sh -c 'AOS_KERNEL_NO_CGROUP=1 exec ./aos-kernel "$0" 2>>"$0.log"' "$W/KN"; KNP=$BG; cell "$W/KN/exec"
check "grep <its start line> KN.log   (says so)" 0 grep -q 'no writable cgroup v2, procs_ctl kill will refuse the procs I start' "$W/KN.log"
"$W/KN/exec" sleep 60 2>/dev/null & PIDS+=("$!"); cell "$W/KN/procs/sleep/.aos/proc"; SK=$(readlink "$W/KN/procs/sleep/.aos/proc"); SK=${SK#/proc/}; PIDS+=("$SK")
check "test <KN's sleep is in KN's own cgroup>   (no cgroup made for it)" 0 test "$(cat "/proc/$SK/cgroup")" = "$(cat "/proc/$KNP/cgroup")"
check "KN/procs_ctl kill sleep   (it started it: refused)" 1 "$W/KN/procs_ctl" kill sleep
alive "kill -0 <that sleep>   (still alive)" 0 "$SK"
plain "$W/P9"; check "KN/procs_ctl add p9 P9   (kill)" 0 "$W/KN/procs_ctl" add p9 "$W/P9"
check "KN/procs_ctl kill p9   (added: taken)" 0 "$W/KN/procs_ctl" kill p9
check "<p9> gone, cell gone" 0 sh -c "! kill -0 $PP 2>/dev/null && test ! -e '$W/KN/procs/p9'"
alive "kill -0 <the sleep p9 started>   (kill only: runs on)" 0 "$PC"
plain "$W/P10"; check "KN/procs_ctl add p10 P10 none" 0 "$W/KN/procs_ctl" add p10 "$W/P10" none
check "KN/procs_ctl kill p10   (refused by obey, not by the cgroup)" 1 "$W/KN/procs_ctl" kill p10
bg sh -c 'exec ./aos-kernel "$0" 2>>"$0.log"' "$W/K5"; K5P=$BG; cell "$W/K5/exec"
"$W/K5/exec" sleep 60 2>/dev/null & PIDS+=("$!"); cell "$W/K5/procs/sleep/.aos/proc"; S5=$(readlink "$W/K5/procs/sleep/.aos/proc"); S5=${S5#/proc/}
check "KN/procs_ctl add k5 K5 tree   (a kernel)" 0 "$W/KN/procs_ctl" add k5 "$W/K5" tree
check "KN/procs_ctl kill k5" 0 "$W/KN/procs_ctl" kill k5
check "ps -p <K5, the sleep K5 started>   (both gone)" 1 ps -o pid= -p "$K5P,$S5"
CGN=$CG0/aos-obey-n-$$
if mkdir "$CGN" 2>/dev/null; then
  CGS+=("$CGN")
  plain "$W/P11" "$CGN"; P11C=$PC
  check "KN/procs_ctl add p11 P11 tree=<a cgroup it is in>" 0 "$W/KN/procs_ctl" add p11 "$W/P11" "tree=$CGN"
  check "KN/procs_ctl kill p11" 0 "$W/KN/procs_ctl" kill p11
  check "<the sleep p11 started> gone, cgroup empty" 0 sh -c "for i in \$(seq 50); do grep -q 'populated 0' '$CGN/cgroup.events' && ! kill -0 $P11C 2>/dev/null && exit 0; sleep 0.1; done; exit 1"
else
  echo "(skipped: cannot make a cgroup under $(echo "$CG0" | sed 's|/sys/fs/cgroup||') -- tree=<cgroup> without a cgroup of the kernel's not run)"
fi
kill "$KNP"
check "SIGTERM KN; ps -p <KN, its sleep>   (it takes its own when it ends)" 1 sh -c "for i in \$(seq 50); do ps -o pid= -p $KNP,$SK >/dev/null || exit 1; sleep 0.1; done; exit 0"
echo; echo "# 7. clean up: SIGTERM the kernel (it takes its own, obey or not); kill what this test started outside it; no process left"
kill "$KP"; wait "$KP" 2>/dev/null
check "ps -p <the --obey=none sleep>   (gone with the kernel)" 1 ps -o pid= -p "$SN"
kill -9 "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null
for c in "${CGS[@]}"; do for i in $(seq 50); do rmdir "$c" 2>/dev/null && break; [ -d "$c" ] || break; sleep 0.1; done; done
check "ps -p <kernel, the exec calls, sleep, both alices, everything of section 6>   (none left)" 1 ps -o pid= -p "$(IFS=,; echo "${PIDS[*]},$SPID,$APID,$A2PID")"
check "test cgroups of section 6 removed" 0 sh -c "for c in ${CGS[*]}; do [ -d \$c ] && exit 1; done; exit 0"
PIDS=(); CGS=()
check "test ! -e K   (the kernel took its folder down)" 0 test ! -e "$K"
echo "## agent log (times replaced)"
sed 's/^agent\[[0-9]*\] [0-9.]*/agent[PID] T/' "$W/agent.log" | show | sed 's/^/  /'
echo "## agent log of alice-2"
sed 's/^agent\[[0-9]*\] [0-9.]*/agent[PID] T/' "$W/agent2.log" | show | sed 's/^/  /'

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
