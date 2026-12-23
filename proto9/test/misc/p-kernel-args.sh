#!/usr/bin/env bash
# p-kernel-args.sh checks that kernel help and bad options create nothing and that a dash-prefixed root still works.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init kernel-args "$1" "$2"
rm -rf "$W"; mkdir -p "$W/cwd" "$W/home/aos/run/root" || exit 1
cd "$W/cwd" || exit 1

home_root=$W/home/aos/run/root     # the default root of the boot-log-* cases (HOME=$W/home): must stay empty
stop_home() {   # stops a kernel a failing case started there, then empties the folder
  if [ -d "$home_root/kernel" ]; then timeout -k 1 30 aos-shutdown "$home_root" >"$W/shutdown.out" 2>&1; fi
  rm -rf -- "$home_root"; mkdir -p "$home_root"
}

pid=
cleanup() {
  if [ -d "$home_root/kernel" ]; then stop_home; fi
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid" 2>/dev/null
    for _ in {1..20}; do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.1
    done
    kill -KILL "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT

check() {   # check NAME RC STDOUT-SUBSTRING STDERR-PREFIX CMD...; '-' means unchecked, '' means empty
  local name=$1 want=$2 text=$3 prefix=$4 rc out err extra
  shift 4
  out=$W/$name.out; err=$W/$name.err
  timeout -k 1 10 "$@" >"$out" 2>"$err"; rc=$?
  extra=$(ls -A)
  if [ "$rc" = "$want" ] && [ -z "$extra" ] && [ ! -e "$W/proc" ] && [ ! -L "$W/proc" ] && [ -z "$(ls -A "$home_root")" ] &&
     { [ "$text" = - ] || { [ -z "$text" ] && [ ! -s "$out" ]; } || { [ -n "$text" ] && grep -Fq -- "$text" "$out"; }; } &&
     { [ "$prefix" = - ] || { [ -z "$prefix" ] && [ ! -s "$err" ]; } ||
       { [ -n "$prefix" ] && awk -v p="$prefix" 'NR == 1 { ok = index($0, p) == 1 } END { exit !(NR == 1 && ok) }' "$err"; }; }; then
    pass=$((pass+1)); echo "PASS $name"
  else
    fail=$((fail+1)); echo "FAIL $name"
    printf '  want exit %s; got %s\n  cwd entries: %s\n' "$want" "$rc" "${extra:-none}"
    if [ -e "$W/proc" ] || [ -L "$W/proc" ]; then echo '  created AOS_PROC_SELF'; fi
    if [ -n "$(ls -A "$home_root")" ]; then echo '  wrote in the default root'; fi
    sed 's/^/  stdout: /' "$out"
    sed 's/^/  stderr: /' "$err"
  fi
  if [ -n "$extra" ]; then find . -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +; fi
  if [ -e "$W/proc" ] || [ -L "$W/proc" ]; then rm -rf -- "$W/proc"; fi
  if [ -n "$(ls -A "$home_root")" ]; then stop_home; fi
}

usage='kernel [--log <name>] K'
bad_opt='error: kernel: unknown option'
check kernel-help 0 "$usage" '' aos-kernel --help
check kernel-short-help 0 "$usage" '' aos-kernel -h
check kernel-help-extra 0 "$usage" '' aos-kernel --help extra
check kernel-nope 2 "$bad_opt --nope" '' aos-kernel --nope
check kernel-nope-root 2 "$bad_opt --nope" '' aos-kernel --nope r
check kernel-log-help 2 "$bad_opt --help" '' aos-kernel --log log.txt --help
check kernel-log-alone 2 "error: usage: $usage" '' aos-kernel --log
check kernel-empty-root 2 "error: usage: $usage" '' aos-kernel ''
check kernel-log-empty-root 2 "error: usage: $usage" '' aos-kernel --log log.txt ''
check boot-help 0 'usage: aos-boot' '' aos-boot --help
check boot-nope 2 - - aos-boot --nope
# HOME is set aside: before the fix these start the default root $HOME/aos/run/root
boot_bad='error: aos-boot: --log takes a file name'
check boot-log-help 2 "$boot_bad" '' env HOME="$W/home" aos-boot --log --help
check boot-log-nope 2 "$boot_bad" '' env HOME="$W/home" aos-boot --log --nope
check source-kernel-help 0 - - env AOS_PROC_SELF="$W/proc" "$H/src/kernel/.exec" --help
for src in llm eca-kernel fsm-text; do
  check "source-$src-help" 2 - - env AOS_PROC_SELF="$W/proc" "$H/src/$src/.exec" --help
done

aos-kernel ./-k >"$W/dash-root.out" 2>"$W/dash-root.err" &
pid=$!
stopped=0; rc=1
if timeout -k 1 10 bash -c 'until [ "$(aos req "$1" state)" = running ]; do sleep 0.1; done' _ "$W/cwd/-k" \
     >"$W/state.out" 2>"$W/state.err" && timeout -k 1 10 aos req "$W/cwd/-k" ctl stop >"$W/stop.out" 2>"$W/stop.err"; then
  stopped=1
  for _ in {1..100}; do
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.1
  done
fi
if ! kill -0 "$pid" 2>/dev/null; then
  wait "$pid"; rc=$?
  pid=
fi
if [ "$stopped" = 1 ] && [ "$rc" = 0 ]; then
  pass=$((pass+1)); echo 'PASS dash-root'
else
  fail=$((fail+1)); echo 'FAIL dash-root'
  echo '  expected ./-k to answer running and shut down with exit 0'
  for file in state.err stop.out dash-root.out; do
    if [ -f "$W/$file" ]; then sed "s/^/  $file: /" "$W/$file"; fi
  done
fi
finish
