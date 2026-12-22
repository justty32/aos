#!/usr/bin/env bash
# audit-tails.sh: harness audit-tails: the llm kernel refuses bad "tools" and too deep stdin (2) and does not start on an unreadable outbox.json;
# json_get and index_view refuse a file over 1 MiB; webchat makes W/webchat/token (0600) at its first start;
# compact waits for a pause asked before (no two model calls at once). Boots a root of its own at <work>/r; the fake llm only.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init audit-tails "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
up() { local i; for i in $(seq 100); do aos req "$1" llm hook ls >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
K=$(aos req "$R" kernel exec --log log.txt "$H/src/llm") || die exec-llm "$K"; KX=$R/kernel/procs/$K
up "$KX" || die llm-up "$(cat "$KX/log.txt" 2>&1)"

# (a) "tools" not a list of objects: 2, as a direct llm; a list of objects goes
call() { printf '%s' "$1" | aos req "$KX" llm call --model fake --from audit-tails 2>&1; }
out=$(call '{"history": [{"role": "user", "text": "hi"}], "tools": 5}'); rc=$?
chk tools-number-2 '^2$' "$rc"; chk tools-number-says '"tools"' "$out"
out=$(call '{"history": [{"role": "user", "text": "hi"}], "tools": ["x"]}'); rc=$?
chk tools-string-2 '^2$' "$rc"
out=$(call '{"history": [{"role": "user", "text": "hi"}], "tools": [{"name": "t", "inputSchema": {"type": "object"}}]}'); rc=$?
chk tools-good-0 '^0$' "$rc"
# (b) stdin nested too deep: 2 with a line, no traceback
out=$(python3 -c 'print("[" * 200000)' | aos req "$KX" llm call --model fake --from audit-tails 2>&1); rc=$?
chk deep-2 '^2$' "$rc"; chk deep-no-traceback '^0$' "$(printf '%s\n' "$out" | grep -c Traceback)"

# (c) outbox.json there and unreadable: no start, named, left as it is; readable again: it starts
aos req "$R" kernel kill "$K" >/dev/null 2>&1
f=$KX/llm/outbox.json
printf '{"letters": [' > "$f"; cp "$f" "$W/bad.json"
out=$(aos req "$R" kernel start "$K" 2>&1); rc=$?
chk outbox-no-start '^[1-9]' "$rc"
chk outbox-named 'outbox.json' "$out$(cat "$KX/log.txt" 2>/dev/null)"
if cmp -s "$W/bad.json" "$f"; then pass=$((pass+1)); echo "PASS outbox-unchanged"; else fail=$((fail+1)); echo "FAIL outbox-unchanged"; fi
printf '{"letters": []}' > "$f"
aos req "$R" kernel start "$K" >/dev/null 2>&1; up "$KX" && r=up || r=down
chk outbox-readable-starts '^up$' "$r"

# (d) json_get, json_ls and index_view: a file over 1 MiB is refused (1) and read_file named; a small one is read
python3 -c 'import json; json.dump({"a": "x" * (1 << 20)}, open("'"$W"'/big.json", "w"))'
python3 -c 'open("'"$W"'/big.md", "w").write("# a\n\n" + "y" * (1 << 20) + "\n")'
printf '{"a": 1}' > "$W/small.json"
tool() { printf '%s' "$2" | "$H/tool/base/$1/.exec" 2>&1; }
out=$(tool json_get "{\"path\": \"$W/big.json#/a\"}"); rc=$?
chk get-big-1 '^1$' "$rc"; chk get-big-read-file 'read_file' "$out"
out=$(tool json_ls "{\"path\": \"$W/big.json\"}"); rc=$?
chk ls-big-1 '^1$' "$rc"
out=$(tool index_view "{\"path\": \"$W/big.md\"}"); rc=$?
chk index-big-1 '^1$' "$rc"; chk index-big-read-file 'read_file' "$out"
out=$(tool json_get "{\"path\": \"$W/small.json#/a\"}"); rc=$?
chk get-small '^0 1$' "$rc $out"

# (e) webchat with no token_file: W/webchat/token made once, 0600, 32 hex digits, kept; an empty one stops the start
out=$(python3 - "$H" "$W/wc" <<'PY' 2>&1
import os, stat, sys
sys.path[:0] = [sys.argv[1] + '/lib/base', sys.argv[1] + '/lib/webchat']
import aos_path  # noqa: F401
import wcconf
d = sys.argv[2]; os.makedirs(d)
t = wcconf.own_token(d)
m = stat.S_IMODE(os.stat(os.path.join(d, 'token')).st_mode)
print('made', len(t), all(c in '0123456789abcdef' for c in t), oct(m))
print('kept', wcconf.own_token(d) == t)
open(os.path.join(d, 'token'), 'w').close()
try:
    wcconf.own_token(d); print('empty taken')
except wcconf.ConfError as e:
    print('empty refused', 'token' in str(e))
PY
)
chk token-made '^made 32 True 0o600$' "$out"
chk token-kept '^kept True$' "$out"
chk token-empty '^empty refused True$' "$out"
# (f) compact after a "ctl pause -t" that gave 3 waits for the round's model call to end: one model call at a time
aos req "$R" kernel exec --name a1 --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die exec-a1 "kernel exec failed"
X=$R/kernel/procs/a1
aos req "$X" agent llm set "$H/lib/llm/fake-llm" --model fake >/dev/null 2>&1
aos req "$X" agent ask -t 20 "hello" >/dev/null 2>&1; aos req "$X" agent ask -t 20 "again" >/dev/null 2>&1
aos req "$X" agent ask -t 30 "slow 4" >/dev/null 2>&1 &
sleep 1
aos req "$X" agent ctl pause -t 0.5 >/dev/null 2>&1; rc=$?
chk pause-timed-out '^3$' "$rc"
t0=$(date +%s.%N); out=$(timeout 60 aos req "$X" agent compact -k 0 2>&1); rc=$?; t1=$(date +%s.%N)
chk compact-ok '^0 compacted' "$rc $out"
chk compact-waited '^yes$' "$(python3 -c "print('yes' if $t1 - $t0 >= 2 else 'no %.2f' % ($t1 - $t0))")"
wait
finish
