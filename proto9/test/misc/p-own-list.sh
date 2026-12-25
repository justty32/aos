#!/usr/bin/env bash
# p-own-list.sh: checks that webchat and meweb have their own list like any proc: ext ls prints their domain, nothing goes on or off, meta.json registers it.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init own-list "$1" "$2"
rm -rf "$W"; mkdir -p "$W/WS/webchat"
R=$W/r
trap 'timeout 30 aos-shutdown "$R" </dev/null >/dev/null 2>&1; true' EXIT
timeout 60 aos-boot "$R" </dev/null >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); P=$R/kernel/procs
a() { timeout 10 aos "$@" </dev/null; }
# a webchat source folder: any free port
echo '{"mapping": {".exec": "$AOS_HOME/lib/webchat/webchat"}}' >"$W/WS/meta.json"
printf '#!/bin/sh\nAOS_OBJ=$(cd "$(dirname "$0")" && pwd) AOS_OP=exec exec "$AOS_HOME/lib/webchat/webchat" "$@"\n' >"$W/WS/.exec"
chmod +x "$W/WS/.exec"
echo '{"port": 0}' >"$W/WS/webchat/conf.json"
a req "$R" kernel exec --name W --log log "$W/WS" >/dev/null 2>&1
a req "$R" kernel exec --name meweb --log log --env AOS_MEWEB_PORT=0 "$H/src/meweb" >/dev/null 2>&1
wait_running() { for i in $(seq 100); do [ "$(a req "$1" state 2>/dev/null)" = running ] && return; sleep 0.1; done; echo "FAIL not running: $1"; fail=$((fail+1)); }
wait_gone() { for i in $(seq 100); do a req "$1" state >/dev/null 2>&1 || return 0; sleep 0.1; done; echo "FAIL still answers: $1"; fail=$((fail+1)); }
check() {       # check NAME WANT GOT
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; echo "  | want $2, got $3"; sed 's/^/  | /' "$W/out"; fi
}
run() { a req "$X" "$@" >"$W/out" 2>&1; rc=$?; }
registered() {
  timeout 10 python3 -I -c 'import json, sys; d = json.load(open(sys.argv[1])); print(d["ext"], d["ext-original"])' "$X/meta.json" 2>&1
}

for one in W:webchat meweb:meweb; do
  IFS=: read -r x D <<<"$one"; X=$P/$x; wait_running "$X"
  run ext ls
  check "$D-ext-ls" "0 $D" "$rc $(cat "$W/out")"
  run ext add kernel
  check "$D-ext-add" 1 "$rc"
  run ext rm "$D"
  check "$D-ext-rm" 1 "$rc"
  run help
  check "$D-help-lists" "0 1" "$rc $(grep -c '^ext ls' "$W/out")"
  check "$D-meta" "['$D'] ['$D']" "$(registered)"
  run "$D" status
  check "$D-status" 0 "$rc"
  a req "$R" kernel sleep "$x" >/dev/null 2>&1; wait_gone "$X"
  a req "$R" kernel wake "$x" >/dev/null 2>&1; wait_running "$X"
  check "$D-meta-after-restart" "['$D'] ['$D']" "$(registered)"
  run ext ls
  check "$D-ext-ls-after-restart" "0 $D" "$rc $(cat "$W/out")"
done
finish
