#!/bin/bash
# run.sh (v4): measure built and real objects against the modules in iface/ (demo, test, release, DLC) by running the interface files (IFACE TARGET). usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; EX=$(cd .. && pwd)
KF=$EX/kernel-first-1204
PY=$EX/../py
W=$(mktemp -d "$ME/work-XXXXXX") || exit 2
PIDS=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"
}
trap cleanup EXIT
. ../../py/tests/aos-home.sh "$W/home" || exit 2      # a scratch AOS_HOME: the interface files' #! line finds schema-check there
O=$W/obj; I=$W/iface; mkdir -p "$O" "$I"
ok=0; no=0

t() {  # t <wanted exit> <object> <iface: a name in iface/, or a path>
  local want=$1 o=$2 i=$3 out e
  case $i in */*) ;; *) i=$ME/iface/$i ;; esac
  out=$("$i" "$o" 2>&1); e=$?
  printf '$ %s %s\n' "$(echo "$i" | sed "s|$W/||; s|$ME/||")" "$(echo "$o" | sed "s|$W/||; s|$EX/||")"
  [ -n "$out" ] && printf '%s\n' "$out" | sed "s|$W/||g; s|$ME/||g; s|$EX/||g; s/^/  /"
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}

# built objects
x() { : > "$1"; chmod "$2" "$1"; }          # x <file> <mode>
mkdir -p "$O/K/procs/a/.aos"; x "$O/K/exec" 555; x "$O/K/procs_ctl" 555; ln -s /proc/$$ "$O/K/procs/a/.aos/proc"
cp -a "$O/K" "$O/Knox"; chmod 444 "$O/Knox/exec"
cp -a "$O/K" "$O/Kjunk"; : > "$O/Kjunk/procs/junk"
cp -a "$O/K" "$O/Kdead"; mkdir -p "$O/Kdead/procs/b/.aos"; ln -s /nonexistent-$$ "$O/Kdead/procs/b/.aos/proc"
mkdir -p "$O/Kmin"; x "$O/Kmin/exec" 755
mkdir -p "$O/P/.aos"; ln -s /proc/$$ "$O/P/.aos/proc"; x "$O/P/ctl" 755; x "$O/P/state" 644
cp -a "$O/P" "$O/Pnox"; chmod 644 "$O/Pnox/ctl"
mkdir -p "$O/S/prompts" "$O/S/tools"; x "$O/S/.exec" 755; x "$O/S/llm" 755   # entry S/.exec (12-07: no .aos/ level)
cp -a "$O/S" "$O/Sfile"; rm -r "$O/Sfile/tools"; : > "$O/Sfile/tools"
cp -a "$O/K" "$O/KR"; x "$O/KR/ns" 444
cp -a "$O/KR" "$O/KRnor"; chmod 000 "$O/KRnor/ns"
cp -a "$O/S" "$O/A"; mkdir "$O/A/.aos"; ln -s /proc/$$ "$O/A/.aos/proc"; x "$O/A/.aos/decl" 644
for m in say ask ctl; do x "$O/A/$m" 755; done; x "$O/A/state" 644
cp -a "$O/A" "$O/Adir"; rm "$O/Adir/.aos/decl"; mkdir "$O/Adir/.aos/decl"

echo "# 1. built objects"
t 0 "$O/K" kernel-demo
t 1 "$O/Kmin" kernel-demo
t 1 "$O/Knox" kernel-demo
t 1 "$O/Kjunk" kernel-demo
t 1 "$O/Kdead" kernel-demo
t 0 "$O/K/procs/a" proc-demo
t 1 "$O/K/procs/a" proc-test
t 0 "$O/P" proc-demo
t 0 "$O/P" proc-test
t 1 "$O/Pnox" proc-test
t 0 "$O/S" agent-src-demo
t 1 "$O/Sfile" agent-src-demo
t 1 "$O/S" agent-demo
t 127 "$O/K" no-such-module

echo; echo "# 2. a mod: stack the shipped modules without touching iface/ (a kernel that is itself a live proc)"
HB='#!/usr/bin/env -S ${AOS_HOME}/tool/schema-check'
mod() { { echo "$HB"; cat; } > "$I/$1"; chmod 755 "$I/$1"; }   # mod <name> < JSON: an interface file of your own, two lines
printf '{"$override": ["%s", "%s"], ".aos": {"name": "kernel", "description": "mod: kernel-demo + proc-demo"}}\n' \
  "$ME/iface/kernel-demo" "$ME/iface/proc-demo" | mod klive
t 1 "$O/K" "$I/klive"
echo "## two DLCs stacked with an \$override array, later wins (proc-state + agent-decl; no shipped module for it)"
printf '{"$override": ["%s", "%s"]}\n' "$ME/iface/proc-state" "$ME/iface/agent-decl" | mod state-decl
t 0 "$O/A" "$I/state-decl"
t 1 "$O/Adir" "$I/state-decl"
t 1 "$O/P" "$I/state-decl"

echo; echo "# 3. built objects against the release modules (schema-check sees names and modes only, not what the files say)"
t 0 "$O/K" kernel-release
t 1 "$O/Kmin" kernel-release
t 0 "$O/P" proc-release
t 1 "$O/K/procs/a" proc-release
t 0 "$O/A" agent-release
t 0 "$O/Adir" agent-release

echo; echo "# 4. built objects against the DLC modules (what release no longer asks for)"
t 0 "$O/KR" kernel-ns
t 1 "$O/K" kernel-ns
t 1 "$O/KRnor" kernel-ns
t 0 "$O/P" proc-state
t 1 "$O/K/procs/a" proc-state
t 0 "$O/A" agent-decl
t 1 "$O/Adir" agent-decl

echo; echo "# 5. real objects: proto9/py root kernel, a sleep, kernel-first-1204 good-proc and proto9/py alice started in it"
R=$W/R
"$PY/aos-kernel" "$R" 2>"$W/kernel.log" & KP=$!; PIDS+=("$KP")
for i in $(seq 50); do [ -e "$R/exec" ] && break; sleep 0.1; done
"$R/exec" sleep 60 & PIDS+=("$!")
"$R/exec" "$PY/alice" 2>"$W/agent.log" & PIDS+=("$!")
"$R/exec" "$KF/samples/good-proc" >/dev/null 2>&1 & PIDS+=("$!")
for i in $(seq 50); do [ -e "$R/procs/alice/say" ] && [ -e "$R/procs/sleep" ] && [ -e "$R/procs/good-proc/ctl" ] && break; sleep 0.1; done
t 0 "$R" kernel-demo
t 0 "$R" "$I/klive"
t 0 "$R/procs/sleep" proc-demo
t 1 "$R/procs/sleep" proc-test
t 0 "$R/procs/alice" agent-src-demo
t 0 "$R/procs/alice" agent-demo
t 0 "$R/procs/alice" agent-test
t 0 "$PY/alice" agent-src-demo
t 1 "$PY/alice" agent-demo
t 1 "$KF/samples/agent" agent-src-demo
echo "## release"
t 0 "$R" kernel-release
t 1 "$R/procs/sleep" proc-release
t 1 "$R/procs/good-proc" proc-test
t 1 "$R/procs/good-proc" proc-release
t 0 "$R/procs/alice" agent-release
echo "## DLC"
t 0 "$R" kernel-ns
t 0 "$R/procs/alice" agent-decl
echo "## shown, not measured: what state says (DLC proc-state wants aos_name and aos_pid lines); a number value turned into N"
for p in good-proc alice; do echo "\$ cat R/procs/$p/state"; sed 's/: [0-9][0-9]*$/: N/; s/^/  /' "$R/procs/$p/state"; done
"$R/procs_ctl" kill sleep; "$R/procs_ctl" kill alice; "$R/procs_ctl" kill good-proc
kill "$KP"; wait 2>/dev/null; PIDS=()

echo; echo "# 6. an interface file is a program: how it can fail to run, and aos-call"
cp "$ME/iface/proc-demo" "$I/proc-demo-nox"; chmod 644 "$I/proc-demo-nox"
t 126 "$O/P" "$I/proc-demo-nox"                     # no x: not a program, cannot be run (still an interface, read by hand or with schema-check)
out=$(env -u AOS_HOME "$ME/iface/proc-demo" "$O/P" 2>&1); e=$?
echo '$ env -u AOS_HOME iface/proc-demo obj/P'; echo "  $out"
if [ "$e" = 127 ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want 127)"; fi
out=$("$EX/../py/aos-call" "$ME/iface/kernel-demo" "$O/K" 2>&1); e=$?
echo '$ aos-call iface/kernel-demo obj/K'; [ -n "$out" ] && echo "  $out"
if [ "$e" = 0 ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want 0)"; fi

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
