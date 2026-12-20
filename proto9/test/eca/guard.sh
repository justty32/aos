#!/usr/bin/env bash
# guard.sh: harness eca-guard: the installed eca-guard-hook judges Bash commands (TMPDIR unset or set, links out of scratch).
# No kernel: each case pipes a PreToolUse JSON into the hook with a fake X (mode block) and a conf.json whose scratch
# and repos are fake folders under the work folder; commands are only judged, never run.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-guard "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
HOOK=$H/lib/agent/eca/guard/eca-guard-hook
X=$W/x; S=$W/scratch; REPO=$W/home/repo/proj; FH=$W/home
mkdir -p "$X/eca/guard" "$S/a" "$S/b" "$REPO"
echo block > "$X/eca/guard/mode"
printf '{"scratch": ["%s/", "/tmp/", "$TMPDIR/"], "repos": ["%s/home/repo/"]}\n' "$S" "$W" > "$X/eca/guard/conf.json"
touch "$REPO/keep"
ln -s "$REPO" "$S/l"; ln -s "$S/b" "$S/a/tob"; ln -s "$S/nowhere" "$S/dangling"

verdict() {   # verdict TMPDIR-or-- COMMAND: deny | allow
  local td=$1 cmd=$2 json out
  json=$(CMD=$cmd CWD=$S python3 -c 'import json,os; print(json.dumps({"hook_event_name":"PreToolUse","tool_name":"Bash","cwd":os.environ["CWD"],"tool_input":{"command":os.environ["CMD"]}}))')
  if [ "$td" = -- ]; then out=$(printf '%s' "$json" | env -u TMPDIR HOME="$FH" "$HOOK" "$X" 2>&1)
  else out=$(printf '%s' "$json" | env TMPDIR="$td" HOME="$FH" "$HOOK" "$X" 2>&1); fi
  case "$out" in *'"deny"'*) echo deny;; '') echo allow;; *) echo "other: $out";; esac
}
chk() {   # chk NAME WANT TMPDIR COMMAND
  local got; got=$(verdict "$3" "$4")
  if [ "$got" = "$2" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1: want $2, got $got ($4)"; fi
}
chk unset-glob      deny -- 'rm -rf $TMPDIR/*'
chk unset-dotdot    deny -- 'rm -rf "$TMPDIR"/../home/u/repo'
chk unset-braced    deny -- 'rm -rf ${TMPDIR}/x'
chk set-ok          allow "$S" 'rm -rf $TMPDIR/x'
chk set-dotdot      deny "$S" "rm -rf \$TMPDIR/../home/repo/proj"
chk link-slash      deny "$S" "rm -rf $S/l/"
chk link-glob       deny "$S" "rm -rf $S/l/*"
chk link-inside     deny "$S" "rm -rf $S/l/sub/x"
chk link-itself     allow "$S" "rm -rf $S/l"
chk link-to-scratch allow "$S" "rm -rf $S/a/tob/"
chk link-to-scratch-glob allow "$S" "rm -rf $S/a/tob/*"
chk link-dangling   allow "$S" "rm -rf $S/dangling/x"
chk not-yet         allow "$S" "rm -rf $S/new/x"
chk plain-tmp       allow -- 'rm -rf /tmp/x'
chk plain-repo      deny -- "rm -rf $REPO"
if [ -e "$REPO/keep" ]; then pass=$((pass+1)); echo "PASS keep-intact"; else fail=$((fail+1)); echo "FAIL keep-intact"; fi
finish
