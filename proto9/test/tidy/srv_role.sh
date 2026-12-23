# srv_role.sh: part of srv.sh: roles (`kernel srv`) seen by aos-srv (check's last column, held but down or taken, set and rm refused) and aos-refs.
role() { A "$L" kernel srv "$@"; }      # role ID ROLE | role --rm ID
eq role-eca '' "$(role eca-kernel eca-kernel)"
eq role-proxy '' "$(role api-proxy api-proxy)"
t role-check 0 "ok	api-local	$N/api-local	by hand
ok	api-proxy	$N/api-proxy	service
ok	eca-kernel	$N/eca-kernel	service" '' "$TOOL" --root "$R" check
give="to give the role to $N/api-local: aos req $L kernel srv --rm api-proxy, then aos req $L kernel srv api-local api-proxy"
refused held-set "api-proxy is held by $N/api-proxy \(running\).*; $give" "${T[@]}" set api-proxy "$N/api-local"
t held-set-same 0 "$S/api-proxy is already -> $TA; nothing changed" '' "${T[@]}" set api-proxy "$N/api-proxy"
before=$(snap); out=$(SR rm api-proxy); eq held-rm-exit 1 "$?"
chk held-rm-says "is kept: api-proxy is held by $N/api-proxy .*; to take it away: aos req $L kernel srv --rm api-proxy\$" "$out"
eq held-rm-unchanged "$before" "$(snap)"
# aos-refs --do: the held role's link is its kernel's, listed "no" with the call; a link by hand beside it is repointed
ln -s "$TA" "$S/byhand"
refs() { timeout 90 "$REPO/wf/tools/aos-refs" --root "$R" --only link "$@" "$N/api-proxy" 2>&1; }
held="link	no	$R	$PLACE/api-proxy#	link to $TA: api-proxy is held by $N/api-proxy \(running\): its kernel makes and removes that link"
out=$(refs); eq refs-held-list-rc 1 "$?"
chk refs-held-list "^$held\$" "$out"
out=$(refs --to "$N/api-local" --do); eq refs-held-do-rc 1 "$?"
chk refs-held-listed "^$held\$" "$out"
chk refs-held-call "^	-> $give; the new path is $N/api-local\$" "$out"
eq refs-held-text "$TA" "$(readlink "$S/api-proxy")"
eq refs-held-hand "$TL" "$(readlink "$S/byhand")"
rm "$S/byhand"

chk sub-root-free '^set ' "$("$TOOL" --root "$L" set api-proxy "$N/api-local" 2>&1)"
chk sub-root-hand "	by hand\$" "$("$TOOL" --root "$L" check api-proxy 2>&1)"
chk sub-root-rm '^removed ' "$("$TOOL" --root "$L" rm api-proxy 2>&1)"

# down: no link, and check says how to start it
A "$L" kernel kill api-proxy >/dev/null || die kill-proxy failed
downline="bad	api-proxy	held by $N/api-proxy (stopped), no link: its proc is down: start it: aos req $L kernel start api-proxy"
out=$(SR check); eq down-exit 1 "$?"
chk down-all "^bad	api-proxy	held by $N/api-proxy \\(stopped\\), no link: its proc is down: start it: aos req $L kernel start api-proxy\$" "$out"
t down-named 1 "$downline" '' "${T[@]}" check api-proxy
refused down-set "api-proxy is held by .*to put it up: aos req $L kernel start api-proxy" "${T[@]}" set api-proxy "$N/api-proxy"
out=$(SR rm api-proxy); eq down-rm-exit 1 "$?"
chk down-rm-says 'is kept: api-proxy is held by' "$out"
eval "${downline##*start it: }" </dev/null >/dev/null 2>&1; up "$S/api-proxy"
chk down-mended "^ok	api-proxy	$N/api-proxy	service\$" "$(SR check api-proxy)"

# running, but something else is there; then nothing there
ln -sfn "$TL" "$S/api-proxy"
t taken-check 1 "bad	api-proxy	held by $N/api-proxy (running), no link: it is running, but something else is there: a link to $N/api-local" '' "${T[@]}" check api-proxy
rm "$S/api-proxy"
out=$(SR check api-proxy); eq gone-exit 1 "$?"
chk gone-says "\\(running\\), no link: it is running and nothing is there .*: aos req $L kernel srv api-proxy api-proxy\$" "$out"
eval "${out##*why): }" </dev/null >/dev/null 2>&1
chk gone-mended "^ok	api-proxy	$N/api-proxy	service\$" "$(SR check api-proxy)"

# the kernel over it cut off, and it too: the registry still says running, check names the kernel to start
lp=$(cat "$L/kernel/pid"); sp=$(A "$L" kernel ls -j | python3 -c 'import json,sys; print(*[d["pid"] for d in map(json.loads, sys.stdin) if d["id"] == "api-proxy"])')
kill -9 "$lp"; sleep 1; kill -9 "$sp"
for _ in $(seq 50); do [ -L "$S/api-proxy" ] || break; sleep 0.1; done
out=$(SR check api-proxy); eq cut-exit 1 "$?"
chk cut-says "no link: its kernel $L does not answer .*: start that: aos req $R kernel start $(basename "$L")\$" "$out"
eval "${out##*start that: }" </dev/null >/dev/null 2>&1; up "$S/api-proxy"
chk cut-mended "^ok	api-proxy	$N/api-proxy	service\$" "$(SR check api-proxy)"

# a staging entry does not hold a role for check
A "$R" kernel exec --stopped --staging --name st.mv "$H/src/fsm-text" >/dev/null || die exec-staging failed
eq staging-role '' "$(A "$R" kernel srv st.mv api-local)"
chk staging-not-held "^ok	api-local	$N/api-local	by hand\$" "$(SR check api-local)"
A "$R" kernel rm --kill st.mv >/dev/null
role --rm api-proxy >/dev/null; role --rm eca-kernel >/dev/null
eq role-gone 'gone gone' "$([ -L "$S/api-proxy" ] && echo there || echo gone) $([ -L "$S/eca-kernel" ] && echo there || echo gone)"
