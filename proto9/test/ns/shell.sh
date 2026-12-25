#!/usr/bin/env bash
# shell.sh: harness ns-shell: a shut-in agent's shell runs in an inner box (cwd, listed ro/rw, a fresh /tmp; no instance, sock or network unasked); more in shell-list.sh.
# Boots its own kernel at <work>/r; agents run the fake llm ("use shell {json}"). Processes carry a tag made for this run, stopped only by a pid this harness wrote. No PYTHONSAFEPATH (fake-llm).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-shell "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work" "$W/sib" "$W/door" "$W/plain" "$W/mem" "$W/direct" "$W/srcagent" "$W/bin-none" "$W/bin-noproc" "$W/bin-bad"
R=$W/r
TAG=aossectest-$RANDOM$RANDOM
LISTENER=
LIST_SOCKPID=; LIST_SOCKCWD=      # the listener of shell-list.sh and the folder it runs in
stop_listener() { [ -n "$1" ] && [ "$(readlink "/proc/$1/cwd" 2>/dev/null)" = "$2" ] && kill "$1" 2>/dev/null; }      # only by our pid, in our folder
trap 'stop_listener "$LIST_SOCKPID" "$LIST_SOCKCWD"; stop_listener "$LISTENER" "$W/sib"; aos-shutdown "$R" >/dev/null 2>&1
  rm -f "$W/big" "$W"/work/big; true' EXIT
chk() { if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
nochk() { if printf '%s' "$3" | grep -Eq "$2"; then fail=$((fail+1)); echo "FAIL $1"; printf '  unwanted /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; else pass=$((pass+1)); echo "PASS $1"; fi; }
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want: %s\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
R=$(realpath "$R")
FAKE=$H/lib/llm/fake-llm
cp -a "$H/src/fsm-text" "$W/srcagent/fsm-text"      # the source folder lives outside $AOS_HOME, as a real one does

# a socket of a sibling (what W's .sock is in the live list): made outside, listed read only for the agent, so the outer box sees it
(cd "$W/sib" && exec python3 -I -c '
import os, socket, sys
s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1] + "/.sock"); s.listen(5)
while True:
    c, _ = s.accept(); c.close()' "$W/sib" >/dev/null 2>&1 </dev/null) &
LISTENER=$!
for _ in $(seq 50); do [ -S "$W/sib/.sock" ] && break; sleep 0.1; done
echo "secret" > "$W/door/letter"

start() {   # start NAME CWD LIST-OR-EMPTY -> the agent's endpoint; the fake llm, the shell and list_dir tools
  local n=$1 k i
  if [ -n "$3" ]; then echo "$3" > "$W/$n.json"; k=$(aos req "$R" kernel exec --name "$n" --log log --cwd "$2" ${START_ENV:+--env "$START_ENV"} --ns "$W/$n.json" "$W/srcagent/fsm-text" 2>&1)
  else k=$(aos req "$R" kernel exec --name "$n" --log log --cwd "$2" ${START_ENV:+--env "$START_ENV"} "$W/srcagent/fsm-text" 2>&1); fi
  [ "$k" = "$n" ] || { echo "start $n: $k" >&2; return 1; }
  for i in $(seq 100); do aos req "$R/kernel/procs/$n" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$R/kernel/procs/$n" agent llm set "$FAKE" fake >/dev/null 2>&1
  aos req "$R/kernel/procs/$n" agent tools add "$H/tool/base/shell" >/dev/null 2>&1
  echo "$R/kernel/procs/$n"
}
LIST="{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\",\"$W/sib/.sock\"],\"rw\":[\"$W/work\",\"$W/door\"]},\"net\":\"off\",\"ps\":\"own\",\"env\":[\"PATH\",\"LANG\",\"AOS_HOME\"]}"
X=$(start boxed "$W/work" "$LIST") || { echo "FAIL start-boxed"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
call() {   # call X TOOL JSON: one tool call through the fake llm -> the tool result text ("tool results: ..." without the lead)
  local id; id=$(aos req "$1" agent say "use $2 $3") || return 1
  aos req "$1" agent listen "$id" 2>&1 | sed '1s/^tool results: //'
}
sh() {   # sh X CMD [TIMEOUT] -> the shell tool's output of CMD
  local j; j=$(python3 -I -c 'import json, sys
a = {"command": sys.argv[1]}
if len(sys.argv) > 2: a["timeout"] = int(sys.argv[2])
print(json.dumps(a))' "$2" $3)
  call "$1" shell "$j"
}
alive() { pgrep -f "$1" | wc -l; }

# 3.1 the boxed agent's shell: of the outer box the cwd, the listed ro and rw folders (no socks), a fresh /tmp, $AOS_HOME and sys
chk outer-sees-sock-and-door "\\.sock" "$(call "$X" list_dir "{\"path\":\"$W/sib\"}")"
chk outer-sees-door "letter" "$(call "$X" list_dir "{\"path\":\"$W/door\"}")"
chk instance-absent "No such file or directory" "$(sh "$X" 'ls -d "$AOS_AGENT_SELF" 2>&1')"
nochk instance-no-save-json "save.json" "$(sh "$X" 'ls "$AOS_AGENT_SELF" 2>&1')"
eq sibling-sock-source-absent "" "$(sh "$X" 'ls -A '"$W/sib"' 2>/dev/null; ls -d '"$W/srcagent/fsm-text"' 2>/dev/null; true' | grep -v '^exit:')"
chk door-seen "^secret$" "$(sh "$X" 'cat '"$W/door"'/letter; echo w > '"$W/door"'/from-shell')"
eq door-written-is-outside "w" "$(cat "$W/door/from-shell" 2>/dev/null)"
first=${W#"$HOME"/}; first=${first%%/*}
eq real-home-only-the-way-to-cwd "$first" "$(sh "$X" "ls -A $HOME" | grep -v '^exit:')"
chk home-is-tmp "^/tmp$" "$(sh "$X" 'echo $HOME; ls -A /tmp | wc -l; echo $TMPDIR' | head -1)"
eq tmp-empty-at-start "0" "$(sh "$X" 'ls -A /tmp | wc -l' | head -1)"
chk cwd-and-tmp-writable "^w$" "$(sh "$X" 'touch "$PWD/inbox" /tmp/t1 && echo w')"
eq cwd-file-is-outside "1" "$([ -e "$W/work/inbox" ] && echo 1 || echo 0)"
eq tmp-is-fresh-each-call "0" "$(sh "$X" 'ls -A /tmp | wc -l' | head -1)"
nochk tmp-not-the-agents-tmp "t1" "$(ls "$X/ns/tmp" 2>&1)"
chk usr-ro "Read-only file system" "$(sh "$X" 'touch /usr/x 2>&1')"
chk aos-home-ro "Read-only file system" "$(sh "$X" 'touch "$AOS_HOME/x" 2>&1')"
CONNECT=$(cat <<EOF
python3 -c "
import socket
s = socket.socket(socket.AF_UNIX)
s.connect('$W/sib/.sock')
print('connected')" 2>&1
EOF
)
out=$(sh "$X" "$CONNECT")
chk connect-sibling-sock-fails "(FileNotFoundError|No such file)" "$out"
nochk connect-sibling-sock-not-connected "^connected" "$out"
chk host-can-connect-the-sock "^ok$" "$(python3 -I -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); print("ok")' "$W/sib/.sock" 2>&1)"
out=$(sh "$X" 'aos req "$AOS_AGENT_SELF/agent" tools ls 2>&1; echo "rc=$?"')
chk aos-req-to-own-agent-fails "rc=[1-9]" "$out"
nochk aos-req-lists-no-tools "read_file|list_dir" "$out"
chk aos-env-only-the-kept "^AOS_AGENT_SELF=.*" "$(sh "$X" 'env | sort | grep ^AOS_ | head -3')"
nochk no-other-aos-env "AOS_(PROC|OBJ|LLM)" "$(sh "$X" 'env')"
chk no-new-userns "(Operation not permitted|No space left|unshare failed)" "$(sh "$X" 'unshare -U true 2>&1')"
chk own-pid-ns "disable-userns" "$(sh "$X" 'tr "\0" " " < /proc/1/cmdline')"
nochk proc-few-pids "^([1-9][0-9]|[1-9][0-9][0-9]+)$" "$(sh "$X" 'ls /proc | grep -c "^[0-9]"' | head -1)"
chk network-none "(unreachable|refused|not permitted|Cannot assign|Errno)" "$(sh "$X" 'python3 -c "import socket; socket.create_connection((\"127.0.0.1\", 9), 2)" 2>&1 | tail -1')"
inner_proc=$(sh "$X" 'ls /proc/self >/dev/null 2>&1 && echo proc-yes || echo proc-no' | head -1)
echo "NOTE inner /proc on this machine: $inner_proc (a fresh procfs is tried first; refused means none, never the outer one)"

# 3.2 python3 runs a script written into the cwd
chk python-script "^6 \\{\"a\": 1\\}$" "$(sh "$X" 'printf "import json, math\nprint(math.factorial(3), json.dumps({\"a\": 1}))\n" > s.py && python3 s.py')"

# 3.4 setsid and nohup children are gone after the call returns, and after a timeout
sh "$X" "setsid bash -c 'exec -a $TAG-a sleep 300' </dev/null >/dev/null 2>&1 & nohup bash -c 'exec -a $TAG-b sleep 300' </dev/null >/dev/null 2>&1 & sleep 0.3; echo started" >/dev/null
sleep 0.5; eq setsid-nohup-gone-after-return 0 "$(alive "$TAG-[ab] 300")"
out=$(sh "$X" "setsid bash -c 'exec -a $TAG-c sleep 300' </dev/null >/dev/null 2>&1 & nohup bash -c 'exec -a $TAG-d sleep 300' </dev/null >/dev/null 2>&1 & sleep 100" 4)
chk setsid-timeout-said "timeout after 4 s" "$out"
sleep 0.5; eq setsid-nohup-gone-after-timeout 0 "$(alive "$TAG-[cd] 300")"

# 3.5 fork bombs end at the timeout and leave nothing; forks outside are not held back
for kind in bash python; do
  if [ $kind = bash ]; then cmd=":(){ : $TAG|:& }; : ; sleep 60"
  else cmd="python3 -c \"
import os, time
# $TAG
while True:
    try:
        if os.fork() == 0:
            time.sleep(60)
    except OSError:
        time.sleep(1)\""; fi
  ( sleep 3; for _ in $(seq 100); do /bin/true & done; wait; echo "$?" > "$W/forks.rc" ) &
  fp=$!
  out=$(sh "$X" "$cmd" 6); wait $fp
  chk "$kind-bomb-ended-at-timeout" "timeout after 6 s" "$out"
  eq "$kind-100-forks-outside-ok" 0 "$(cat "$W/forks.rc")"
  for _ in $(seq 20); do [ "$(alive "$TAG")" = 0 ] && break; sleep 0.5; done
  eq "$kind-bomb-nothing-left" 0 "$(alive "$TAG")"
  chk "$kind-agent-still-answers" "^alive" "$(sh "$X" 'echo alive')"
done

# 3.7 planted json.py, sitecustomize.py and programs named python3, aos, bash in the cwd: no outer code runs one (tools, a round, the mail hook)
PLANT=$(cat <<'EOF'
for m in json sitecustomize aos_path; do printf 'open("MARK-%s", "w").write(open("/proc/self/cmdline").read().replace(chr(0), " "))\n' $m > $m.py; done
for p in python3 aos bash; do printf '#!/bin/sh\ntouch "%s/MARK-%s"\n' "$PWD" $p > $p; chmod +x $p; done
echo planted
EOF
)
sh "$X" "$PLANT" >/dev/null
call "$X" list_dir "{\"path\":\"$W/work\"}" >/dev/null; call "$X" read_file "{\"path\":\"$W/work/inbox\"}" >/dev/null; call "$X" now '{}' >/dev/null
sh "$X" 'echo again' >/dev/null
echo body | aos req "$X" agent mail send --keep --to "$X" selfmail >/dev/null 2>&1
for _ in $(seq 60); do [ "$(aos req "$X" agent history ls -a 2>/dev/null | grep -c 'new mail\|selfmail')" -gt 0 ] && break; sleep 0.2; done
sleep 1
eq planted-nothing-ran "" "$(ls "$W/work" | grep '^MARK-' | tr '\n' ' ' | sed 's/ $//')"
eq planted-files-are-there "1" "$([ -x "$W/work/aos" ] && [ -f "$W/work/json.py" ] && echo 1 || echo 0)"

# 3.9 RLIMIT_FSIZE: dd of 2 GiB into the cwd is stopped at 1 GiB
out=$(sh "$X" 'dd if=/dev/zero of=big bs=1M count=2048 2>&1; echo "rc=$?"; ls -l big | cut -d" " -f5' 40)
chk big-file-stopped "(File size limit|rc=1[0-9][0-9])" "$out"
eq big-file-at-most-1GiB "1" "$([ "$(stat -c %s "$W/work/big" 2>/dev/null || echo 0)" -le 1073741824 ] && echo 1 || echo 0)"
rm -f "$W/work/big"

# 3.12 a Windows .exe cannot run inside
CMDEXE=/mnt/c/Windows/System32/cmd.exe
if [ -e "$CMDEXE" ]; then
  out=$(sh "$X" "$CMDEXE /c echo winhi 2>&1; echo \"rc=\$?\"")
  nochk exe-did-not-run "^winhi" "$out"
  chk exe-refused "(No such file|not found|rc=1[0-9][0-9]?)" "$out"
else echo "NOTE exe case skipped: no $CMDEXE on this machine (no PASS counted)"; fi

# 3.6 a memory hog dies, the agent lives, answers the next round and is told why (a list with mem needs a cgroup for this account)
MLIST="{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\"],\"rw\":[\"$W/mem\"]},\"net\":\"off\",\"ps\":\"own\",\"mem\":\"128M\",\"env\":[\"PATH\",\"LANG\",\"AOS_HOME\"]}"
HOG=$(cat <<'EOF'
python3 -c '
b = []
for i in range(12):      # at most 192 MB, every page touched
    b.append(b"x" * (16 << 20))' 2>&1; r=$?; echo "rc=$r"; exit $r
EOF
)
if XM=$(start memagent "$W/mem" "$MLIST" 2>"$W/mem.err") && aos req "$XM" agent status >/dev/null 2>&1; then
  out=$(sh "$XM" "$HOG" 60)
  chk hog-killed "(Killed|rc=137|killed by signal 9)" "$out"
  chk hog-boxed-note "\[note\] .*probably killed.*memory limit \(\"mem\": \"128M\"\)" "$out"
  eq hog-agent-alive "1" "$(aos req "$XM" agent status >/dev/null 2>&1 && echo 1 || echo 0)"
  chk hog-next-round-answers "^alive" "$(sh "$XM" 'echo alive')"
else echo "NOTE mem case skipped: $(head -c 200 "$W/mem.err") (no PASS counted)"; fi
if XL=$(start limagent "$W/mem" '{"mem":"128M"}' 2>"$W/lim.err") && aos req "$XL" agent status >/dev/null 2>&1; then
  out=$(sh "$XL" "$HOG" 60)
  chk hog-limit-only-note "\[note\] 1 program was killed .*memory limit of 128M " "$out"
  out=$(sh "$XL" 'echo ok')
  chk limit-only-echo-runs "^ok" "$out"
  nochk limit-only-echo-no-note "\[note\]" "$out"
else echo "NOTE mem limit-only case skipped: $(head -c 200 "$W/lim.err") (no PASS counted)"; fi

# 3.10 an agent that is not shut in: shell as before (own HOME, its instance visible, writes outside the cwd)
XP=$(start plain "$W/plain" "") || echo "FAIL start-plain"
out=$(sh "$XP" 'echo "home=$HOME"; ls "$AOS_AGENT_SELF" | head -3; touch '"$W"'/outside-marker && echo wrote-outside')
chk plain-home-is-real "home=$HOME" "$out"
chk plain-sees-instance "agent" "$out"
chk plain-writes-outside "wrote-outside" "$out"
eq plain-marker-there 1 "$([ -e "$W/outside-marker" ] && echo 1 || echo 0)"

# 3.3 the box cannot be made: shell says why and runs nothing (the tool run by hand, as a shut-in agent: its instance holds ns/list.json)
mkdir -p "$W/fakeP/ns"; echo '{}' > "$W/fakeP/ns/list.json"
PY=$(command -v python3); BW=$(command -v bwrap)
printf '#!/bin/sh\ncase "$*" in *--proc*) echo "bwrap: Can'"'"'t mount proc on /newroot/proc: Operation not permitted" >&2; exit 1;; esac\nexec %s "$@"\n' "$BW" > "$W/bin-noproc/bwrap"
printf '#!/bin/sh\necho "bwrap: setting up uid map: Permission denied" >&2\nexit 1\n' > "$W/bin-bad/bwrap"
chmod +x "$W/bin-noproc/bwrap" "$W/bin-bad/bwrap";
direct() {   # direct BINDIR COMMAND: the shell tool, started as the agent would (clean env, in $W/direct), with BINDIR (then /usr/bin:/bin without bwrap's own folder when none) as PATH
  local pth=$1; shift
  ( cd "$W/direct" && printf '{"command": %s}' "$(python3 -I -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$1")" |
    env -i PATH="$pth" LANG=C.UTF-8 AOS_HOME="$H" AOS_AGENT_SELF="$W/fakeP" "$PY" "$H/tool/base/shell/.exec"; echo "tool-rc=$?" )
}
rm -f "$W/direct/ran"
out=$(direct "$W/bin-none" "touch $W/direct/ran; echo ran")
chk no-bwrap-refuses "shell: error: BoxFailed.*no bwrap.*nothing was run" "$out"
chk no-bwrap-rc "tool-rc=[1-9]" "$out"
eq no-bwrap-did-not-run 0 "$([ -e "$W/direct/ran" ] && echo 1 || echo 0)"
out=$(direct "$W/bin-bad:/usr/bin:/bin" "touch $W/direct/ran; echo ran")
chk bad-bwrap-refuses "BoxFailed.*cannot make the box.*uid map.*nothing was run" "$out"
eq bad-bwrap-did-not-run 0 "$([ -e "$W/direct/ran" ] && echo 1 || echo 0)"
out=$(direct "$W/bin-noproc:/usr/bin:/bin" 'ls /proc 2>&1 | head -2; ls / | tr "\n" " "; echo; echo ran')
chk no-proc-falls-back-runs "^ran" "$(printf '%s' "$out" | grep '^ran')"
chk no-proc-none-given "(No such file|cannot access)" "$out"
nochk no-proc-not-outer "^[0-9]+$" "$out"
out=$(direct "$W/bin-noproc:/usr/bin:/bin" 'ls $AOS_AGENT_SELF 2>&1 | head -1; touch /etc/x 2>&1 | head -1; touch /tmp/x && echo tmp-ok')
chk no-proc-still-boxed "(No such file|Read-only)" "$out"
chk no-proc-tmp-ok "tmp-ok" "$out"
out=$(direct "/usr/bin:/bin" "cd /; echo ran")
chk plain-direct-runs-in-box "^ran" "$out"
. "$HERE/shell-list.sh"
finish
