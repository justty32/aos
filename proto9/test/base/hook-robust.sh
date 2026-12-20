#!/usr/bin/env bash
# hook-robust.sh: harness hook-robust: hooks of a proc (prochook, the llm kernel) and of an agent (agenthook): a hooks file that cannot be read,
# a killed or stopped proc's running blocking hook, and `rm -- help` (a hook named help). Boots a root of its own at <work>/r; the fake llm only.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init hook-robust "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'for f in "$W"/pid-*; do [ -f "$f" ] && kill -9 $(cat "$f") 2>/dev/null; done; aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
alive() { kill -0 "$1" 2>/dev/null && [ "$(ps -o stat= -p "$1" 2>/dev/null | cut -c1)" != Z ]; }
gone() { local i; for i in $(seq 50); do alive "$1" || return 0; sleep 0.1; done; return 1; }   # gone PID: ends within 5 s
# a hook that records its pid and its child's, then sleeps 30 s (a gate that does not end by itself)
cat > "$W/slow" <<SH
#!/bin/sh
echo \$\$ > "$W/pid-\$AOS_HOOK_EVENT-sh"; sleep 30 & echo \$! > "$W/pid-\$AOS_HOOK_EVENT-sleep"; wait
SH
cat > "$W/guard" <<'SH'
#!/bin/sh
echo "blocked by guard"; exit 1
SH
chmod +x "$W/slow" "$W/guard"
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
up() {   # up PROC DOMAIN: wait until it answers
  local i; for i in $(seq 100); do aos req "$1" "$2" hook ls >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
llm_call() { printf '{"history": [{"role": "user", "text": "hello"}]}' | aos req "$1" llm call --model fake --from hook-robust 2>&1; }

# (a) the llm kernel: a hooks file there and unreadable: no start, the file as it was ("Carrying on after a new install" in aos-spec/proc/updatable)
K=$(aos req "$R" kernel exec --log log.txt "$H/src/llm") || die exec-llm "$K"; KX=$R/kernel/procs/$K
up "$KX" llm || die llm-up "$(aos req "$KX" llm hook ls 2>&1)"
chk guard-added '^guard$' "$(aos req "$KX" llm hook before_call add -b --name guard "$W/guard" 2>&1)"
aos req "$R" kernel kill "$K" >/dev/null 2>&1
f=$KX/llm/hooks.json
sed 's/}}}/}},}/' "$f" > "$W/bad.json"; cp "$W/bad.json" "$f"      # a trailing comma: not JSON
out=$(aos req "$R" kernel start "$K" 2>&1); rc=$?
chk broken-no-start '^[1-9]' "$rc"
chk broken-names-file 'hooks.json' "$out$(cat "$KX/log.txt" 2>/dev/null)"
if cmp -s "$W/bad.json" "$f"; then pass=$((pass+1)); echo "PASS broken-file-unchanged"; else fail=$((fail+1)); echo "FAIL broken-file-unchanged"; fi
chk broken-not-serving 'no .sock|not running|takes no requests' "$(aos req "$KX" llm hook ls -a 2>&1)"
: > "$f"; out=$(aos req "$R" kernel start "$K" 2>&1); rc=$?      # an empty file is not JSON either
chk empty-no-start '^[1-9]' "$rc"
chk empty-file-unchanged '^0$' "$(wc -c < "$f")"
printf '[1, 2]' > "$f"; aos req "$R" kernel start "$K" >/dev/null 2>&1; rc=$?      # JSON, but not an object of events
chk list-no-start '^[1-9]' "$rc"
chk list-file-unchanged '^\[1, 2\]$' "$(cat "$f")"
# a readable file starts again
printf '{"before_call": {"guard": {"target": "%s", "blockable": true, "timeout": 60}}}' "$W/guard" > "$f"
aos req "$R" kernel start "$K" >/dev/null 2>&1; up "$KX" llm || die llm-restart "$(aos req "$KX" llm hook ls 2>&1)"
chk readable-starts 'guard' "$(aos req "$KX" llm hook ls -a 2>&1)"

# (b) `hook <ev> rm -- help`: a hook named help is reached, on a proc's domain and on an agent
chk llm-add-help '^help$' "$(aos req "$KX" llm hook before_call add --name help -- /bin/true 2>&1)"
aos req "$KX" llm hook before_call rm -- help >/dev/null 2>&1; rc=$?
chk llm-rm-dashdash-help-rc '^0$' "$rc"
chk llm-rm-dashdash-help-gone '^0$' "$(aos req "$KX" llm hook before_call ls 2>&1 | grep -c "^help")"
A=$(aos req "$R" kernel exec "$H/src/fsm-text") || die exec-agent "$A"; AX=$R/kernel/procs/$A
for i in $(seq 100); do aos req "$AX" agent status >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$AX" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
chk agent-add-help '^help$' "$(aos req "$AX" agent hook after_llm add --name help -- /bin/true 2>&1)"
aos req "$AX" agent hook after_llm rm -- help >/dev/null 2>&1; rc=$?
chk agent-rm-dashdash-help-rc '^0$' "$rc"
chk agent-rm-dashdash-help-gone '^$' "$(aos req "$AX" agent hook after_llm ls 2>&1)"
chk agent-rm-too-many-rc '^2$' "$(aos req "$AX" agent hook after_llm rm -- a b >/dev/null 2>&1; echo $?)"

# (c) a blocking hook running when the agent is killed or stopped: its processes end with it
aos req "$AX" agent hook before_llm add -b -t 600 "$W/slow" >/dev/null 2>&1
(aos req "$AX" agent ask -t 120 hello >"$W/ask.out" 2>&1; echo $? > "$W/ask.rc") &
waitp() { local i; for i in $(seq 100); do [ -s "$1" ] && return 0; sleep 0.1; done; return 1; }
waitp "$W/pid-before_llm-sleep" || die hook-not-started "$(tail -n 5 "$AX/log" 2>&1)"
P1=$(cat "$W/pid-before_llm-sh"); P2=$(cat "$W/pid-before_llm-sleep")
aos req "$R" kernel kill "$A" >/dev/null 2>&1
gone "$P1" && gone "$P2"; rc=$?
chk kill-agent-hook-ended '^0$' "$rc"
wait
rm -f "$W"/pid-before_llm-*
aos req "$R" kernel start "$A" >/dev/null 2>&1
for i in $(seq 100); do aos req "$AX" agent status >/dev/null 2>&1 && break; sleep 0.1; done
(aos req "$AX" agent ask -t 120 hello >"$W/ask2.out" 2>&1; echo $? > "$W/ask2.rc") &
waitp "$W/pid-before_llm-sleep" || die hook-not-started-2 "$(tail -n 5 "$AX/log" 2>&1)"
P1=$(cat "$W/pid-before_llm-sh"); P2=$(cat "$W/pid-before_llm-sleep")
aos req "$AX" ctl stop >/dev/null 2>&1
gone "$P1" && gone "$P2"; rc=$?
chk stop-agent-hook-ended '^0$' "$rc"
wait
chk stop-ask-answered '^3$' "$(cat "$W/ask2.rc")"

# (d) the llm kernel (a proc with proc hooks): a before_call blocking hook running when it is killed
rm -f "$W"/pid-before_call-*
aos req "$KX" llm hook before_call rm guard >/dev/null 2>&1
aos req "$KX" llm hook before_call add -b -t 600 --name slow "$W/slow" >/dev/null 2>&1
(llm_call "$KX" >"$W/call.out" 2>&1) &
waitp "$W/pid-before_call-sleep" || die proc-hook-not-started "$(tail -n 5 "$KX/log" 2>&1)"
P1=$(cat "$W/pid-before_call-sh"); P2=$(cat "$W/pid-before_call-sleep")
aos req "$R" kernel kill "$K" >/dev/null 2>&1
gone "$P1" && gone "$P2"; rc=$?
chk kill-proc-hook-ended '^0$' "$rc"
wait
# (e) a preset named help: `llm call -- help` reaches it (aos-spec/base/call-help; "preset" in aos-spec/llm/kernel)
cp -r "$H/src/llm" "$W/Lsrc"; chmod -R u+w "$W/Lsrc"
python3 -c 'import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["presets"]=[{"name": "help", "model": "fake"}]; json.dump(d, open(p, "w"))' "$W/Lsrc/llm/conf.json"
P=$(aos req "$R" kernel exec "$W/Lsrc") || die exec-lsrc "$P"; PX=$R/kernel/procs/$P
up "$PX" llm || die lsrc-up "$(aos req "$PX" llm hook ls 2>&1)"
out=$(printf '{"history": [{"role": "user", "text": "hello"}]}' | aos req "$PX" llm call -- help 2>&1); rc=$?
chk preset-dashdash-help-rc '^0$' "$rc"
chk preset-dashdash-help-reply 'echo: hello' "$out"
finish
