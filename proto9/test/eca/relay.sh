#!/usr/bin/env bash
# relay.sh: harness eca-relay: "eca open -a" relayed to a person's terminal (a private tmux server) on real ecas (stub claude, never a real CLI), eca quota, older agents.
# relay-cases.sh (sourced): the hostile cases, usage, refusals. Without bwrap only the agent not shut in is run. Boots <work>/eca-relay/r.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-relay "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/work"; W=$(realpath "$W")
R= R2= SRV= TM=aosrelay$$
trap '[ -n "$SRV" ] && kill "$SRV" 2>/dev/null; tmux -L $TM kill-server 2>/dev/null; rm -f "${TMUX_TMPDIR:-/tmp}/tmux-$(id -u)/$TM"
  for k in "$R" "$R2"; do [ -n "$k" ] && aos-shutdown "$k" >/dev/null 2>&1; done' EXIT
ok() { if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$3" | tail -n 30 | sed 's/^/  | /'; fi; }

u=$(python3 "$HERE/relay-unit.py" "$H" 2>&1); ok unit $? "$u"
while IFS= read -r l; do      # a hostile agent played by a script: its own PASS and FAIL lines
  echo "$l"
  case $l in "PASS "*) pass=$((pass+1));; "FAIL "*) fail=$((fail+1));; esac
done < <(python3 "$HERE/relay-hostile.py" "$H" "$W" 2>&1 || echo "FAIL hostile")

# the person's terminal: a shell in a pane of a tmux server of our own
T() { tmux -L $TM -f /dev/null "$@"; }
pane() { T capture-pane -p -J -S - -t t 2>&1; }
new_term() { T kill-server 2>/dev/null; sleep 0.2; T new-session -d -s t -x 200 -y 40 'bash --norc --noprofile'; }
typ() { T send-keys -t t -l -- "$1"; T send-keys -t t Enter; }
run() {   # run CMD: CMD in that shell, stty before and after, its exit code
  printf 'stty -g > %s\n%s\necho "ended rc=$?"\nstty -g > %s\ncmp -s %s %s && echo STTY-SAME\necho DONE\n' "$W/s1" "$1" "$W/s2" "$W/s1" "$W/s2" > "$W/cmd.sh"
  new_term; typ ". $W/cmd.sh"
}
waitp() { local i; for i in $(seq 150); do pane | grep -q -- "$1" && return 0; sleep 0.2; done; return 1; }
waitf() { local i; for i in $(seq 100); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }
leave() { sleep 0.3; T send-keys -t t 'C-]'; sleep 0.2; T send-keys -t t d; }
ended() {   # ended NAME 0|nz|any: the command is over with that code and the terminal is as it was
  waitp '^DONE$'; local got; got=$(pane)
  case $2 in 0) printf '%s\n' "$got" | grep -q '^ended rc=0$';; nz) printf '%s\n' "$got" | grep -q '^ended rc=[1-9]';;
             any) printf '%s\n' "$got" | grep -q '^ended rc=';; esac
  ok "$1-rc" $? "$got"
  printf '%s\n' "$got" | grep -q '^STTY-SAME$'; ok "$1-stty" $? "$got"
}
screen_of() { echo aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$1"); }
screen() { aos req "$1" eca peek status 2>&1 | grep -Eq "screen:? +$2"; }
flow() {   # flow TAG X CMD: opens and shows, typed words reach the CLI, a resize reaches it, Ctrl-] d leaves with 0, the screen stays
  run "$3"
  waitp 'stub screen size 39x200'; ok "$1-shows" $? "$(pane)"
  T send-keys -t t -l "hello-$1"; T send-keys -t t Enter
  waitp "got:hello-$1"; ok "$1-typed" $? "$(pane)"
  T resize-window -t t -x 150 -y 35
  waitp 'stub screen size 34x150'; ok "$1-resize" $? "$(pane)"
  leave; ended "$1" 0
  pane | grep -qF "[left the screen of $2; it stays open]"; ok "$1-says-left" $? "$(pane)"
  screen "$2" open; ok "$1-stays-open" $? "$(aos req "$2" eca peek status 2>&1)"
}

cp "$HERE/relay-stub.py" "$W/stub/claude"; chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH"
boot=$(aos-boot "$W/r" 2>&1) || { ok boot 1 "$boot"; finish; exit 1; }
R=$(realpath "$W/r")
start() {   # start KERNEL NAME [kernel exec flags]: an eca, waited for
  local k=$1 n=$2 i got; shift 2
  got=$(aos req "$k" kernel exec --name "$n" --log log --cwd "$W/work" "$@" "$H/src/eca-claude" 2>&1)
  for i in $(seq 100); do aos req "$k/kernel/procs/$n" agent status >/dev/null 2>&1 && return 0; sleep 0.1; done
  ok "start-$n" 1 "$got"; return 1
}
start "$R" plain || { finish; exit 1; }
N=$R/kernel/procs/plain
BOX=
if command -v bwrap >/dev/null; then
  env='"env":["PATH","LANG","AOS_HOME"]'
  printf '{"fs":{"rest":"hidden","ro":["sys","%s"],"rw":["%s"]},"net":"off",%s}\n' "$W/stub" "$W/work" "$env" > "$W/hidden.json"
  printf '{"fs":{"rest":"ro"},%s}\n' "$env" > "$W/ro.json"
  printf '{"mem":"2G",%s}\n' "$env" > "$W/mem.json"      # no fs: shut in all the same, so relayed
  LONG=$(printf 'l%.0s' $(seq 60))
  start "$R" boxed --ns "$W/hidden.json" && start "$R" ro --ns "$W/ro.json" && start "$R" "$LONG" --ns "$W/hidden.json" \
    && start "$R" memo --ns "$W/mem.json" && BOX=1
  B=$R/kernel/procs/boxed; O=$R/kernel/procs/ro; L=$R/kernel/procs/$LONG
else
  echo "NOTE the shut-in half is skipped: no bwrap (no PASS counted)"
fi

# a TERM this machine does not know; text typed in one write with the leave keys still arrives
run "TERM=xterm-nosuch aos call $N eca open -a"; waitp 'stub screen'; T send-keys -t t -l "$(printf 'last-words\r\035d')"; ended unknown-term 0
aos req "$N" eca open >/dev/null 2>&1; run "aos call $N eca open -a"; waitp 'got:last-words'; ok last-words-arrive $? "$(pane)"; leave; ended last-words 0

for x in plain ${BOX:+boxed ro}; do d=$R/kernel/procs/$x
  flow "$x-call" "$d" "aos call $d eca open -a"
  flow "$x-exec" "$d" "aos exec $d eca open -a"
  flow "$x-cwd" "$d" "(cd $d && aos call eca open -a)"
done
if [ -n "$BOX" ]; then
  flow mem-only "$R/kernel/procs/memo" "aos call $R/kernel/procs/memo eca open -a"
  [ "${#L}" -gt 108 ]; ok long-is-long $? "$L"
  flow long "$L" "aos call $L eca open -a"
fi

# the person's own first leave key: the screen's prefix is the same, and Ctrl-] is a key like any other
keyflow() {   # keyflow TAG X
  local S; S=$(screen_of "$2")
  run "AOS_ECA_LEAVE_KEY=C-a aos call $2 eca open -a"; waitp 'stub screen'
  waitp 'detach: Ctrl-A d'; ok "$1-status-says" $? "$(pane)"
  sleep 0.3; T send-keys -t t 'C-]'; sleep 0.2; T send-keys -t t d; T send-keys -t t -l "$1-zz"; T send-keys -t t Enter
  waitp "got:d$1-zz"; ok "$1-ctrl-bracket-reaches-the-cli" $? "$(pane)"
  ! pane | grep -q '^ended rc='; ok "$1-ctrl-bracket-stays" $? "$(pane)"
  sleep 0.3; T send-keys -t t C-a; sleep 0.2; T send-keys -t t d; ended "$1-leaves" 0
  run "aos call $2 eca open -a"; waitp 'stub screen'; waitp 'detach: Ctrl-\] d'; ok "$1-default-again" $? "$(pane)"
  leave; ended "$1-default" 0
}
keyflow key-plain "$N"
if [ -n "$BOX" ]; then keyflow key-boxed "$B"; fi
aos req "$N" eca close >/dev/null 2>&1
run "AOS_ECA_LEAVE_KEY=C-h aos call $N eca open -a"; ended bad-key nz
pane | grep -q '^ended rc=2$' && [ "$(pane | grep -c "^eca open -a: AOS_ECA_LEAVE_KEY='C-h' is not a leave key: .*nothing opened$")" = 1 ]; ok bad-key-line $? "$(pane)"
screen "$N" closed; ok bad-key-nothing-opened $? "$(aos req "$N" eca peek status 2>&1)"
got=$(aos req "$N" eca tty 24 80 xterm C-h 2>&1); [ $? = 2 ] && printf '%s' "$got" | grep -qF '[<key>]'; ok tty-bad-key-2 $? "$got"
got=$(aos req "$N" eca tty 24 80 xterm C-a 2>&1); [ $? = 1 ]; ok tty-key-no-screen-1 $? "$got"
aos req "$N" eca open >/dev/null 2>&1      # the cases after this use its screen
drawn() { tmux -L "$(screen_of "$1")" capture-pane -p 2>&1 | grep -q '^? for shortcuts'; }      # the CLI has drawn its input box: eca quota rightly refuses before that
for i in $(seq 100); do drawn "$N" && break; sleep 0.1; done
drawn "$N"; ok screen-drawn $? "$(tmux -L "$(screen_of "$N")" capture-pane -p 2>&1)"

. "$HERE/relay-cases.sh"
