# srv_link.sh: part of srv.sh: requests, llm calls, eca slots and letters through the links, on long and short paths; rm while named.
for r in eca-kernel api-proxy api-local; do
  s=$S/$r/.sock; chk "long-$r" '^yes$' "$([ ${#s} -gt 107 ] && echo yes || echo "${#s} bytes")"
  A "$S/$r" state >/dev/null; eq "state-$r" 0 "$?"
done
ln -s "$R" "$W/s"; s=$W/s/$PLACE/api-proxy/.sock; real=$(realpath -m "$s")
chk short-link-long-real '^yes$' "$([ ${#s} -lt 100 ] && [ ${#real} -gt 107 ] && echo yes || echo "${#s} and ${#real} bytes")"
A "$W/s/$PLACE/api-proxy" state >/dev/null; eq short-link-state 0 "$?"

llmline "$U" "$S/api-proxy"
chk ask-through '^echo: hello' "$(A "$U" agent ask hello)"
LEDGER=$N/api-proxy/llm/ledger/$(date -u +%F)
from() { tail -1 "$LEDGER" | python3 -I -c 'import json,sys; print(json.loads(sys.stdin.read())["from"])'; }
eq ledger-from "$U" "$(from)"
chk line-kept "\"$S/api-proxy\"" "$(words "$U")"
call() { printf '{"history":[{"role":"user","text":"x"}],"agent":"%s"}' "$1" | timeout 60 aos req "$S/api-proxy" llm call work 2>&1; }
echo "[{\"cost\":\"calls\",\"who\":\"$U\",\"per\":\"run\",\"max\":0,\"then\":\"refuse\"}]" >"$N/api-proxy/llm/limits.json"
out=$(call "$U"); eq limit-caller-exit 5 "$?"; chk limit-caller-line ": over limit 1 \\(calls $U run\\)" "$out"
out=$(call someone-else); eq limit-other-exit 0 "$?"; chk limit-other-answer 'echo: x' "$out"
rm "$N/api-proxy/llm/limits.json"

# rm while the llm line names the link; the printed command turns it back
before=$(readlink "$S/api-proxy"); out=$(SR rm api-proxy); eq rm-named-exit 1 "$?"
chk rm-named-hit "^llm	$U	agent/save.json#llm word" "$out"
eq rm-named-kept "$before" "$(readlink "$S/api-proxy")"
back=$(printf '%s\n' "$out" | sed -n 's/^turn them back first: //p')
chk back-run "^changed $U: " "$(eval "$back" 2>&1)"
chk back-words "\"$N/api-proxy\"" "$(words "$U")"
kept() {   # kept NAME CLASS: rm is refused for one hit of that class, with no command for llm lines
  local out rc; out=$(SR rm api-proxy); rc=$?
  eq "$1-exit" 1 "$rc"; chk "$1-hit" "^$2	" "$out"; eq "$1-no-back" 0 "$(printf '%s\n' "$out" | grep -c '^turn them back')"
  eq "$1-kept" "$before" "$(readlink "$S/api-proxy")"
}
echo "PROXY=$S/api-proxy" >"$W/outside/conf"; kept rm-outside hand; rm "$W/outside/conf"
echo "$S/api-proxy" >"$U/notes.conf"; kept rm-unknown unknown; rm "$U/notes.conf"
ln -s "$S/api-proxy" "$W/outside/peer"; kept rm-symlink link; rm "$W/outside/peer"
echo "see $S/api-proxy" >"$W/repo/readme.md"
chk rm-after '^removed ' "$(SR rm api-proxy)"
eq rm-gone 'gone there' "$([ -L "$S/api-proxy" ] && echo there || echo gone) $([ -d "$S" ] && echo there || echo gone)"
chk set-again '^set ' "$(SR set api-proxy "$N/api-proxy")"

# a dangling link an llm line names: no aos-refs command, the link is repointed first
ln -s "$(text gone)" "$S/dang"; llmline "$U" "$S/dang"
out=$(SR rm dang); eq dang-rm-exit 1 "$?"
chk dang-rm-hit "^llm	$U	" "$out"
chk dang-rm-says "^it leads nowhere: first repoint it: $TOOL --root $R set dang <the proc's path>$" "$out"
eq dang-rm-no-back 0 "$(printf '%s\n' "$out" | grep -c aos-refs)"
chk dang-set '^set ' "$(SR set dang "$N/api-proxy")"
back=$(SR rm dang | sed -n 's/^turn them back first: //p')
chk dang-back "^changed $U: " "$(eval "$back" 2>&1)"
chk dang-gone '^removed ' "$(SR rm dang)"
llmline "$U" "$S/api-proxy"

# a sub-kernel's link that a line above it names: rm with that kernel as --root still finds it
chk sub-set '^set ' "$("$TOOL" --root "$L" set sub "$N/api-proxy" 2>&1)"
llmline "$U" "$L/$PLACE/sub"
out=$("$TOOL" --root "$L" rm sub 2>&1); eq sub-rm-exit 1 "$?"
chk sub-rm-hit "^llm	$U	" "$out"
back=$(printf '%s\n' "$out" | sed -n 's/^turn them back first: //p')
chk sub-back "^changed $U: " "$(eval "$back" 2>&1)"
chk sub-rm-after '^removed ' "$("$TOOL" --root "$L" rm sub 2>&1)"
llmline "$U" "$S/api-proxy"

# an eca-llm line through the link: counted by the eca kernel, the caller by its own path
A "$C" agent llm set '$AOS_HOME/lib/agent/eca/eca-llm' pi --eca-kernel "$S/eca-kernel" >/dev/null || die llm-coder failed
waitfor grep -qF -- "$S/eca-kernel" "$C/agent/save.json" || die coder-saved "$(words "$C")"
: >"$W/pi-hold"
A "$C" agent say go >/dev/null || die say failed
waitfor test -e "$W/pi-running" || die stub-never-ran "$(tail -5 "$C/log")"
chk eca-llm-counted "held	[0-9]+	pi	turn	$C	" "$(queue "$N/eca-kernel")"
rm "$W/pi-hold"
waitfor qhas "$N/eca-kernel" '^running 0 ' || die eca-llm-end "$(queue "$N/eca-kernel")"
waitfor idle "$C" || die coder-busy "$(A "$C" agent status)"
chk eca-llm-answer '(^|[^a-z])ok($|[^a-z])' "$(A "$C" agent history ls -a)"

# aos-eca-run through the link: the slot file names the link; a limits row by the caller's path
hold() {   # hold FILE: a claude "CLI" of the coder that holds a slot through the link until FILE goes
  : >"$1"
  AOS_AGENT_SELF=$C aos-eca-run --eca-kernel "$S/eca-kernel" claude -- sh -c 'while [ -e "$0" ]; do sleep 0.2; done' "$1" >"$W/hold.out" 2>&1 &
  HP=$!
}
hold "$W/hold"
waitfor qhas "$N/eca-kernel" "held	.*	$C	" || die hold "$(cat "$W/hold.out")"
slot() { python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["state"], d["kernel"])' "$C/eca/slot"; }
waitfor sh -c "grep -q held '$C/eca/slot'"
eq slot-names-link "held $S/eca-kernel" "$(slot)"
out=$(SR rm eca-kernel); eq rm-held-exit 1 "$?"
chk rm-held-process '^restart	-	/proc/[0-9]+#' "$out"
echo "[{\"cost\":\"running\",\"who\":\"$C\",\"per\":\"now\",\"max\":1,\"then\":\"refuse\"}]" >"$N/eca-kernel/eca-kernel/limits.json"
nowait() { AOS_AGENT_SELF=$1 timeout 60 aos-eca-run --eca-kernel "$S/eca-kernel" --nowait claude -- true 2>&1; }
out=$(nowait "$C"); rc=$?
chk eca-limit-caller '^(75|125)$' "$rc"; chk eca-limit-line '^eca-run: .*limit' "$out"
out=$(nowait "$U"); eq eca-limit-other 0 "$?"
rm "$N/eca-kernel/eca-kernel/limits.json" "$W/hold"; wait "$HP"; eq hold-exit 0 "$?"

A "$U" agent mail send --to "$S/api-local" hi via the link >/dev/null; eq letter-sent 0 "$?"
chk letter-arrived 'hi via the link' "$(A "$N/api-local" agent mail ls)"
