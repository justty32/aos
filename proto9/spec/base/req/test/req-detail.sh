#!/bin/sh
# req-detail.sh: checks "main-detail" of base/req on X with fake endpoints (the first line, pointer files, the order of the spellings, cannot connect); leaves X as found.
# Usage: req-detail.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base/req folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts probe: `aos req X help`. Works only in its own temp folder; X is not written. Takes about 3 s (a silent pointer is waited for 1 s).
REQ_TEST=$AOS_SPEC/test; . "$REQ_TEST/req-lib.sh"
D=$tmp/d; mkdir "$D"
reply "$tmp/ok" 'o 2\nokx 0\n'

# the first line: blank, empty or quote-led arguments are JSON strings; the rest as they are; an empty argv is an empty line
ep unix "$D/.sock" "$tmp/ok" "$tmp/l"
aos req "$D" 'a b' '' '"q' 'x"y' "$(printf 't\tb')" plain >/dev/null 2>&1
[ "$(head -n 1 "$tmp/l")" = "$(printf '%s' '"a b" "" "\"q" x"y "t\tb" plain')" ] || fail "the first line is '$(head -n 1 "$tmp/l")'"
printf 'in' | aos req "$D" >/dev/null 2>&1
[ "$(cat "$tmp/l")" = "$(printf '\nin')" ] || fail "an empty argv did not give an empty first line followed by stdin"

# a pointer file: the token, then ok, then the same bytes; no ok, a wrong word or a close: 125 (not hang, not success); no line at all: not a sock
mkdir "$tmp/p"; ep tcp "$tmp/p/.sock" "$tmp/ok" "$tmp/lp" ok
[ "$(aos req "$tmp/p" x 2>/dev/null)" = ok ] || fail "a pointer file whose port says ok was not served"
grep -q . "$tmp/lp" && [ "$(cat "$tmp/lp")" = x ] || fail "the pointer's request was '$(cat "$tmp/lp")' (the ok line must not be in it)"
for how in silent bad closed; do
  mkdir "$tmp/p$how"; ep tcp "$tmp/p$how/.sock" "$tmp/ok" "$tmp/lp$how" "$how"
  t0=$(date +%s); aos req "$tmp/p$how" x >/dev/null 2>&1; rc=$?; t1=$(date +%s)
  [ "$rc" -eq 125 ] || fail "pointer, port answers '$how': exit $rc, expected 125"
  [ $((t1 - t0)) -le 3 ] || fail "pointer, port answers '$how': waited $((t1 - t0)) s, at most 1 s allowed"
done
mkdir "$tmp/junk"; echo 'hello' > "$tmp/junk/.sock"
aos req "$tmp/junk" x >/dev/null 2>&1 && fail "a regular file that holds no pointer line was taken for a sock"

# the order: N's meta "mapping" .sock, then N/.sock, then N.sock; only the one taken is used; a mapping to a non-sock falls to N/.sock
mkdir "$tmp/o"; reply "$tmp/a" 'o 1\nax 0\n'; reply "$tmp/b" 'o 1\nbx 0\n'; reply "$tmp/c" 'o 1\ncx 0\n'
ep unix "$tmp/o/.sock" "$tmp/a" "$tmp/la"; ep unix "$tmp/o.sock" "$tmp/b" "$tmp/lb"
[ "$(aos req "$tmp/o" x 2>/dev/null)" = a ] || fail "N/.sock was not taken before N.sock"
echo '{"mapping": {".sock": "m.sock"}}' > "$tmp/o/meta.json"
ep unix "$tmp/o/m.sock" "$tmp/c" "$tmp/lc"
[ "$(aos req "$tmp/o" x 2>/dev/null)" = c ] || fail "the .sock of the meta's mapping was not taken first"
rm -f "$tmp/o/m.sock"; echo plain > "$tmp/o/m.sock"
[ "$(aos req "$tmp/o" x 2>/dev/null)" = a ] || fail "a mapping to a non-sock did not fall to N/.sock"
rm -f "$tmp/o/meta.json" "$tmp/o/m.sock"; mkdir "$tmp/q"; python3 "$REQ_TEST/fakeep.py" stale "$tmp/q/.sock"
ep unix "$tmp/q.sock" "$tmp/b" "$tmp/lq"
aos req "$tmp/q" x >/dev/null 2>&1 && fail "a dead N/.sock fell back to N.sock"
[ "$(hits "$tmp/lq")" = 0 ] || fail "a dead N/.sock was followed by a request to N.sock"
exit 0
