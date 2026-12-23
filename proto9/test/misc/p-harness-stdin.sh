#!/usr/bin/env bash
# p-harness-stdin.sh checks that a harness started with a stdin that never ends does not hang: decl/lib.sh init gives it an empty one.
LIB=$(dirname "$(realpath "$0")")/../decl/lib.sh
. "$LIB"
init harness-stdin "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1

mkfifo "$W/never" || exit 1
exec 7<>"$W/never"      # both ends are open here: a reader of it never sees the end
got=$(timeout -k 1 5 bash -c '. "$1"; init inner "$2" "$3"; cat; echo done' inner "$LIB" "$H" "$W/inner" <&7 2>&1); rc=$?
exec 7>&-
if [ "$rc/$got" = 0/done ]; then pass=$((pass+1)); echo "PASS stdin-never-ends"
else fail=$((fail+1)); echo "FAIL stdin-never-ends"; echo "  exit $rc, got: $got"; fi
finish
