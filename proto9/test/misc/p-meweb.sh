#!/usr/bin/env bash
# p-meweb.sh checks the local meweb HTTP interface and attention's answer --once refusal.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init meweb "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  fi
}

bail() {
  fail=$((fail+1)); echo "FAIL $1"
  printf '  got: %s\n' "$2" | sed 's/^/  | /'
  finish
  exit 1
}

http() {
  curl -s --noproxy '*' --max-time 12 -H "Host: $HOST" "$@"
}

code() {
  http -o /dev/null -w '%{http_code}' "$@"
}

post() {
  code -H "X-Aos-Me: $KEY" -H 'Content-Type: application/json' --data "$2" "$URL$1"
}

aos-boot "$R" >"$W/boot.log" 2>&1 || bail boot "$(cat "$W/boot.log")"
out=$(aos req "$R" kernel exec --name meweb-user "$H/src/fsm-text" 2>&1) || bail agent-exec "$out"
X=$R/kernel/procs/meweb-user
for i in $(seq 100); do
  aos req "$X" agent status >"$W/agent-status" 2>&1 && break
  sleep 0.1
done
out=$(aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake 2>&1) || bail agent-llm "$out"
out=$(aos req "$X" ext add kernel 2>&1) || bail agent-kernel "$out"
out=$(aos req "$X" ext add attention 2>&1) || bail agent-attention "$out"

ask='{"title":"t1","text":"pick","options":[{"key":"a","text":"A"},{"key":"b","text":"B"}],"recommend":"a"}'
out=$(printf '%s' "$ask" | aos req "$X" attention ask --from "$X" 2>&1); rc=$?   # 3 = taken, not answered yet
[[ $rc = 0 || $rc = 3 ]] || bail queue-ask "$out"
out=$(printf '%s' '{"title":"meweb fixture note"}' | aos req "$X" attention notify --from "$X" 2>&1) || bail queue-note "$out"
aos req "$X" attention ls -j >"$W/queue" 2>&1 || bail queue-list "$(cat "$W/queue")"
ASK_ID=$(python3 - "$W/queue" <<'PY'
import json
import sys

with open(sys.argv[1], encoding='utf-8') as stream:
    items = [json.loads(line) for line in stream if line.strip()]
ids = [item['id'] for item in items if item['type'] == 'ask' and item['doc']['title'] == 't1']
if len(ids) != 1 or not ids[0]:
    sys.exit('Expected one fixture ask with an id')
print(ids[0])
PY
) || bail ask-id "$(cat "$W/queue")"

out=$(aos req "$X" kernel exec --name meweb --env AOS_MEWEB_PORT=0 "$H/src/meweb" 2>&1) || bail meweb-exec "$out"
M=$X/kernel/procs/meweb
for i in $(seq 100); do
  [[ -s "$M/meweb/port" ]] && break
  sleep 0.1
done
PORT=$(cat "$M/meweb/port" 2>/dev/null)
[[ $PORT =~ ^[0-9]{1,5}$ ]] && (( PORT > 0 && PORT <= 65535 )) || bail meweb-port "${PORT:-no port written}"
HOST=127.0.0.1:$PORT
URL=http://$HOST

view_page() { http -H "X-Aos-Me: $KEY" "$URL/api/view"; }
KEY=$(aos req "$M" meweb status | sed -n 's/^url .*#key=//p')
chk key-in-status '^[0-9a-f]{32}$' "$KEY"
chk key-file '^600$' "$(stat -c %a "$M/meweb/token")"
chk wrong-host '^403$' "$(curl -s --noproxy '*' --max-time 12 -H "Host: wrong.invalid:$PORT" -o /dev/null -w '%{http_code}' "$URL/")"
chk missing-key '^403$' "$(code -H 'Content-Type: application/json' --data '{"more":false}' "$URL/api/next")"
chk wrong-key '^403$' "$(code -H 'X-Aos-Me: 1' -H 'Content-Type: application/json' --data '{"more":false}' "$URL/api/next")"
chk view-without-key '^\{"error": "key required"' "$(http "$URL/api/view")"
chk get-page '^200$' "$(code "$URL/")"
view=$(view_page)
queued=$(printf '%s' "$view" | python3 -c 'import json, sys; print(json.load(sys.stdin)["queued"]["asks"])' 2>&1)
chk view-queued-asks '^1$' "$queued"
outside() { view_page | python3 -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["outside"]))' 2>&1; }
chk view-outside-none '^\[\]$' "$(outside)"
chk page-outside '"outside"' "$(http "$URL/app.js")"

chk next '^200$' "$(post /api/next '{"more":false}')"
# Read the saved batch so checking the id does not take a second batch.
view=$(view_page)
shown=$(printf '%s' "$view" | python3 -c '
import json, sys
items = json.load(sys.stdin)["batch"]["items"]
print("yes" if any(item["id"] == sys.argv[1] for item in items) else "no")
' "$ASK_ID" 2>&1)
chk next-shows-ask '^yes$' "$shown"

id_json=$(python3 -c 'import json, sys; print(json.dumps(sys.argv[1]))' "$ASK_ID")
answer=$(printf '{"id":%s,"text":"a"}' "$id_json")
correct=$(printf '{"id":%s,"text":"a","correct":true}' "$id_json")
chk answer '^200$' "$(post /api/answer "$answer")"
chk answer-again '^409$' "$(post /api/answer "$answer")"
chk answer-correction '^200$' "$(post /api/answer "$correct")"
# an asker that cannot get a letter (a folder, no agent): what cannot be delivered is not ok, the reason is in "out", the item stays open
body() { http -H "X-Aos-Me: $KEY" -H 'Content-Type: application/json' --data "$2" "$URL$1"; }
mkdir -p "$W/noagent"
gone=$(printf '%s' "${ask/t1/t2}" | aos req "$X" attention ask --from "$W/noagent" 2>&1 | tail -1)
verdict() {   # verdict BODY -> ok-or-not, and whether "out" gives the reason
  printf '%s' "$1" | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d.get("ok") is not True, "not delivered" in str(d.get("out")))' 2>&1
}
for act in answer drop; do
  out=$(body /api/$act "{\"id\":\"$gone\",\"text\":\"a\"}")
  chk D1-web-$act '^True True$' "$(verdict "$out")"
  out=$(aos req "$X" attention ls 2>&1 </dev/null)
  chk D1-web-$act-open "(^|[[:space:]])$gone[[:space:]]" "$out"
done
gone=$(printf '%s' "${ask/t1/t3}" | aos req "$X" attention ask --from "$W/nowhere" 2>&1 | tail -1)      # nobody is left to tell
chk web-drop-gone 'nobody was told' "$(body /api/drop "{\"id\":\"$gone\"}")"
# a spoken round with no item: parked by human-llm, its item removed; cancelled after, so the later checks do not meet it
out=$(aos req "$X" agent llm set "$H/lib/llm/human-llm" --mode park 2>&1 </dev/null) || bail llm-park "$out"
M1=$(aos req "$X" agent ask -t 10 "outside question" 2>&1 </dev/null | tail -1)
U=
for i in $(seq 100); do
  U=$(aos req "$X" attention ls -j 2>/dev/null </dev/null | python3 -c '
import json, sys
for line in sys.stdin:
    item = json.loads(line)
    if sys.argv[1] in ((item.get("src") or {}).get("ids") or []): print(item["id"])
' "$M1" | tail -1)
  [[ -n $U ]] && break
  sleep 0.1
done
[[ -n $U ]] || bail outside-item "no item for $M1"
out=$(aos req "$X" attention rm "$U" 2>&1 </dev/null) || bail outside-rm "$out"
chk view-outside-round "^\[\[\"$M1\"\]\]$" "$(outside)"
out=$(aos req "$X" agent ctl cancel 2>&1 </dev/null) || bail outside-cancel "$out"
out=$(aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake 2>&1 </dev/null) || bail llm-back "$out"
chk post-afk '^200$' "$(post /api/state '{"state":"afk","note":"x"}')"
state=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["state"])' 2>&1 <"$X/user-state.json")
chk state-file-afk '^afk$' "$state"
out=$(aos req "$M" meweb actions off 2>&1) || bail actions-off "$out"
chk actions-off-post '^403$' "$(post /api/state '{"state":"back","note":""}')"

# The second one must end at once; with --log, exec prints the last lines of its log (P/log).
out=$(aos req "$X" kernel exec --name meweb-taken --log log --env "AOS_MEWEB_PORT=$PORT" "$H/src/meweb" 2>&1)
log=$(cat "$X/kernel/procs/meweb-taken/log" 2>/dev/null)
result=$(printf '%s\n%s\n' "$out" "$log" | grep -Eq "port $PORT is taken" && echo refused || echo "no refusal: $out")
chk port-taken '^refused$' "$result"

out=$(aos req "$X" kernel kill meweb 2>&1) || bail meweb-stop "$out"
out=$(aos req "$X" attention answer --once "$ASK_ID" a 2>&1)
rc=$?
if [[ $rc = 1 && $out = *'already answered'* ]]; then
  chk attention-answer-once '^1$' "$rc"
else
  chk attention-answer-once '^1$' "exit $rc: $out"
fi
finish
