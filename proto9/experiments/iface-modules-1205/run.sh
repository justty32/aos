#!/bin/bash
# run.sh (v2): measure built and real objects against the six stage modules in iface/ with the fifth-version aos-fits. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; F=$ME/fits; EX=$(cd .. && pwd)
KF=$EX/kernel-first-1204
AF=$EX/agent-first-1204
W=$(mktemp -d "$ME/work-XXXXXX") || exit 2
PIDS=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"
}
trap cleanup EXIT
O=$W/obj; I=$W/iface; mkdir -p "$O" "$I"
ok=0; no=0

t() {  # t <wanted exit> <object> <iface>
  local want=$1 o=$2 i=$3 out e
  out=$("$F" "$o" "$i" 2>&1); e=$?
  printf '$ fits %s %s\n' "$(echo "$o" | sed "s|$W/||; s|$EX/||")" "${i#$W/}"
  [ -n "$out" ] && printf '%s\n' "$out" | sed "s|$W/||g; s|$ME/||g; s/^/  /"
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
mkdir -p "$O/S/.aos/.meta" "$O/S/prompts" "$O/S/tools"; x "$O/S/.aos/.meta/call" 755; x "$O/S/llm" 755
cp -a "$O/S" "$O/Sfile"; rm -r "$O/Sfile/tools"; : > "$O/Sfile/tools"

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
t 2 "$O/K" no-such-module

echo; echo "# 2. a mod: stack the shipped modules without touching iface/ (a kernel that is itself a live proc)"
printf '{"$override": ["%s", "%s"], ".aos": {"name": "kernel", "description": "mod: kernel-demo + proc-demo"}}\n' \
  "$ME/iface/kernel-demo.schema.json" "$ME/iface/proc-demo.schema.json" > "$I/klive.schema.json"
t 1 "$O/K" "$I/klive.schema.json"

echo; echo "# 3. real objects: kernel-first-1204 root kernel, a sleep and agent-first-1204 alice started in it"
R=$W/R
"$KF/aos-kernel" "$R" 2>"$W/kernel.log" & KP=$!; PIDS+=("$KP")
for i in $(seq 50); do [ -e "$R/exec" ] && break; sleep 0.1; done
"$R/exec" sleep 60 & PIDS+=("$!")
"$R/exec" "$AF/alice" 2>"$W/agent.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$R/procs/alice/say" ] && [ -e "$R/procs/sleep" ] && break; sleep 0.1; done
t 0 "$R" kernel-demo
t 0 "$R" "$I/klive.schema.json"
t 0 "$R/procs/sleep" proc-demo
t 1 "$R/procs/sleep" proc-test
t 0 "$R/procs/alice" agent-src-demo
t 0 "$R/procs/alice" agent-demo
t 1 "$R/procs/alice" agent-test
t 0 "$AF/alice" agent-src-demo
t 1 "$AF/alice" agent-demo
t 1 "$KF/samples/agent" agent-src-demo
"$R/procs_ctl" kill sleep; "$R/procs_ctl" kill alice
kill "$KP"; wait 2>/dev/null; PIDS=()

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
