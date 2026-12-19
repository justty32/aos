# test-tree-proc.sh: the tree test of tg as a proc: refused while an out-of-tree serve runs, old state taken over once, the proc's words, and back after the tree restarts.
# Sourced by test-tree.sh (its variables and helpers set); not run alone. tree_restart runs last.
echo "== the proc: the switch from an out-of-tree serve"
mkdir -p "$U/tg"; printf '{"floor": 0, "done": [], "first": {}, "bad": {}}\n' > "$U/tg/seen.json"
printf '%s\n' '{"message_id": 1, "kind": "tg", "at": "old"}' > "$U/tg/sent.jsonl"; echo "2026-12-19T00:00:00Z old-marker" > "$U/tg/log"
( exec -a tg python3 -c 'import time; time.sleep(60)' serve ) & OLDPID=$!; echo "$OLDPID" > "$U/tg/serve.pid"; sleep 0.5
rc() { local want=$1; shift; "$@" > "$D/rc.out" 2>&1; [ $? -eq "$want" ]; }
said() { grep -qF -- "$1" "$D/rc.out"; }
ok "tg-up serve: refused while the old serve runs" rc 2 "$UP" serve --root "$R";   ok "  says so" said "still runs on $U/tg"
red "tg-up serve (wrong: started)" rc 0 "$UP" serve --root "$R"
ok "kernel exec: the proc refuses too" eval "! aos req '$U' kernel exec --name tg --log log '$AOS_HOME/src/tg' > '$D/rc.out' 2>&1"
ok "  and says why" said "out-of-tree tg serve (pid $OLDPID) still runs"
ok "tg-up stop: the old serve killed" rc 0 "$UP" stop --root "$R";   ok "  gone" waitfor 5 eval "! kill -0 $OLDPID 2>/dev/null"
OP=$OLDPID; OLDPID=
ok "tg-up serve: started" rc 0 "$UP" serve --root "$R";   ok "  running" waitfor 10 eval "[ \"\$(head -n1 '$P/state' 2>/dev/null)\" = running ]"
ok "old state taken over once" waitfor 5 grep -qF "state: taken over from $U/tg once: seen.json sent.jsonl log" "$ST/log"
ok "  the old log goes on" grep -qF "old-marker" "$ST/log";   ok "  files 0600" eq "$(stat -c %a "$ST/seen.json")" 600
red "  (wrong) the old serve.pid taken" grep -qx "$OP" "$ST/serve.pid"
ok "tg-up serve again: kept" rc 0 "$UP" serve --root "$R";   ok "  says running (kept)" said "tg: running (kept)"
echo "== the proc's words"
ok "state: running" eq "$(aos req "$P" state | head -n1)" running;   ok "status: the same" eq "$(aos req "$P" status | head -n1)" running
ok "help lists ctl stop, state, log, tg" eval "aos req '$P' help | cut -f1 | tr '\n' ' ' | grep -q 'ctl stop state status log tg help'"
ok "tg help: line and line names" eval "aos req '$P' tg help | cut -f1 | grep -qx 'line names'"
ok "tg line: butler" eq "$(aos req "$P" tg line)" butler;   red "tg line (wrong)" eq "$(aos req "$P" tg line)" repo-aos/opus
ok "tg line names" eq "$(aos req "$P" tg line names | cut -f1 | tr '\n' ' ')" "lab/opus repo-aos/argon repo-aos/opus "
ok "tg line connect: refused here (exit 2)" rc 2 aos req "$P" tg line connect opus;   ok "unknown word: exit 2" rc 2 aos req "$P" frob
ok "log: the bridge's lines" eval "aos req '$P' log | grep -q 'tg: up: $P'";   ok "  and its own" eval "aos req '$P' log | grep -q 'tg: start (pid'"
ok ".decl: x.json and tg.json" test -s "$P/.decl/x.json" -a -s "$P/.decl/tg.json"
ok "tg-up check: the proc and its line" eval "'$UP' check --root '$R' | grep -qx 'tg proc: running ($P)'"
ok "  no old serve" eval "'$UP' check --root '$R' | grep -qx 'out-of-tree serve: not running'"
ok "src/tg help: one row" eval "'$AOS_HOME/src/tg/.exec' help | grep -q '^(no words)'";   ok "src/tg/.decl written" test -s "$AOS_HOME/src/tg/.decl"

kstatus() { aos req "$U" kernel ls -j | python3 -c 'import json, sys
print(" ".join(d["status"] for d in map(json.loads, sys.stdin) if d.get("id") == "tg"))'; }
tree_restart() {
  echo "== the proc stops and comes back with the tree"
  K=$(sent_n); ok "ctl stop: exit 0" rc 0 aos req "$P" ctl stop
  ok "  its state file goes" waitfor 10 test ! -e "$P/state";   ok "  kernel ls: stopped" eq "$(kstatus)" stopped
  ok "  logged" grep -q "tg: stopping" "$P/log";   red "  (wrong) still running" test -e "$P/state"
  x "$U" kernel start tg; waitfor 10 test -S "$P/.sock"
  aos-shutdown "$R" > /dev/null 2>&1; ok "tree down: the proc too" waitfor 15 test ! -e "$P/state"
  aos-boot "$R" > /dev/null; ok "tree up: the proc again" waitfor 20 eval "[ \"\$(head -n1 '$P/state' 2>/dev/null)\" = running ]"
  K=$(sent_n); push "/who"; ok "  and answers on Telegram" waitfor 15 has "現在接的是管家" "$K"
}
