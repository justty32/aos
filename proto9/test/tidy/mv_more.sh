# mv_more.sh: part of mv.sh: (5) refusals that change nothing, (6) --dry and its script, (7) what the move relies on.
refused() {   # refused NAME WANT-REGEX CMD...
  local name=$1 want=$2 before out rc; shift 2
  before=$(snapshot); out=$("$@"); rc=$?
  chk "$name-exit" '^2$' "$rc"
  chk "$name-why" "aos-mv: refused: .*($want)" "$out"
  chk "$name-unchanged" '^same$' "$([ "$before" = "$(snapshot)" ] && echo same || echo changed)"
}
new_agent "$R" v
refused running 'is running; give --stop' M "$P/v" "$N/v2"
refused exists 'exists' M --stop "$P/v" "$N/b"
A "$P/v" agent say slow 8 >/dev/null
for i in $(seq 100); do A "$P/v" agent status | grep -q '^busy' && break; sleep 0.1; done
refused round 'in a round: .*/v is busy; .*aos req .*/v agent ctl pause' M --stop "$P/v" "$N/v2"
A "$P/v" agent ctl cancel >/dev/null
for i in $(seq 100); do A "$P/v" agent status | grep -q '^idle' && break; sleep 0.1; done
A "$P/v" agent timer add --name soon --after 30s -- "$H/tool/base/now/.exec" >/dev/null || die timer-soon failed
refused timer 'timer "soon" .* due in' M --stop "$P/v" "$N/v2"
A "$P/v" agent timer rm soon >/dev/null
refused inside 'the caller is at or under OLD' env AOS_AGENT_SELF="$P/v" timeout 300 bash -c '"$@" 2>&1' x "$MV" --outside "$W/outside" --stop "$P/v" "$N/v2"
A "$KN" kernel add "$P/s" >/dev/null || die add failed
refused added 'is an added entry' M --stop "$N/s" "$P/s2"
A "$KN" kernel rm s >/dev/null

if command -v tmux >/dev/null; then
  sn=$(python3 -I -c 'import hashlib,sys; print("aos-eca-" + hashlib.sha1(sys.argv[1].encode()).hexdigest()[:10])' "$P/v")
  tmux -L "$sn" new-session -d -s "$sn" 'sleep 60' || die screen "tmux did not start"
  refused screen 'a screen is open' M --stop "$P/v" "$N/v2"
  tmux -L "$sn" kill-server
fi
# Background work: a fsm-text agent has none, so its status file gets the line by hand (rewritten only when the status changes).
new_agent "$R" bgw
st=$P/bgw/agent/status
line="background: only background work left since 2000-01-01T00:00:00Z: 1 (shell $(printf 'x%.0s' $(seq 300))TAIL)"
echo "$line" >>"$st"
refused background 'bgw has background work.*"background: only .*xxx.*--wait SEC.*aos req .*/bgw eca close' M --stop "$P/bgw" "$N/bgw"
refused background-waited 'bgw has background work' M --stop --wait 2 "$P/bgw" "$N/bgw"
chk background-cut '^0$' "$(M --stop "$P/bgw" "$N/bgw" | grep -c TAIL)"
chk background-still-idle '^idle background: ' "$(head -1 "$st") $(grep '^background:' "$st")"
A "$P/bgw" agent ctl pause -t 600 >/dev/null || die pause-bgw failed
for i in $(seq 100); do [ "$(head -1 "$st")" = paused ] && break; sleep 0.1; done
grep -q '^background:' "$st" || echo "$line" >>"$st"
refused background-paused 'bgw has background work' M --stop "$P/bgw" "$N/bgw"
sed -i '/^background:/d' "$st"
chk background-gone '^0$' "$(M --stop --dry "$P/bgw" "$N/bgw" >/dev/null; echo $?)"
A "$P/bgw" agent ctl resume >/dev/null
for i in $(seq 100); do [ "$(head -1 "$st")" = idle ] && break; sleep 0.1; done
echo "$line" >>"$st"
{ sleep 3; sed -i '/^background:/d' "$st"; } &
t0=$SECONDS
out=$(M --stop --wait 60 "$P/bgw" "$N/bgw"); rc=$?
chk background-wait-exit '^0$' "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
chk background-wait-waited '^yes$' "$([ $((SECONDS - t0)) -ge 2 ] && [ $((SECONDS - t0)) -lt 50 ] && echo yes)"
wait $!
chk background-wait-moved '^gone there$' "$(has "$P/bgw") $(has "$N/bgw")"

new_agent "$R" wt      # --wait lets the round end, then moves
A "$P/wt" agent say slow 3 >/dev/null || die say-wt failed
for i in $(seq 100); do A "$P/wt" agent status | grep -q '^busy' && break; sleep 0.1; done
chk wait-busy '^busy' "$(A "$P/wt" agent status)"
out=$(M --stop --wait 60 "$P/wt" "$N/wt"); rc=$?
chk wait-exit '^0$' "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$N/wt"
chk wait-round-not-cut $'\tassistant\techo: slow 3' "$(A "$N/wt" agent history ls -a)"
A "$R" kernel exec --name ek "$H/src/eca-kernel" >/dev/null || die exec-ek failed
up "$P/ek"; chk queue-first-line '^running [^;]*waiting 0' "$(A "$P/ek" eca-kernel queue)"

new_agent "$R" d --log log --env FOO=sekret-value-77
before=$(snapshot)
timeout 300 "$MV" --outside "$W/outside" --stop --dry "$P/d" "$N/d2" >"$W/move.sh" 2>"$W/dry.err"; rc=$?
chk dry-exit '^0$' "$rc"
chk dry-unchanged '^same$' "$([ "$before" = "$(snapshot)" ] && echo same || echo changed)"
chk dry-no-value '^0$' "$(cat "$W/move.sh" "$W/dry.err" | grep -c sekret-value)"
chk dry-name 'FOO=\$\{MV_FOO:\?' "$(cat "$W/move.sh")"
out=$(MV_FOO=sekret-value-77 timeout 300 bash "$W/move.sh" 2>&1); rc=$?
chk script-exit '^0$' "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
chk script-moved '^gone there$' "$(has "$P/d") $(has "$N/d2")"
up "$N/d2"
chk script-env '"FOO": "sekret-value-77"' "$(entry "$KN" d2 env)"
out=$(M --stop "$N/d2" "$P/d"); rc=$?
chk back-exit '^0$' "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
chk back-moved '^there gone$' "$(has "$P/d") $(has "$N/d2")"
chk back-no-value '^0$' "$(printf '%s\n' "$out" | grep -c sekret-value)"
up "$P/d"; chk back-ask '^echo: home' "$(A "$P/d" agent ask home)"

A "$R" kernel exec --stopped --staging --name z.mv "$H/src/fsm-text" >/dev/null || die staging failed
chk staging-empty '^$' "$(ls -A "$P/z.mv")"
chk staging-is-folder '^yes$' "$([ -d "$P/z.mv" ] && [ ! -L "$P/z.mv" ] && echo yes)"
out=$(A "$R" kernel start z.mv); rc=$?
chk staging-no-start '^[1-9]' "$rc"
chk staging-no-start-why 'staging' "$out"
A "$R" kernel rm --kill z.mv >/dev/null
