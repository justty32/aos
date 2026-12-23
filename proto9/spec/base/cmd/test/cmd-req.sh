#!/bin/sh
# cmd-req.sh: checks "aos req" and "aos call" of base/cmd req on the aos executable with fake endpoints in a temp folder:
# the six places, frames printed at once, 127, 126, 125, both sides of call, call chooses once.
# Usage: cmd-req.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base/cmd folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts with the probe `aos -h` (so a folder or a stopped object fails); then works only in its own temp folder (fake endpoints: cmd-ep.py, req/test/fakeep.py).
. "${AOS_SPEC:?}/test/cmd-lib.sh"
CE=$T/cmd-ep.py
cep() { python3 "$CE" "$@" & pids="$pids $!"; }
wait_for() { i=0; while [ ! -e "$1" ] && [ "$i" -lt 30 ]; do sleep 0.1; i=$((i + 1)); done; [ -e "$1" ] || fail "no endpoint at $1"; }
body() { reply "$tmp/rep-$1" "o ${#1}\n$1x 0\n"; }
D=$tmp/d; mkdir "$D"

# the six places, in order; each answers its own name and the request goes only to the one used
for n in self meta dsock xsock din xin; do body $n; done
ep unix "$tmp/self" "$tmp/rep-self" "$tmp/l-self"
want "$("$A" req "$tmp/self" x 2>&1)" self "X itself is a sock"
mkdir "$tmp/m"; ep unix "$tmp/m/a.sock" "$tmp/rep-meta" "$tmp/l-meta"; ep unix "$tmp/m/.sock" "$tmp/rep-dsock" "$tmp/l-dsock"
ep unix "$tmp/m.sock" "$tmp/rep-xsock" "$tmp/l-xsock"; mkdir "$tmp/m.d"
mkdir "$tmp/f"; cep fifos "$tmp/f/.in" "$tmp/f/.out" "$tmp/rep-din" "$tmp/l-din"; wait_for "$tmp/f/.out"
mkdir "$tmp/h"; cep fifos "$tmp/h.in" "$tmp/h.out" "$tmp/rep-xin" "$tmp/l-xin"; wait_for "$tmp/h.out"
want "$("$A" req "$tmp/m" x 2>&1)" dsock "X/.sock before X.sock"
echo '{"mapping": {".sock": "a.sock"}}' > "$tmp/m/meta.json"; want "$("$A" req "$tmp/m" x 2>&1)" meta "the .sock of X's meta before X/.sock"
rm "$tmp/m/meta.json" "$tmp/m/.sock"; want "$("$A" req "$tmp/m" x 2>&1)" xsock "X.sock before X/.in and X/.out"
mkdir "$tmp/mm"; ep unix "$tmp/mm/.sock" "$tmp/rep-dsock" "$tmp/l-mm"; mkfifo "$tmp/mm/.in" "$tmp/mm/.out"
want "$("$A" req "$tmp/mm" x 2>&1)" dsock "X/.sock before X/.in and X/.out"
want "$("$A" req "$tmp/f" x 2>&1)" din "X/.in and X/.out"
want "$("$A" req "$tmp/h" x 2>&1)" xin "X.in and X.out (X/.in and X/.out are not there)"
[ "$(hits "$tmp/l-xsock")" = 1 ] && [ "$(hits "$tmp/l-meta")" = 1 ] && [ "$(hits "$tmp/l-self")" = 1 ] || fail "a place was asked more than once, or a place not used was asked"

# the o frame goes to stdout and the e frame to stderr at once (not at the end); N of the end frame is the exit code; stdin is sent after the first line
cep gate "$tmp/g.sock" "$tmp/gate"; wait_for "$tmp/g.sock"
: > "$tmp/go"; : > "$tmp/ge"; "$A" req "$tmp/g.sock" x >"$tmp/go" 2>"$tmp/ge" & gp=$!; i=0
while [ "$i" -lt 40 ] && { [ "$(cat "$tmp/go")" != ab ] || [ "$(cat "$tmp/ge")" != cd ]; }; do sleep 0.1; i=$((i + 1)); done
[ "$(cat "$tmp/go")" = ab ] && [ "$(cat "$tmp/ge")" = cd ] || { touch "$tmp/gate"; fail "frames were not printed before the end frame: stdout '$(cat "$tmp/go")' stderr '$(cat "$tmp/ge")'"; }
touch "$tmp/gate"; wait $gp; want "$?" 3 "exit code from the end frame"

# the other side closes first: the stdin not yet sent is dropped, no error
cep early "$tmp/e.sock"; wait_for "$tmp/e.sock"
out=$(head -c 5000000 /dev/zero 2>/dev/null | "$A" req "$tmp/e.sock" x 2>&1); r=$?
[ "$out" = ok ] && [ "$r" -eq 0 ] || fail "the other side closed first: out '$out' exit $r, expected ok and 0"
# a sock path over the usual limit of sock addresses can still be connected to
L=$tmp/$(printf 'long-%.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26); mkdir "$L"
(cd "$L" && exec python3 "$FAKEEP" unix .sock "$tmp/rep-dsock" "$tmp/l-long") & pids="$pids $!"; wait_for "$L/.sock"
want "$("$A" req "$L" x 2>&1)" dsock "a sock path over 108 bytes"
# the failures: no entry 127 (and no run); cannot connect 126 with the line; incomplete 125 with the line after what came
mkdir "$tmp/n"; prog "$tmp/n/.exec" 'touch "'"$tmp"'/ran1"'
out=$("$A" req "$tmp/n" x 2>&1); r=$?; [ "$r" -eq 127 ] && [ ! -e "$tmp/ran1" ] || fail "no entry: exit $r, ran=$([ -e "$tmp/ran1" ] && echo yes)"
want "$out" "aos: $tmp/n takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests" "the 127 line"
mkdir "$tmp/s"; python3 "$FAKEEP" stale "$tmp/s/.sock"; prog "$tmp/s/.exec" 'touch "'"$tmp"'/ran2"'
out=$("$A" req "$tmp/s" x 2>&1); r=$?; [ "$r" -eq 126 ] && [ ! -e "$tmp/ran2" ] || fail "cannot connect: exit $r, ran=$([ -e "$tmp/ran2" ] && echo yes)"
case $out in "aos: $tmp/s is not running (cannot connect: "*")") ;; *) fail "the 126 line is '$out'" ;; esac
reply "$tmp/rep-bad" 'o 3\nabc'; ep unix "$tmp/b.sock" "$tmp/rep-bad" "$tmp/l-bad"
out=$("$A" req "$tmp/b.sock" x 2>/dev/null); r=$?; want "$out" abc "what came before the broken end is printed"; want "$r" 125 "incomplete reply"
"$A" req "$tmp/b.sock" x 2>&1 >/dev/null | grep -q '^aos: .*ended without' || fail "the 125 line (on stderr, after the reply)"

# aos call: X runs itself and takes requests: exit 2, nothing sent or run, one line with the file, the place, the words quoted; an attached program runs
reply "$tmp/rep-ok" 'o 2\nokx 0\n'; ep unix "$D/.sock" "$tmp/rep-ok" "$tmp/l-call"; prog "$D/.exec" 'touch "'"$tmp"'/ran3"'
out=$("$A" call "$D" a 'b c' 2>&1); r=$?
[ "$r" -eq 2 ] && [ ! -e "$tmp/ran3" ] && [ "$(hits "$tmp/l-call")" = 0 ] || fail "call with both sides: exit $r, ran or sent"
want "$out" "aos: $D answers both ways (exec: $D/.exec; req: $D/.sock); nothing done, aos call does not choose: type aos exec $D a 'b c' or aos req $D a 'b c'" "the both-sides line"
rm "$D/.exec"; prog "$D/att/.exec" 'echo "att:$*"'
want "$("$A" call "$D" att b 2>&1)" "att:b" "call runs the attached program of an X that takes requests"; want "$(hits "$tmp/l-call")" 0 "requests sent by that call"
want "$(printf 'in' | "$A" call "$D" q 2>&1)" ok "call with only the req side sends"; want "$(cat "$tmp/l-call")" "$(printf 'q\nin')" "the request of call"
rm "$D/.sock"; mkdir "$tmp/c2"; python3 "$FAKEEP" stale "$tmp/c2/.sock"; prog "$tmp/c2/a/.exec" 'touch "'"$tmp"'/ran4"'
rc 126 "call chose the request: cannot connect is 126" "$A" call "$tmp/c2" q; [ ! -e "$tmp/ran4" ] || fail "call ran X after the request failed to connect"
mkdir "$tmp/c3"; ep unix "$tmp/c3/.sock" "$tmp/rep-bad" "$tmp/l-c3"; rc 125 "call chose the request: incomplete reply is 125" "$A" call "$tmp/c3" q
prog "$tmp/c4/.exec" 'echo "run:$*"'; want "$("$A" call "$tmp/c4" 1 '2 3' 2>&1)" "run:1 2 3" "call with only the exec side runs"

# an empty X is exit 2 and nothing is sent, also from inside a folder that takes requests; "." there does get through
mkdir "$tmp/c5"; ep unix "$tmp/c5/.sock" "$tmp/rep-ok" "$tmp/l-c5"
for op in req call; do
  (cd "$tmp/c5" && rc 2 "$op with an empty X" "$A" "$op" "" q) || exit 1
done
want "$(hits "$tmp/l-c5")" 0 "requests sent with an empty X"
want "$(cd "$tmp/c5" && "$A" req . q 2>&1)" ok "req . sends"
exit 0
