#!/usr/bin/env bash
# kernel-line.sh: harness eca-kernel-line: an eca-llm line with --eca-kernel K is counted by K (slot, limit, ledger); a line without it is not.
# Boots a root of its own at <work>/r with an eca-kernel (pi: max 1, wait) and a stub `pi` first on PATH (sleeps, then prints ok; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-kernel-line "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"
R=$W/r
BG=
trap '[ -n "$BG" ] && kill $BG 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1' EXIT
cat > "$W/stub/pi" <<'EOS'
#!/bin/sh
echo "$$" >> "$STUBDIR/pi-called"
: > "$STUBDIR/pi-running"
sleep "${STUBSLEEP:-3}"
rm -f "$STUBDIR/pi-running"
echo ok
EOS
chmod +x "$W/stub/pi"
export PATH="$W/stub:$PATH" STUBDIR="$W"
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
N=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec "$N"
K=$R/kernel/procs/eca-kernel
for i in $(seq 100); do aos req "$K" eca-kernel queue >/dev/null 2>&1 && break; sleep 0.1; done
echo '[{"cost": "running", "cli": "pi", "who": "all", "per": "now", "max": 1, "then": "wait"}]' > "$K/eca-kernel/limits.json"
queue() { aos req "$K" eca-kernel queue 2>&1; }
LLM=$H/lib/agent/eca/eca-llm
REQ='{"round":[{"text":"hi"}]}'
TAB=$(printf '\t')
waitfor() {   # waitfor SECONDS CMD...: poll every 0.1 s until CMD succeeds
  local n=$(($1*10)); shift; for i in $(seq "$n"); do "$@" && return 0; sleep 0.1; done; return 1
}
running() { [ -e "$W/pi-running" ]; }

# 1. counted
echo "$REQ" | "$LLM" pi --eca-kernel "$K" > "$W/o1" 2> "$W/e1" & BG=$!
waitfor 15 running || die stub-never-ran "$(cat "$W/e1")"
q=$(queue)
chk counted-held 'running 1 waiting 0; pi 1/1' "$q"

# 2. refused past the limit
e=$(aos-eca-run --eca-kernel "$K" --nowait pi -- true 2>&1 >/dev/null); rc=$?
chk nowait-rc '^75$' "$rc"
chk nowait-line '^eca-run: ' "$e"
chk nowait-one-line '^1$' "$(printf '%s\n' "$e" | wc -l)"

# 3. not counted (line without --eca-kernel, slot full)
before=$(queue | head -1)
o3=$(echo "$REQ" | STUBSLEEP=0 "$LLM" pi 2>&1); rc=$?
chk uncounted-rc '^0$' "$rc"
chk uncounted-text '"text": ?"ok' "$o3"
chk uncounted-queue "^$before\$" "$(queue | head -1)"

# 1 again: the counted call finishes
wait "$BG"; rc=$?; BG=
chk counted-rc '^0$' "$rc"
chk counted-text '"text": ?"ok' "$(cat "$W/o1")"
waitfor 10 sh -c "aos req '$K' eca-kernel queue | head -1 | grep -q 'running 0'"
chk counted-back 'running 0 waiting 0; pi 0/1' "$(queue)"
L=$K/eca-kernel/ledger/$(date -u +%F)
chk counted-ledger 'pi' "$(cat "$L" 2>&1)"
chk ledger-done '^1$' "$(grep -c '"sec": [0-9]' "$L" 2>/dev/null)"  # the refused --nowait try also leaves a line (rc 1, sec null)

# 4. bad value
rm -f "$W/pi-called"
echo "$REQ" | "$LLM" pi --eca-kernel relative/path >/dev/null 2>"$W/e4"; rc=$?
chk bad-rc '^2$' "$rc"
chk bad-no-stub '^none$' "$([ -e "$W/pi-called" ] && echo called || echo none)"

# 5. the name an agent gives: its root, however long, and with a space; what cannot be a name is said, not dropped in silence
rm -f "$W/pi-called"
take() { timeout 5 aos req "$K" eca-kernel take pi --nowait --from "$1" 2>&1; }
last_from() { tail -n 1 "$L" | python3 -I -c 'import json,sys; print(json.loads(sys.stdin.read())["from"])'; }
as() { AOS_AGENT_SELF=$1 aos-eca-run --eca-kernel "$K" pi -- true 2>&1; }
FAR=/$(printf 'far%.0s/' $(seq 100))end
out=$(as "$FAR"); chk long-name-quiet '^0$' "${#out}"
waitfor 5 sh -c "tail -n 1 '$L' | grep -q far/end"; chk long-name-ledger "^$FAR\$" "$(last_from)"
out=$(as "/a b/c"); chk space-name-quiet '^0$' "${#out}"
waitfor 5 sh -c "tail -n 1 '$L' | grep -q 'a b'"; chk space-name-ledger '^/a b/c$' "$(last_from)"
aos req "$K" eca-kernel take pi --from "/a b/c" > "$W/held" 2>&1 & HP=$!
waitfor 5 grep -q '^slot ' "$W/held"
chk space-name-queue '^/a b/c$' "$(queue | sed -n 2p | cut -f6)"
chk space-name-fields '^8$' "$(queue | sed -n 2p | awk -F '\t' '{print NF}')"
kill "$HP" 2>/dev/null; wait "$HP" 2>/dev/null
waitfor 10 sh -c "aos req '$K' eca-kernel queue | head -1 | grep -q 'running 0'"
out=$(take "$(printf '%03841d' 0)"); rc=$?
chk too-long-rc '^2$' "$rc"
chk too-long-says 'a name of 1 to 3840 bytes .*: this one is 3841 bytes' "$out"
out=$(take "a${TAB}b"); chk tab-says 'this one has a TAB at character 2' "$out"
out=$(as "$(printf '%03841d' 0)"); rc=$?
chk unnamed-runs '^0$' "$rc"
chk unnamed-said '^eca-run: .*asked without a name$' "$out"
finish
