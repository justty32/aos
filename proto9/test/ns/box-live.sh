# box-live.sh: part 2 of harness ns-box, sourced by box.sh: eca open -a and eca open on real ecas, one shut in and one not (a stub claude, never a real CLI).
# ---- part 2: real ecas, one shut in (rest hidden) and one not ----
command -v bwrap >/dev/null || { echo "NOTE part 2 skipped: no bwrap (no PASS counted)"; finish; exit; }
cat > "$W/stub/claude" <<'PY'
#!/usr/bin/env python3
# stub claude (never a real CLI): a screen that stays.
import time
print('stub screen', flush=True)
while True:
    time.sleep(1)
PY
chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH"
R=$W/r
out=$(aos-boot "$R" 2>&1) || { R=; ok boot 1 "$out"; finish; exit 1; }
R=$(realpath "$R")
printf '{"fs":{"rest":"hidden","ro":["sys","%s"],"rw":["%s"]},"env":["PATH","LANG","AOS_HOME"]}\n' "$W/stub" "$W/work" > "$W/list.json"
start() {   # start NAME [kernel exec flags]: an eca, waited for
  local n=$1 i got; shift
  got=$(aos req "$R" kernel exec --name "$n" --log log --cwd "$W/work" "$@" "$H/src/eca-claude" 2>&1)
  for i in $(seq 100); do aos req "$R/kernel/procs/$n" agent status >/dev/null 2>&1 && return 0; sleep 0.1; done
  ok "start-$n" 1 "$got"; return 1
}
start boxed --ns "$W/list.json" && start plain || { finish; exit 1; }
B=$R/kernel/procs/boxed; N=$R/kernel/procs/plain
closed() { local s; s=$(aos req "$1" eca peek status 2>&1); printf '%s' "$s" | grep -Eq 'screen:? +closed'; ok "$2" $? "$s"; }
for x in boxed plain; do d=$R/kernel/procs/$x
  f "$x-no-tty" 2 "attaches this terminal" aos call "$d" eca open -a
  closed "$d" "$x-no-tty-nothing-opened"
done
t boxed-peek-same 0 "$(aos req "$B" eca peek status 2>&1)" "" aos call "$B" eca peek status
tm() { tmux -L $TM -f /dev/null "$@"; }
onterm() {   # a new server each time; a new-session can reach the one still going away, so it is asked again
  local i
  tm kill-server 2>/dev/null
  for i in $(seq 20); do
    tm new-session -d -s t -x 250 -y 40 "aos call $1 eca open -a; echo \"ended rc=\$?\"; sleep 60" 2>/dev/null
    sleep 0.2; tm has-session -t t 2>/dev/null && return
  done
}
pane() { tm capture-pane -p -J -S - -t t 2>&1; }
ended() { local i; for i in $(seq 150); do pane | grep -q 'ended rc=' && return; sleep 0.2; done; }

# what a terminal gets from a shut-in agent (rest hidden, rest open, only mem): its screen, relayed
relayed_on_terminal() {   # relayed_on_terminal NAME
  local d=$R/kernel/procs/$1
  onterm "$d"
  for _ in $(seq 150); do pane | grep -q 'stub screen' && break; pane | grep -q 'ended rc=' && break; sleep 0.2; done
  pane | grep -q 'stub screen'; ok "$1-tty-attached" $? "$(pane)"
  sleep 0.5; tm send-keys -t t C-]; sleep 0.2; tm send-keys -t t d; ended
  pane | grep -q '^ended rc=0$'; ok "$1-tty-detach-0" $? "$(pane)"
}
relayed_on_terminal boxed
echo '{"fs":{"rest":"open"}}' > "$W/open.json"; echo '{"mem":"768M"}' > "$W/mem.json"
start shared --ns "$W/open.json" && relayed_on_terminal shared
if got=$(aos req "$R" kernel exec --name memonly --log log --cwd "$W/work" --ns "$W/mem.json" "$H/src/eca-claude" 2>&1); then
  for _ in $(seq 100); do aos req "$R/kernel/procs/memonly" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  relayed_on_terminal memonly
else echo "NOTE mem case skipped: $got (no PASS counted)"; fi

S=aos-eca-$(python3 -c 'import hashlib,sys; print(hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$N")
onterm "$N"
for _ in $(seq 150); do [ -n "$(tmux -L "$S" list-clients 2>/dev/null)" ] && break; pane | grep -q 'ended rc=' && break; sleep 0.2; done
got=$(tmux -L "$S" list-clients 2>&1); [ -n "$(tmux -L "$S" list-clients 2>/dev/null)" ]; ok plain-tty-attached $? "$got
$(pane)"
sleep 0.5; tm send-keys -t t C-]; sleep 0.2; tm send-keys -t t d; ended
pane | grep -q '^ended rc=0$'; ok plain-tty-detach-0 $? "$(pane)"
tm kill-server 2>/dev/null
for x in boxed plain; do d=$R/kernel/procs/$x
  got=$(aos req "$d" eca open 2>&1); printf '%s\n' "$got" | grep -qxF "attach: aos call $d eca open -a"; ok "$x-open-says-attach" $? "$got"
done
aos req "$B" eca close >/dev/null 2>&1
finish
