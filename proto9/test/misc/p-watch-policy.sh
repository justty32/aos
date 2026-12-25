#!/usr/bin/env bash
# p-watch-policy.sh checks aos-watch's per-proc keys "not_woken", "level" and "run", and that a proc taken in with "kernel add" is probed.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-policy "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/att" "$W/nb"
R=$W/r; O=$W/other; T=$'\t'
door=
trap '[[ $door ]] && kill "$door" 2>/dev/null; chmod +x "$W"/t-* 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; aos-shutdown "$O" >/dev/null 2>&1; true' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
bad_setup() { fail=$((fail+1)); echo "FAIL $1"; sed 's/^/  | /' "$W/setup"; finish; exit 1; }
# A notification endpoint that records each request whole: its argv header, then the letter.
cat >"$W/door" <<'PY'
import os, socket, sys
sys.path.insert(0, os.environ['AOS_HOME'] + '/lib/base/req')
import aos_wire
os.chdir(sys.argv[1])
s = socket.socket(socket.AF_UNIX)
s.bind('.sock')
s.listen(16)
while True:
    c = s.accept()[0]
    got = b''
    while b := c.recv(65536):
        got += b
    with open('../said', 'ab') as f:
        f.write(got + b'\n')
    try:
        c.sendall(aos_wire.trailer(0))
    except OSError:
        pass
    c.close()
PY
python3 "$W/door" "$W/att" >"$W/setup" 2>&1 & door=$!
policy() {   # policy NAME PROCS-JSON: the policy and state file the next passes use
  P=$W/$1.json; S=$W/$1.state
  python3 -I -c '
import json, sys
att, procs = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": json.loads(procs), "notify": {"attention": att, "from": "aos-watch"},
           "budget": {"tries": 2, "window_sec": 600, "wait_sec": [0]},
           "timing": {"grace_sec": 60, "probe_gap_sec": 0, "probe_fails": 2}}, sys.stdout)
' "$W/att" "$2" >"$P"
  : >"$W/said"
}
look() { timeout 90 aos-watch "$R" "$P" --state "$S" --act 2>&1; }
letters() { grep -a -c -- "watch:$1" "$W/said"; }
state() { python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1]))["procs"][sys.argv[2]]; print(eval(sys.argv[3]))' "$S" "$1" "$2"; }
status() { aos req "$R" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d["status"])' "$1"; }

# Bad values are refused like other bad policy values.
i=0
for bad in '{"not_woken": "yes"}' '{"restart": "never", "not_woken": "start"}' '{"level": "urgent"}' '{"run": "/bin/true"}' \
           '{"run": []}' '{"run": ["true"]}' '{"run": ["/bin/true", 1]}'; do
  i=$((i+1)); policy "bad$i" "{\"p\": $bad}"
  got=$(timeout 20 aos-watch "$R" "$P" --state "$S" 2>&1); chk "bad-value-$i" '^2 error: aos-watch: .* for proc .p. ' "$? $got"
done

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos-boot "$O" >"$W/setup" 2>&1 || bad_setup boot-other
aos req "$R" kernel add "$O" >"$W/setup" 2>&1 || bad_setup add

# An added proc: probed; told of once when it stops answering; never killed or started; recovered when it answers again.
policy added '{"other": {}}'
chk added-ok "^other${T}ok${T}" "$(look)"
aos-shutdown "$O" >"$W/setup" 2>&1 || bad_setup down-other
chk added-first-probe "^other${T}ok${T}" "$(look)"
chk added-unresponsive "^other${T}unresponsive${T}added with \"kernel add\": its kernel cannot start it" "$(look)"
chk added-one-letter '^1$' "$(look >/dev/null; letters other)"
chk added-letter-says 'Watch: not restarted: it was added.*cannot start it' "$(cat "$W/said")"
chk added-no-start '^0 False$' "$(state other '"%d %s" % (len(e.get("starts", [])), "pending" in e)')"
chk default-level-high ' --level high ' "$(cat "$W/said")"
aos-boot "$O" >"$W/setup" 2>&1 || bad_setup boot-other-2
chk added-back "^other${T}ok${T}" "$(look)"
chk added-recovered '^2$' "$(letters other)"
# Only whether it answers counts: what its status lines say of a wait, a parked round, a late round or a background is not told of.
mkdir -p "$O/agent"; old=2020-01-01T00:00:00Z
for line in 'waiting: m1 (their round stopped: x)' 'parked: m1 (no answer yet: x)' "round: m1 llm since $old step 1 deadline $old" \
            "background: 1 program since $old"; do
  printf 'busy\n%s\n' "$line" >"$O/agent/status"
  chk "added-${line%%:*}-not-told" "^other${T}ok${T}-\$" "$(look)"
done
rm "$O/agent/status"
chk added-no-more-letters '^2$' "$(letters other)"

# "run": once per incident, without a shell, with the three names in its env; "level" goes to attention.
printf '#!/bin/sh\necho "$AOS_WATCH_KERNEL $AOS_WATCH_PROC $AOS_WATCH_WHAT $1" >>"%s/ran"\necho noise\necho last words\nexit 3\n' "$W" >"$W/fails"
printf '#!/bin/sh\necho x >>"%s/ran"\naos-boot "%s" >/dev/null 2>&1\necho restarted it\n' "$W" "$O" >"$W/mend"
chmod +x "$W/fails" "$W/mend"
policy run "{\"other\": {\"level\": \"low\", \"run\": [\"$W/fails\", \"a b\"]}}"
aos-shutdown "$O" >"$W/setup" 2>&1 || bad_setup down-other-2
look >/dev/null
chk run-detail 'unresponsive.*run: exit 3, last line: last words' "$(look)"
look >/dev/null; look >/dev/null
chk run-once '^1$' "$(grep -c . "$W/ran")"
chk run-env "^$R other unresponsive a b\$" "$(cat "$W/ran")"
chk run-in-letter 'run: exit 3, last line: last words' "$(cat "$W/said")"
chk level-low ' --level low ' "$(cat "$W/said")"
policy mend "{\"other\": {\"run\": [\"$W/mend\"]}}"; : >"$W/ran"
look >/dev/null
chk mend-ran 'unresponsive.*run: exit 0, last line: restarted it' "$(look)"
chk mend-back "^other${T}ok${T}" "$(look)"
policy gone "{\"other\": {\"run\": [\"$W/nothing\"]}}"
aos-shutdown "$O" >"$W/setup" 2>&1 || bad_setup down-other-3
look >/dev/null
chk run-not-there 'run: not run: ' "$(look)"
# No room for the output of "run": that one is not run, the procs after it are still looked at.
policy noroom "{\"gone\": {\"run\": [\"$W/mend\"]}, \"later\": {}}"; : >"$W/ran"
table=$(timeout 90 python3 -c 'import runpy, sys, tempfile
def full(*a, **k): raise OSError(28, "No space left on device")
tempfile.TemporaryFile = full
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")' "$H/bin/aos-watch" "$R" "$P" --state "$S" --act 2>&1)
chk run-no-room "^gone${T}missing${T}run: not run: .*No space left" "$table"
chk run-no-room-goes-on "^later${T}missing${T}" "$table"
chk run-no-room-not-run '^0$' "$(grep -c . "$W/ran")"

# "not_woken": "start": after grace a proc its kernel did not wake is started on the crash budget; why a start failed is said.
printf '#!/bin/sh\nexec sleep 300\n' >"$W/noted"
for p in wk1 wk2; do
  cp "$W/noted" "$W/t-$p"; chmod +x "$W/t-$p"
  aos req "$R" kernel exec --name $p "$W/t-$p" >"$W/setup" 2>&1 || bad_setup exec-$p
done
aos-shutdown "$R" >"$W/setup" 2>&1 || bad_setup shutdown
chmod -x "$W/t-wk1" "$W/t-wk2"
cp "$W/noted" "$W/t-old"; chmod +x "$W/t-old"
# old: as an older registry has it, no "since"; it stays asleep, its list is not there.
python3 -I -c 'import json, sys
d = json.load(open(sys.argv[1])); e = d["old"] = dict(d["wk1"], target=sys.argv[2], nsopt=[sys.argv[3]]); del e["since"]
json.dump(d, open(sys.argv[1], "w"))' "$R/kernel/registry.json" "$W/t-old" "$W/no-list"
mkdir "$R/kernel/procs/old"
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup reboot
for i in {1..50}; do [[ $(status wk1) = sleeping && $(status wk2) = sleeping ]] && break; sleep 0.1; done
policy wake '{"wk1": {"not_woken": "start"}, "wk2": {"not_woken": "start"}}'
now=$(date +%s); at() { AOS_WATCH_NOW=$((now + $1)) look; }
at 0 >/dev/null
chk wake-not-in-grace "^sleeping/sleeping\$" "$(at 30 >/dev/null; echo "$(status wk1)/$(status wk2)")"
chmod +x "$W/t-wk2"
table=$(at 90)
chk wake-started-one '^running$' "$(status wk2)"
chk wake-failed-says "^wk1${T}not_woken${T}.*the guarded start did not succeed: .*t-wk1" "$table"
chk wake-failed-no-letter '^0$' "$(letters wk1)"
at 91 >/dev/null
table=$(at 92)
chk wake-gave-up "^wk1${T}gave_up${T}last start failed: .*t-wk1" "$table"
chk wake-gave-up-letter '^1$' "$(letters wk1)"
chk wake-letter-why 'last start failed: .*t-wk1' "$(cat "$W/said")"
chk wake-starts '^2$' "$(state wk1 'len(e["starts"])')"
policy old '{"old": {"not_woken": "start"}}'
at 0 >/dev/null
chk old-no-since "^old${T}not_woken${T}.*no since value; no start requested" "$(at 90)"
chk old-one-letter '^1$' "$(at 91 >/dev/null; letters old)"
chk old-letter-says 'aos-watch: old not_woken' "$(cat "$W/said")"
chk old-asleep '^sleeping 0$' "$(status old) $(state old 'len(e.get("starts", []))')"
chk wake-ok-quiet '^0$' "$(grep -a -c 'aos-watch: wk2 \(not_woken\|gave_up\)' "$W/said")"
finish
