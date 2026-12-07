#!/bin/bash
# run.sh: measure built and real objects with proto9/py/iface-check against the folder-written interfaces in iface/ and the matching interface files of iface-modules-1205, then show that an interface folder's executables get run (and --run=no). usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; EX=$(cd .. && pwd); PY=$(cd ../../py && pwd)
FI=$EX/iface-modules-1205/iface            # the shipped interface files (rule 1, #! schema-check)
KF=$EX/kernel-first-1204
CHECK=$PY/iface-check
SCR=$HOME/.aos/scratch/v01-dirdemo-1206; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-XXXXXX") || exit 2
PIDS=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"
}
trap cleanup EXIT
. "$PY/tests/aos-home.sh" "$W/home" || exit 2   # a scratch AOS_HOME: the #! lines find schema-check there
O=$W/obj; mkdir -p "$O"
ok=0; bad=0; LAST=; MIS=()

short() { sed "s|$W/||g; s|$ME/||g; s|$EX/||g; s|$PY/|py/|g"; }

t() {  # t <wanted exit> [iface-check flags...] <A> <target>: one measurement, prints ok or FAIL
  local want=$1; shift
  local n=$# a=${@: -2:1} o=${@: -1} out e
  out=$("$CHECK" "${@:1:n-2}" "$a" "$o" 2>&1); e=$?; LAST=$e
  echo "\$ iface-check ${*:1:n-2} $a $o" | sed 's/  */ /g' | short
  [ -n "$out" ] && printf '%s\n' "$out" | short | sed 's/^/    /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e ok"; else bad=$((bad+1)); echo "  -> $e FAIL (want $want)"; fi
}

pair() {  # pair <target> <name> <want, folder iface/NAME> [<want, file iface-modules-1205/iface/NAME>]: both, then compare
  local o=$1 n=$2 wd=$3 wf=${4:-$3} d f
  t "$wd" "$ME/iface/$n" "$o"; d=$LAST
  t "$wf" "$FI/$n" "$o"; f=$LAST
  [ "$d" = "$f" ] || MIS+=("$(echo "$o" | short) against $n: folder $d, file $f")
}

side() {  # side <target> <folder iface> <file iface> <want folder> <want file>: same as pair, two different names
  local o=$1 d f
  t "$4" "$ME/iface/$2" "$o"; d=$LAST
  t "$5" "$FI/$3" "$o"; f=$LAST
  [ "$d" = "$f" ] || MIS+=("$(echo "$o" | short) against $2 / $3: folder $d, file $f")
}

# ---- built objects (the same ones as iface-modules-1205/run.sh, plus a few broken on purpose) ----
x() { : > "$1"; chmod "$2" "$1"; }          # x <file> <mode>
mkdir -p "$O/K/procs/a/.aos"; x "$O/K/exec" 555; x "$O/K/procs_ctl" 555; ln -s /proc/$$ "$O/K/procs/a/.aos/proc"
cp -a "$O/K" "$O/Knox"; chmod 444 "$O/Knox/exec"
cp -a "$O/K" "$O/Kjunk"; : > "$O/Kjunk/procs/junk"
cp -a "$O/K" "$O/Kdead"; mkdir -p "$O/Kdead/procs/b/.aos"; ln -s /nonexistent-$$ "$O/Kdead/procs/b/.aos/proc"
cp -a "$O/K" "$O/Kexecdir"; rm "$O/Kexecdir/exec"; mkdir "$O/Kexecdir/exec"; chmod 755 "$O/Kexecdir/exec"
mkdir -p "$O/Kmin"; x "$O/Kmin/exec" 755
x "$O/F" 755
mkdir -p "$O/P/.aos"; ln -s /proc/$$ "$O/P/.aos/proc"; x "$O/P/ctl" 755; x "$O/P/state" 644
cp -a "$O/P" "$O/Pnox"; chmod 644 "$O/Pnox/ctl"
mkdir -p "$O/S/prompts" "$O/S/tools"; x "$O/S/.exec" 755; x "$O/S/llm" 755   # entry S/.exec (12-07: no .aos/ level)
cp -a "$O/S" "$O/Sfile"; rm -r "$O/Sfile/tools"; : > "$O/Sfile/tools"
cp -a "$O/S" "$O/Spfile"; rm -r "$O/Spfile/prompts"; : > "$O/Spfile/prompts"
cp -a "$O/S" "$O/Snoprompts"; rm -r "$O/Snoprompts/prompts"
cp -a "$O/S" "$O/Snox"; chmod 644 "$O/Snox/.exec"
cp -a "$O/S" "$O/Snoexec"; rm "$O/Snoexec/.exec"

echo "# 1. built objects: each one against the folder interface iface/NAME, then the file iface-modules-1205/iface/NAME"
pair "$O/K" kernel-demo 0
pair "$O/Kmin" kernel-demo 1
pair "$O/Knox" kernel-demo 1
pair "$O/Kjunk" kernel-demo 1
pair "$O/Kdead" kernel-demo 1
pair "$O/Kexecdir" kernel-demo 0           # a folder with x as exec: the file's mode "aaax" lets it by; the layout leaf exec is a checker, so its kind is not compared (12-07, spec 4.5.2)
pair "$O/F" kernel-demo 1
pair "$O/nothing-here" kernel-demo 1 2      # the file: schema-check cannot open the target, "error: ..." (12-07: on stdout) = cannot tell
pair "$O/K/procs/a" proc-demo 0
pair "$O/K/procs/a" proc-test 1
pair "$O/P" proc-demo 0
pair "$O/P" proc-test 0
pair "$O/Pnox" proc-test 1
pair "$O/S" agent-src-demo 0
pair "$O/Sfile" agent-src-demo 1
pair "$O/Snox" agent-src-demo 1
pair "$O/Snoexec" agent-src-demo 1          # no .exec: the entry of agent-src-demo catches it
echo "## the layout-only version of agent-src-demo: it cannot say \"prompts, a file or a folder\", nor \"has a member named .exec\""
side "$O/S" agent-src-layout agent-src-demo 0 0
side "$O/Spfile" agent-src-layout agent-src-demo 0 0
side "$O/Sfile" agent-src-layout agent-src-demo 1 1
side "$O/Snox" agent-src-layout agent-src-demo 0 1      # .exec not executable: layout cannot see it
side "$O/Snoexec" agent-src-layout agent-src-demo 0 1   # no .exec at all: layout cannot ask for it (A/.exec would be A's entry)
side "$O/Snoprompts" agent-src-layout agent-src-demo 0 1

echo; echo "# 2. real objects: proto9/py root kernel, a sleep, kernel-first-1204 good-proc and proto9/py alice started in it"
R=$W/R
"$PY/aos-kernel" "$R" 2>"$W/kernel.log" & KP=$!; PIDS+=("$KP")
for i in $(seq 50); do [ -e "$R/exec" ] && break; sleep 0.1; done
"$R/exec" sleep 60 & PIDS+=("$!")
"$R/exec" "$PY/alice" 2>"$W/agent.log" & PIDS+=("$!")
"$R/exec" "$KF/samples/good-proc" >/dev/null 2>&1 & PIDS+=("$!")
for i in $(seq 50); do [ -e "$R/procs/alice/say" ] && [ -e "$R/procs/sleep" ] && [ -e "$R/procs/good-proc/ctl" ] && break; sleep 0.1; done
pair "$R" kernel-demo 0
pair "$R/procs/sleep" proc-demo 0
pair "$R/procs/sleep" proc-test 1
pair "$R/procs/good-proc" proc-test 1
pair "$R/procs/alice" proc-test 0
pair "$R/procs/alice" agent-src-demo 0
side "$R/procs/alice" agent-src-layout agent-src-demo 0 0
pair "$PY/alice" agent-src-demo 0
side "$PY/alice" agent-src-layout agent-src-demo 0 0
pair "$PY/alice" proc-demo 1
pair "$KF/samples/agent" agent-src-demo 1
side "$KF/samples/agent" agent-src-layout agent-src-demo 1 1

echo; echo "# 3. an interface folder written wrong: 2, not \"does not fit\""
mkdir -p "$W/wrong1"; x "$W/wrong1/.iface" 644              # an entry that is not executable
t 2 "$W/wrong1" "$O/S"
mkdir -p "$W/wrong2"; ln -s /nonexistent-$$ "$W/wrong2/exec"  # a broken link inside the layout
t 2 "$W/wrong2" "$O/K"

echo; echo "# 4. an interface folder's executables get run; --run=no runs nothing"
echo "## a folder program as the interface: rule 4 runs its .exec with the target as argument"
echo "## (12-07: the answer is its stdout; it prints \"prog: started ...\", not \"ok\", so: does not fit -- spec/iface.md 3.2, the cost)"
t 1 "$ME/demo/prog" "$O/K"
t 2 --run=no "$ME/demo/prog" "$O/K"
echo "## a kernel-like folder as the interface: rule 5 runs its exec as the checker for TARGET/exec"
echo "## (12-07: it prints \"started a proc\", not \"ok\": does not fit, as with demo/prog)"
t 1 "$ME/demo/kernel-like" "$O/K"
t 0 --run=no "$ME/demo/kernel-like" "$O/K"
echo "## the live kernel R itself as the interface, against itself, with --run=no: layout only, nothing started"
echo "## (since 12-06 evening A/.aos is layout too, so R/procs/*/.aos/proc -> /proc/<PID> is walked and loops back: written wrong, 2)"
before=$(ls "$R/procs" | tr '\n' ' ')
out=$("$CHECK" --run=no "$R" "$R" 2>"$W/skipped"); e=$?
after=$(ls "$R/procs" | tr '\n' ' ')
echo "\$ iface-check --run=no R R"
echo "    ($(grep -c 'skipped' "$W/skipped") nodes skipped with a warning; link loop under .aos/proc: $(grep -q '/.aos/proc/.*link loop' "$W/skipped" && echo yes || echo no); R/procs before: $before; after: $after)"
if [ "$e" = 2 ] && [ "$before" = "$after" ]; then ok=$((ok+1)); echo "  -> $e ok"; else bad=$((bad+1)); echo "  -> $e FAIL (want 2, same procs)"; fi

"$R/procs_ctl" kill sleep; "$R/procs_ctl" kill alice; "$R/procs_ctl" kill good-proc
kill "$KP"; wait 2>/dev/null; PIDS=()

echo; echo "# folder interface and interface file disagree (${#MIS[@]}):"
for m in "${MIS[@]}"; do echo "  $m"; done
echo; echo "$ok ok, $bad FAIL"
[ "$bad" = 0 ]
