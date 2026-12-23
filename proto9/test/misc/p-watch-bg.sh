#!/usr/bin/env bash
# p-watch-bg.sh checks aos-watch's "background" verdict: an agent's "background:" status line older than timing.background_sec.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-bg "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
door=
trap '[[ $door ]] && kill "$door" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  finish
  exit 1
}

# A mail door that takes letters and keeps one JSON object per line in ROOT/letters.
cat >"$W/door" <<'PY'
import os, socket, sys
root = sys.argv[1]
sys.path.insert(0, os.environ['AOS_HOME'] + '/lib/base/req')
import aos_wire
s = socket.socket(socket.AF_UNIX)
os.chdir(root + '/agent/mail/door')
s.bind('.sock')
s.listen(16)
while True:
    c = s.accept()[0]
    got = b''
    while b := c.recv(65536):
        got += b
    if b'"' in got:
        with open(root + '/letters', 'ab') as f:
            f.write(got.split(b'\n', 1)[1].strip() + b'\n')
    try:
        c.sendall(aos_wire.trailer(0))
    except OSError:
        pass
    c.close()
PY
box=$W/box
mkdir -p "$box/agent/mail/door/spool"
: >"$box/letters"
python3 "$W/door" "$box" >"$W/setup" 2>&1 & door=$!
for i in {1..50}; do [[ -S $box/agent/mail/door/.sock ]] && break; sleep 0.1; done
[[ -S $box/agent/mail/door/.sock ]] || bad_setup door

printf '#!/bin/sh\nexec sleep 300\n' >"$W/long"
chmod +x "$W/long"
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name a1 "$W/long" >"$W/setup" 2>&1 || bad_setup exec-a1
AGENT=$R/kernel/procs/a1/agent
mkdir -p "$AGENT"
facts() {   # the run of a1 as the kernel tells it
  timeout 5 aos req "$R" kernel ls -j | python3 -I -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == "a1":
        print(row.get("status"), row.get("since"), row.get("pid"))
'
}
run=$(facts)
chk setup-running '^running ' "$run"

# The clock is set before the run began, so the proc (which has no socket) is never taken for unresponsive.
T=1767225600  # 2026-01-01T00:00:00Z
utc() { date -u -d "@$((T + $1))" +%FT%TZ; }
line() { echo "background: only background work left since $(utc "$1"): 1 (local_bash sleep 900)"; }
status() { printf '%s\n' busy "$@" >"$AGENT/status"; }   # status LINE...
policy() {   # policy [JSON-MEMBERS]: the policy for a1, with these top-level members on top
  python3 -I -c '
import json, sys
p = {"format": "watch.policy/1", "procs": {"a1": {}}, "notify": {"mail": sys.argv[1], "from": "aos-watch"}}
p.update(json.loads("{" + sys.argv[2] + "}"))
json.dump(p, sys.stdout)
' "$box" "${1:-}" >"$W/p.json"
}
look() { AOS_WATCH_NOW=$((T + $1)) aos-watch "$R" "$W/p.json" --state "$S" --act; }
letters() { grep -c "aos-watch: a1 $1\"" "$box/letters"; }
text() {   # text WHAT: the text of the last such letter
  grep "aos-watch: a1 $1\"" "$box/letters" | tail -n 1 | python3 -I -c 'import json, sys; print(json.loads(sys.stdin.read())["text"])'
}
fresh() { S=$W/$1.state; : >"$box/letters"; }

fresh main
policy
status "$(line 0)"
chk young-ok $'^a1\tok\t' "$(look 299)"
chk young-quiet '^0$' "$(letters background)"
table=$(look 301); rc=$?
chk old-background $'^a1\tbackground\tbackground: only background work left since 2026-01-01T00:00:00Z: 1 ' "$table"
chk old-exit '^1$' "$rc"
chk told-once '^1$' "$(letters background)"
said=$(text background)
chk letter-detail 'Detail: background: only .*local_bash sleep 900' "$said"
chk letter-advice "The answer is held back .*\"aos req $R/kernel/procs/a1 agent ctl cancel\" drops the round and stops the work\\.\$" "$said"
chk letter-no-latch '^0$' "$(printf '%s' "$said" | grep -c 'clear a latch')"
chk second-pass $'^a1\tbackground\t' "$(look 400)"
chk second-pass-quiet '^1$' "$(letters background)"
status "$(line 50)"
chk new-since $'^a1\tbackground\t' "$(look 500)"
chk new-since-same-incident '^1/0$' "$(letters background)/$(letters recovered)"
status
chk gone-ok $'^a1\tok\t' "$(look 600)"
chk gone-recovered '^1$' "$(letters recovered)"
chk recovered-says 'background has ended' "$(text recovered)"
look 700 >/dev/null
chk recovered-once '^1/1$' "$(letters background)/$(letters recovered)"

fresh short
policy '"timing": {"background_sec": 60}'
status "$(line 0)"
chk sec60-young $'^a1\tok\t' "$(look 59)"
chk sec60-old $'^a1\tbackground\t' "$(look 61)"

fresh other
policy
status "background: waiting since lunch since $(utc 0): 1 (local_bash x)"
chk own-words $'^a1\tbackground\t' "$(look 301)"
status 'background: only background work left: 1 (local_bash x)'
chk no-stamp $'^a1\tok\t' "$(look 900)"
status "$(line 2000)"
chk future-stamp $'^a1\tok\t' "$(look 900)"
status "$(line 0)" "parked: m3 (fixture)"
chk before-parked $'^a1\tbackground\t' "$(look 900)"
status "$(line 0)" "waiting: m2 (fixture)"
chk before-stalled $'^a1\tbackground\t' "$(look 900)"
status "$(line 0)" "round: m1 llm since $(utc 0) step 1 deadline $(utc 600)"
chk deadline-wins $'^a1\toverdue\t' "$(look 900)"

printf '%s\n' idle "$(line 0)" >"$AGENT/status"      # answered, the CLI stays for its work: nothing to tell
chk idle-ok $'^a1\tok\t' "$(look 9000)"

fresh advice
policy '"advice": {"background": "Ask <proc root> yourself."}'
status "$(line 0)"
look 301 >/dev/null
said=$(text background)
chk advice-replaced "Watch: no start requested\\. Ask $R/kernel/procs/a1 yourself\\.\$" "$said"
chk advice-old-gone '^0$' "$(printf '%s' "$said" | grep -c 'held back')"

for bad in '"timing": {"background_sec": -1}' '"timing": {"background_sec": "300"}' '"advice": "x"' '"advice": {"background": 1}'; do
  policy "$bad"
  said=$(aos-watch "$R" "$W/p.json" --state "$W/bad.state" 2>&1); rc=$?
  chk "bad-policy $bad" '^2 error: aos-watch: .*(background_sec|advice)' "$rc $said"
done

chk nothing-killed-or-started '^same$' "$([[ $(facts) = "$run" ]] && echo same || echo "was $run, now $(facts)")"
chk no-starts '^0$' "$(cat "$W"/*.state | grep -c '"starts"')"
finish
