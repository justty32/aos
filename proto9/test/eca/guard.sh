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

# ---- what a deny says: nothing about this machine, nothing about who else there is ----
ok() { if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1: ${3-}"; fi; }
said() {   # said COMMAND: the hook's whole answer
  CMD=$1 CWD=$S python3 -c 'import json,os; print(json.dumps({"hook_event_name":"PreToolUse","tool_name":"Bash","cwd":os.environ["CWD"],"tool_input":{"command":os.environ["CMD"]}}))' \
    | env -u TMPDIR HOME="$FH" "$HOOK" "$X" 2>&1
}
got=$(said 'echo $(ls)')
printf '%s' "$got" | grep -q 'its output is read here, and `ls` may be an alias that prints something else' && ! printf '%s' "$got" | grep -qiE 'eza|hung|on this machine'; ok ls-text $? "$got"
printf '%s' "$got" | grep -qF 'Use /bin/ls (or `command ls`), or the Glob tool'; ok ls-way-out $? "$got"
got=$(said "git -C $REPO stash")
printf '%s' "$got" | grep -qF 'away, also those someone else is working on there.' && ! printf '%s' "$got" | grep -qiE 'agents|sharing'; ok stash-text $? "$got"
printf '%s' "$got" | grep -q 'commit only your own files, or ask the person'; ok stash-way-out $? "$got"

# ---- "rules": a rule named false is not judged; a wrong file: all rules on, and the line says why ----
CONF=$X/eca/guard/conf.json LOG=$X/eca/guard/log.jsonl
cp "$CONF" "$W/conf.good"
conf() { printf '{"scratch": ["%s/", "/tmp/"], "repos": ["%s/home/repo/"], "rules": %s}\n' "$S" "$W" "$1" > "$CONF"; }
lines() { wc -l < "$LOG"; }
conf '{"no-bare-ls": false}'
chk off-bare-ls      allow -- 'echo $(ls)'
chk off-others-on    deny  -- "rm -rf $REPO"
n=$(lines); said 'ls' >/dev/null; said 'echo $(ls)' >/dev/null; [ "$(lines)" = "$n" ]; ok off-no-line $? "$(tail -2 "$LOG")"
conf '{"no-destroy-outside-scratch": false, "no-bare-ls": true}'
chk off-destroy      allow -- "rm -rf $REPO"
chk off-true-is-on   deny  -- 'echo $(ls)'
chk off-heredoc-on   deny  -- "echo x > $REPO/f"
conf '{"no-destroy-outside-scratch": false, "no-heredoc-into-repo": false, "no-bare-ls": false}'
n=$(lines); chk off-all allow -- "echo x > $REPO/f; rm -rf $REPO; echo \$(ls)"; [ "$(lines)" = "$n" ]; ok off-all-no-line $? "$(tail -1 "$LOG")"
rules_off() { python3 -I -c 'import sys; h, x = sys.argv[1:]; sys.dont_write_bytecode = True; sys.path.insert(0, h + "/lib/base")
import aos_path, ecaguardrules; print(",".join(ecaguardrules.rules_off(x)))' "$H" "$X" 2>&1; }
conf '{"no-bare-ls": false, "no-destroy-outside-scratch": false}'
got=$(rules_off); [ "$got" = no-destroy-outside-scratch,no-bare-ls ]; ok peek-rules-off $? "$got"
bad() {   # bad TAG RULES WHY: the whole file is dropped: the default folders, every rule on, conf_error in the line
  conf "$2"
  chk "$1-rules-on" deny -- 'echo $(ls)'
  tail -1 "$LOG" | grep -q "\"conf_error\": \"conf.json: .*$3"; ok "$1-conf-error" $? "$(tail -1 "$LOG")"
  [ -z "$(rules_off)" ]; ok "$1-peek-none" $? "$(rules_off)"
}
bad bad-name '{"no-bare-ls": false, "no-such-rule": false}' 'no rule no-such-rule'
bad bad-shape '["no-bare-ls"]' 'rules is not an object'
bad bad-value '{"no-bare-ls": 0}' 'not true or false'
conf '{"no-bare-ls": false, "no-destroy-outside-scratch": "no"}'
chk bad-drops-folders allow -- 'rm -rf /tmp/x'
chk bad-drops-switches deny -- 'echo $(ls)'
rm "$CONF"; mkfifo "$CONF"
chk fifo-conf        deny -- 'echo $(ls)'
[ -z "$(rules_off)" ]; ok fifo-peek $? "$(rules_off)"
rm "$CONF"; cp "$W/conf.good" "$CONF"
finish
