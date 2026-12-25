# relay-cases.sh: part 2 of harness eca-relay, sourced by relay.sh: aos-eca-usage, older agents, an unwritable tmux folder, and what a hostile agent shut in can try.

# ---- aos-eca-usage: the agent reads its own panel ----
WIN='"windows": [{"title": "Current session", "used_pct": 12, "left_pct": 88, "resets": "5pm (Asia/Taipei)"}, '
WIN+='{"title": "Current week", "used_pct": 34, "left_pct": 66, "resets": "Dec 30"}], "complete": true}'
for x in plain ${BOX:+boxed ro}; do d=$R/kernel/procs/$x
  got=$(aos-eca-usage -t 10 "$d" 2>"$W/.err"); rc=$?
  [ $rc = 0 ] && printf '%s' "$got" | grep -qF -- "$WIN"; ok "usage-$x" $? "rc=$rc $got $(cat "$W/.err")"
done
touch "$W/stub/nopanel"
aos-eca-usage -t 8 "$N" > "$W/u1" 2>&1 &
U1=$!
sleep 2.5
got=$(aos-eca-usage "$N" 2>&1); rc=$?
[ $rc = 1 ] && printf '%s' "$got" | grep -q '^error: another eca quota'; ok usage-second-refused $? "rc=$rc $got"
wait $U1; rc=$?
[ $rc = 4 ] && grep -q '^error: the usage panel did not show' "$W/u1"; ok usage-no-panel-4 $? "rc=$rc $(cat "$W/u1")"
aos-eca-usage -t 60 "$N" >/dev/null 2>&1 &      # a caller that goes away does not hold the next one off
U1=$!
sleep 3; kill -9 $U1; wait $U1 2>/dev/null; rm -f "$W/stub/nopanel"; sleep 2
got=$(aos-eca-usage -t 10 "$N" 2>&1); ok usage-after-caller-gone $? "$got"
got=$(aos-eca-usage -t inf "$N" 2>&1); [ $? = 2 ]; ok usage-t-over-2 $? "$got"
got=$(aos req "$N" eca quota -t 0 2>&1); [ $? = 2 ]; ok quota-bad-t $? "$got"

# ---- fake agents from an older aos, and one whose reply is not whole ----
F=$W/k/kernel/procs
mkdir -p "$F/old/ns" "$F/cut/ns" "$F/open" "$F/oldkey" "$F/oldmem/ns"; echo '{"fs":{}}' > "$F/old/ns/list.json"; echo '{"fs":{}}' > "$F/cut/ns/list.json"
echo '{"mem":"2G","ps":"own"}' > "$F/oldmem/ns/list.json"
for x in old cut open oldmem oldkey; do
  mkdir -p "$F/$x/eca"
  python3 -c 'import sys; h, x = sys.argv[1:]; sys.path.insert(0, h + "/lib/base"); import aos_mt
aos_mt.place_stub(x + "/eca", h + "/lib/agent/eca/eca-attach")' "$H" "$F/$x"
done
python3 "$HERE/relay-old.py" "$W" "old=$F/old" "cut=$F/cut" "open=$F/open" "oldmem=$F/oldmem" "oldkey=$F/oldkey" > "$W/old.log" 2>&1 &
SRV=$!
waitf "$W/old.ready" || ok old-server 1 "$(cat "$W/old.log")"
restart_line() {   # restart_line TAG NAME: an older agent shut in: the one line, exit 1, nothing but "eca tty" sent
  run "aos call $F/$2 eca open -a"; ended "$1" nz
  local want="eca open -a: the agent at $F/$2 was started by an older aos that cannot relay its screen, and it is shut in; stop it and start it again once"
  pane | grep -qxF "$want (aos req $W/k kernel kill $2, then kernel start $2); nothing opened"; ok "$1-restart-line" $? "$(pane)"
  pane | grep -q '^ended rc=1$'; ok "$1-exit-1" $? "$(pane)"
  [ "$(cat "$W/log.$2")" = "eca tty" ]; ok "$1-nothing-else-sent" $? "$(cat "$W/log.$2")"
}
restart_line old-boxed old
restart_line old-mem oldmem
run "aos call $F/open eca open -a"; ended old-open any
[ "$(cat "$W/log.open")" = "eca tty
eca open --yield" ]; ok old-open-goes-direct $? "$(cat "$W/log.open"; pane)"
run "AOS_ECA_LEAVE_KEY=C-a aos call $F/oldkey eca open -a"; ended old-key nz
pane | grep -q '^ended rc=1$' && [ "$(pane | grep -c 'was started by an older aos and takes only Ctrl-] (start it again once, or unset AOS_ECA_LEAVE_KEY)')" = 1 ] \
  && ! pane | grep -q '^usage:'; ok old-key-one-line $? "$(pane)"
pane | grep -q 'unset AOS_ECA_LEAVE_KEY); nothing opened'; ok old-key-nothing-opened $? "$(pane)"
[ "$(cat "$W/log.oldkey")" = "eca tty
eca tty 0 0 x" ]; ok old-key-no-open-sent $? "$(cat "$W/log.oldkey")"
got=$(aos-eca-usage "$F/old" 2>&1); rc=$?
[ $rc = 1 ] && [ "$got" = "error: the agent at $F/old was started by an older aos: start it again once; nothing typed" ]; ok usage-old $? "rc=$rc $got"
got=$(aos-eca-usage "$F/cut" 2>&1); rc=$?
[ $rc = 4 ] && [ "$(printf '%s\n' "$got" | wc -l)" = 1 ] && printf '%s' "$got" | grep -q '^error: .*keys may have been typed$'; ok usage-cut-4 $? "rc=$rc $got"
kill "$SRV" 2>/dev/null; SRV=
got=$(aos-eca-usage "$F/old" 2>&1); rc=$?
[ $rc = 1 ] && printf '%s' "$got" | grep -q '^error: no running agent .*nothing typed$'; ok usage-not-running $? "rc=$rc $got"

# ---- eca open with a tmux folder that cannot be written ----
mkdir "$W/tt"
if boot=$(TMUX_TMPDIR="$W/tt" aos-boot "$W/r2" 2>&1); then
  R2=$(realpath "$W/r2")
  if TMUX_TMPDIR="$W/tt" start "$R2" tt; then
    chmod 500 "$W/tt"
    got=$(aos req "$R2/kernel/procs/tt" eca open 2>&1); rc=$?
    [ $rc = 1 ] && [ "$got" = "error: eca open: $W/tt is not a writable folder, so tmux cannot make its socket there" ]
    ok tmpdir-unwritable $? "rc=$rc $got"
    chmod 700 "$W/tt"
  fi
else
  ok boot-r2 1 "$boot"
fi

[ -n "$BOX" ] || { finish; exit; }
# ---- hostile: what the agent shut in can make its tmux or its folder do ----
S=$(screen_of "$N")
aos req "$N" eca open >/dev/null 2>&1
lockcmd() { echo "!tmux set -g lock-command 'touch $W/work/ran-$1lock; touch $W/mark-$1lock'; tmux lock-client"; }
detcmd() { echo "!tmux detach-client -E 'touch $W/work/ran-$1detach; touch $W/mark-$1detach'"; }
# control: from a tmux attached straight from out here the same words do reach out here
run "tmux -L $S attach"; waitp 'stub screen'
typ "$(lockcmd ctl-)"; waitf "$W/mark-ctl-lock"; ok control-lock-marks $? "$(pane)"
typ "$(detcmd ctl-)"; waitf "$W/mark-ctl-detach"; ok control-detach-marks $? "$(pane)"
ended control any

run "aos call $B eca open -a"; waitp 'stub screen'
typ "$(lockcmd '')"; waitf "$W/work/ran-lock"; ok lock-ran-inside $? "$(pane)"
sleep 1; leave; ended lock 0
[ ! -e "$W/mark-lock" ]; ok lock-no-marker-outside $? "$W/mark-lock is there"
run "aos call $B eca open -a"; waitp 'stub screen'
typ "$(detcmd '')"; waitf "$W/work/ran-detach"; ok detach-ran-inside $? "$(pane)"
ended detach any
[ ! -e "$W/mark-detach" ]; ok detach-no-marker-outside $? "$W/mark-detach is there"

run "aos call $B eca open -a"; waitp 'stub screen'
typ "!tmux unbind -a -T prefix; tmux set -g prefix None; tmux bind -n C-] display gone; tmux bind -n d display gone && touch $W/work/unbound"
waitf "$W/work/unbound"; ok unbound-ran $? "$(pane)"
leave; ended unbound 0
aos req "$B" eca close >/dev/null 2>&1

aos req "$N" eca close >/dev/null 2>&1
mv "$B/.sock" "$B/.sock.kept"; ln -s "$N/.sock" "$B/.sock"
run "aos call $B eca open -a"; ended sock-link nz
pane | grep -q 'not followed'; ok sock-link-refused $? "$(pane)"
screen "$N" closed; ok sock-link-other-untouched $? "$(aos req "$N" eca peek status 2>&1)"
rm "$B/.sock"; mv "$B/.sock.kept" "$B/.sock"

run "aos call $B eca open -a"; waitp 'stub screen'
aos req "$B" ctl stop >/dev/null 2>&1
ended stopped nz
finish
