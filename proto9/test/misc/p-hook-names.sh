#!/usr/bin/env bash
# p-hook-names.sh: a proc domain's hook takes a name with a dot (ev.sh), refuses one with a blank, "/" or unprintable character, and a -t not above 0.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init hook-names "$1" "$2"
rm -rf "$W"; mkdir -p "$W/WS/webchat"
R=$W/r
trap 'timeout 30 aos-shutdown "$R" </dev/null >/dev/null 2>&1; true' EXIT
timeout 60 aos-boot "$R" </dev/null >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); P=$R/kernel/procs
a() { timeout 10 aos "$@" </dev/null; }
# a webchat source folder: any free port, hook among the features
echo '{"mapping": {".exec": "$AOS_HOME/lib/webchat/webchat"}}' >"$W/WS/meta.json"
printf '#!/bin/sh\nAOS_OBJ=$(cd "$(dirname "$0")" && pwd) AOS_OP=exec exec "$AOS_HOME/lib/webchat/webchat" "$@"\n' >"$W/WS/.exec"
printf '#!/bin/sh\nexit 0\n' >"$W/ev.sh"; cp "$W/ev.sh" "$W/a b.sh"; chmod +x "$W/WS/.exec" "$W/ev.sh" "$W/a b.sh"
echo '{"port": 0, "features": ["hook"]}' >"$W/WS/webchat/conf.json"
a req "$R" kernel exec --name llm --log log "$H/src/llm" >/dev/null 2>&1
a req "$R" kernel exec --name W --log log "$W/WS" >/dev/null 2>&1
wait_running() { for i in $(seq 100); do [ "$(a req "$1" state 2>/dev/null)" = running ] && return; sleep 0.1; done; echo "FAIL not running: $1"; fail=$((fail+1)); }
wait_gone() { for i in $(seq 100); do a req "$1" state >/dev/null 2>&1 || return 0; sleep 0.1; done; echo "FAIL still answers: $1"; fail=$((fail+1)); }
check() {       # check NAME WANT GOT
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; echo "  | want $2, got $3"; sed 's/^/  | /' "$W/out"; fi
}
names() { a req "$X" "$D" hook "$EV" ls 2>/dev/null | cut -f1 | tr '\n' ' '; }
hk() { a req "$X" "$D" hook "$EV" "$@" >"$W/out" 2>&1; rc=$?; }

for one in llm:llm:before_call W:webchat:before_send; do
  IFS=: read -r x D EV <<<"$one"; X=$P/$x; wait_running "$X"
  hk add -- "$W/ev.sh"
  check "$D-add-file-name" "0 ev.sh" "$rc $(cat "$W/out")"
  check "$D-ls" "ev.sh " "$(names)"
  hk add -- "$W/ev.sh"
  check "$D-add-again" "1 1" "$rc $(grep -c already "$W/out")"
  i=0
  for bad in 'a b' a/b $'a\tb' $'a\nb' $'a\001b'; do
    i=$((i+1)); hk add --name "$bad" -- "$W/ev.sh"
    check "$D-bad-name-$i" "2 1" "$rc $(grep -c 'bad hook name' "$W/out")"
  done
  for v in -1 0 nan inf; do
    hk add -t "$v" --name "t$v" -- "$W/ev.sh"
    check "$D-bad-time-limit-$v" "2 1" "$rc $(grep -c -e '-t must be a number of seconds above 0' "$W/out")"
  done
  hk add -- "$W/a b.sh"
  check "$D-bad-file-name" "2 1" "$rc $(grep -c 'bad hook name' "$W/out")"
  check "$D-nothing-added" "ev.sh " "$(names)"
  a req "$R" kernel sleep "$x" >/dev/null 2>&1; wait_gone "$X"
  a req "$R" kernel wake "$x" >/dev/null 2>&1; wait_running "$X"
  check "$D-kept-across-restart" "ev.sh " "$(names)"
  hk rm ev.sh
  check "$D-rm" "0 " "$rc $(names)"
done
finish
