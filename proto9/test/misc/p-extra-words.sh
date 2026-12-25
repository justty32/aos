#!/usr/bin/env bash
# p-extra-words.sh: goal clear, state, status, agent status and agent state with extra words are wrong calls: exit 2, nothing done.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init extra-words "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
trap 'timeout 10 aos-shutdown "$R" </dev/null >/dev/null 2>&1; true' EXIT
timeout 30 aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/g
q() { timeout 10 aos req "$@" </dev/null; }
q "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
end=$((SECONDS+10)); until q "$X" agent status >/dev/null 2>&1 || [ "$SECONDS" -ge "$end" ]; do sleep 0.1; done

# refused CMD...: its exit code, and whether the text says why
refused() { local o rc; o=$(q "$X" "$@" 2>&1); rc=$?; case "$o" in *'takes no arguments'*) echo "$rc said";; *) echo "$rc: $o";; esac; }
shown() { q "$X" agent goal | sed -n 's/^goal: //p'; }
for words in '--zz' 'only the second'; do
  q "$X" agent goal set 'keep me' >/dev/null
  # shellcheck disable=SC2086
  t "clear $words refused" 0 '2 said' '' refused agent goal clear $words
  t "clear $words keeps the goal" 0 'keep me' '' shown
done
q "$X" agent goal set 'drop me' >/dev/null
t 'plain clear' 0 '' '' q "$X" agent goal clear
t 'plain clear clears' 0 '' '' shown

for words in 'state junk' 'status --zz' 'agent status --zz' 'agent status -j' 'agent state x'; do
  # shellcheck disable=SC2086
  t "$words refused" 0 '2 said' '' refused $words
done

t 'plain state' 0 running '' q "$X" state
t 'plain status' 0 running '' q "$X" status
first() { local o rc; o=$(q "$X" "$@"); rc=$?; printf '%s\n' "$o" | head -n 1; return "$rc"; }
t 'plain agent status' 0 idle '' first agent status
t 'plain agent state' 0 idle '' first agent state
finish
