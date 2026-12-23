#!/bin/sh
# call.sh: checks "Words that need the caller's side", "One way to call" and "Common exit codes" of base call (and call-detail) with an attached program and a fake endpoint in a temp folder; X
# is not written.
# Usage: call.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts with the probe `aos req X help` (so a folder or a stopped object fails); the rest is in its own temp folder (fake endpoint: req/test/fakeep.py).
REQ_TEST=$AOS_SPEC/req/test; . "$REQ_TEST/req-lib.sh"
want() { [ "$1" = "$2" ] || fail "$3: got '$1', expected '$2'"; }
prog() { mkdir -p "$(dirname "$1")"; printf '#!/bin/sh\n%s\n' "$2" > "$1"; chmod +x "$1"; }

# exec routes by the first word: X has no exec metatable but X/<domain> has one: it runs with the words after the domain; its AOS_OBJ is X/<domain>
D=$tmp/d; mkdir "$D"; prog "$D/a/.exec" 'echo "$AOS_OBJ|$AOS_OP|$*"'
want "$(aos exec "$D" a x 'y z' 2>&1)" "$D/a|exec|x y z" "exec X a words: the attached program of X/a"
# only the first word after X is looked at: X/a/b/.exec is never reached through aos exec X a b
mkdir "$tmp/e"; prog "$tmp/e/a/b/.exec" "touch '$tmp/ranb'"
aos exec "$tmp/e" a b >/dev/null 2>&1 && fail "aos exec X a b ran something though only X/a/b has a program"
[ ! -e "$tmp/ranb" ] || fail "aos exec reached X/a/b/.exec (only the first word counts)"
# X with its own exec metatable runs with all the words, also when the first word names a folder with a program
prog "$D/.exec" 'echo "X:$*"'; want "$(aos exec "$D" a x 2>&1)" "X:a x" "X with its own exec metatable gets all the words"
rm -f "$D/.exec"

# exit codes: the program's or the request's code is the call's (0, 1, 2, 3, and over 3 are the domain's)
for c in 0 1 2 3 9; do
  prog "$D/a/.exec" "exit $c"; aos exec "$D" a >/dev/null 2>&1; want "$?" "$c" "exit $c of an attached program through aos exec"
done
reply "$tmp/r3" 'x 3\n'; ep unix "$D/.sock" "$tmp/r3" "$tmp/l3"
aos req "$D" a >/dev/null 2>&1; want "$?" 3 "a reply that ends with x 3 through aos req"

# aos call: an attached program runs, also when X takes requests; aos itself sends nothing
prog "$D/a/.exec" 'echo "att:$*"'; n=$(hits "$tmp/l3")
want "$(aos call "$D" a x 2>&1)" "att:x" "aos call on an attached program of an object that takes requests"
want "$(hits "$tmp/l3")" "$n" "requests sent by aos call on an attached program"
# X with its own exec metatable and a sock is called neither way, with an error; nothing runs, nothing is sent
prog "$D/.exec" "touch '$tmp/ran'"
out=$(aos call "$D" a 2>&1); rc=$?
[ "$rc" -ne 0 ] && [ ! -e "$tmp/ran" ] && [ "$(hits "$tmp/l3")" = "$n" ] || fail "aos call on an object that takes both: exit $rc, ran=$([ -e "$tmp/ran" ] && echo yes || echo no), hits changed"
printf '%s' "$out" | grep -q 'exec' && printf '%s' "$out" | grep -q 'req' || fail "aos call did not ask for an explicit exec or req: '$out'"
# only one way there: aos call takes it
mkdir "$tmp/g"; reply "$tmp/rg" 'o 2\nokx 0\n'; ep unix "$tmp/g/.sock" "$tmp/rg" "$tmp/lg"
want "$(aos call "$tmp/g" x 2>&1)" ok "aos call on an object that only takes requests"
prog "$tmp/h/.exec" 'echo "run:$*"'; want "$(aos call "$tmp/h" q 2>&1)" "run:q" "aos call on an object that only runs"

# a request that cannot connect fails without running the object; a run that cannot start fails without sending a request
mkdir "$tmp/s"; python3 "$REQ_TEST/fakeep.py" stale "$tmp/s/.sock"; prog "$tmp/s/.exec" "touch '$tmp/ran2'"
aos req "$tmp/s" x >/dev/null 2>&1 && fail "a request to a sock nobody answers succeeded"
[ ! -e "$tmp/ran2" ] || fail "a request that could not connect ran the object"
n=$(hits "$tmp/lg"); aos exec "$tmp/g" x >/dev/null 2>&1 && fail "a run of an object with no program succeeded"
[ "$(hits "$tmp/lg")" = "$n" ] || fail "a run that could not start sent a request"
exit 0
