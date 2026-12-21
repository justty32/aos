#!/bin/sh
# req-main.sh: checks "main" of base/req on X with fake endpoints (frames, the sock and .in/.out ways, incomplete replies, no falling back); leaves X as found.
# Usage: req-main.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base/req folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts probe: `aos req X help` (so a folder or a stopped object fails). Works only in its own temp folder; X is not written.
REQ_TEST=$AOS_SPEC/test; . "$REQ_TEST/req-lib.sh"
D=$tmp/d; mkdir "$D"

# frames: o and e frames, the end frame's code; 255 is the top
reply "$tmp/r1" 'o 3\nabce 2\nxyx 7\n'
ep unix "$D/.sock" "$tmp/r1" "$tmp/l1"
out=$(aos req "$D" a b 2>"$tmp/err"); rc=$?
[ "$out" = abc ] && [ "$rc" -eq 7 ] || fail "frames: stdout '$out' rc $rc, expected abc and 7"
[ "$(cat "$tmp/err")" = xy ] || fail "frames: stderr '$(cat "$tmp/err")', expected xy"
[ "$(cat "$tmp/l1")" = "a b" ] || fail "the first line is '$(cat "$tmp/l1")', expected 'a b'"
reply "$tmp/r1" 'x 255\n'; aos req "$D" >/dev/null 2>&1; [ $? -eq 255 ] || fail "end frame x 255 did not give 255"
reply "$tmp/r1" 'x 0\n'; aos req "$D" >/dev/null 2>&1 || fail "end frame x 0 did not give 0"

# stdin goes after the first line, as it is; nothing else (no env, no cwd) is in the request
printf 'line1\nline2' | aos req "$D" q >/dev/null 2>&1
[ "$(cat "$tmp/l1")" = "$(printf 'q\nline1\nline2')" ] || fail "the request was not argv line + stdin"

# N itself is a sock (a file): used as it is
reply "$tmp/r2" 'o 2\nN!x 0\n'
ep unix "$tmp/self" "$tmp/r2" "$tmp/l2"
[ "$(aos req "$tmp/self" x 2>/dev/null)" = "N!" ] || fail "a sock file N itself was not used"

# an incomplete reply: no end frame, a bad header, something after the end frame: 125, what came is passed on, one more English line
for bad in 'o 3\nabc' 'zz 1\n' 'o 1\nax 0\no 1\nb'; do
  reply "$tmp/r1" "$bad"; out=$(aos req "$D" x 2>&1); rc=$?
  [ "$rc" -eq 125 ] || fail "incomplete reply '$bad': exit $rc, expected 125"
  printf '%s\n' "$out" | tail -n 1 | grep -q '[A-Za-z]' || fail "incomplete reply '$bad': no English line after what came"
done
reply "$tmp/r1" 'o 3\nabc'; aos req "$D" x 2>&1 | grep -q '^abc' || fail "incomplete reply: what had come (abc) was not passed on"

# both .sock and .in/.out: .sock; .in/.out alone: used; a sock file stale (nobody listens): fails, no fallback to run, and a run does not turn into a request
mkdir "$tmp/e"; reply "$tmp/r3" 'o 4\nFIFOx 0\n'
ep fifo "$tmp/e" "$tmp/r3" "$tmp/l3"
[ "$(aos req "$tmp/e" x 2>/dev/null)" = FIFO ] || fail ".in/.out alone was not used"
reply "$tmp/r4" 'o 4\nSOCKx 0\n'
ep unix "$tmp/e/.sock" "$tmp/r4" "$tmp/l4"
n=$(hits "$tmp/l3"); [ "$(aos req "$tmp/e" x 2>/dev/null)" = SOCK ] && [ "$(hits "$tmp/l3")" = "$n" ] || fail "with .sock and .in/.out both there, .sock was not the one used"
mkdir "$tmp/s"; python3 "$REQ_TEST/fakeep.py" stale "$tmp/s/.sock"
printf '#!/bin/sh\ntouch "%s/ran"\n' "$tmp" > "$tmp/s/.exec"; chmod +x "$tmp/s/.exec"
aos req "$tmp/s" x >/dev/null 2>&1 && fail "a request to a sock nobody answers succeeded"
[ ! -e "$tmp/ran" ] || fail "a request that could not connect ran the object"
n=$(hits "$tmp/l4"); aos exec "$tmp/e" x >/dev/null 2>&1 && fail "exec of an object with no exec metatable succeeded"
[ "$(hits "$tmp/l4")" = "$n" ] || fail "a run that could not start turned into a request"
exit 0
