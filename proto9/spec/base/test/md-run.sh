#!/bin/sh
# md-run.sh: checks "Who runs the metatable program", "Recursion guard" and "exec" of base main-detail with real metatable programs in a temp folder (argv, env, cwd, exit code, AOS_MT_BUSY); X
# is not written.
# Usage: md-run.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts with the probe `aos req X help` (so a folder or a stopped object fails); then works only in its own temp folder through aos stat/ls/write/create/mkdir/rm/wstat/exec.
REQ_TEST=$AOS_SPEC/req/test; . "$REQ_TEST/req-lib.sh"
D=$tmp/t; mkdir "$D"; cd "$D" || exit 1
want() { [ "$1" = "$2" ] || fail "$3: got '$1', expected '$2'"; }
# mt NAME BODY: an executable metatable program .NAME in D
mt() { printf '#!/bin/sh\n%s\n' "$2" > "$D/.$1"; chmod +x "$D/.$1"; }

# argv, AOS_OBJ and AOS_OP: stat/read/write/exec get the user's arguments as they are; create/remove/wstat get the name first (create -d adds -d)
for op in stat read; do mt "$op" 'echo "$AOS_OP|$AOS_OBJ|$*"'; done
want "$(aos stat "$D" -x -y 2>&1)" "stat|$D|-x -y" "stat's argv and env"
want "$(aos cat "$D" -n 2>&1)" "read|$D|-n" "read's argv and env"
mt write 'echo "$AOS_OP|$*|$(cat)"'; want "$(printf 'body' | aos write "$D" 2>&1)" "write||body" "write: stdin is the content"
mt create 'echo "$AOS_OP|$*"'; want "$(aos create "$D/n1" 2>&1)" "create|n1" "create: the name only"
want "$(aos mkdir "$D/n2" 2>&1)" "create|n2 -d" "mkdir: the name, then -d"
mt remove 'echo "$AOS_OP|$*"'; want "$(aos rm -f "$D/n1" 2>&1)" "remove|n1 -f" "remove: the name, then the options"
mt wstat 'echo "$AOS_OP|$*"'; want "$(aos wstat "$D/n1" name=z 2>&1)" "wstat|n1 name=z" "wstat: the name, then name="
want "$(aos wstat "$D/n1" mode=600 2>&1)" "wstat|n1 mode=600" "wstat: the name, then mode="
# a name inside a folder asks the folder's own metatable, not the name's: remove D/sub/x looks at D/sub
mkdir "$D/sub"; printf '#!/bin/sh\necho sub-remove\n' > "$D/sub/.remove"; chmod +x "$D/sub/.remove"
want "$(aos rm "$D/sub/x" 2>&1)" sub-remove "remove of a name looks at the folder holding it"
# the exit code is the program's; cwd is the caller's; env is the caller's plus the two; a link is not resolved
mt stat 'echo "$PWD|${MYVAR-unset}"; exit 7'; mkdir "$tmp/cwd"
out=$(cd "$tmp/cwd" && MYVAR=mine aos stat "$D" 2>&1); rc=$?
want "$rc" 7 "stat exit code"; want "$out" "$(cd "$tmp/cwd" && pwd -P)|mine" "cwd and env of the caller"
ln -s "$D" "$tmp/L"; mt read 'echo "$AOS_OBJ"'; want "$(aos ls "$tmp/L" 2>&1)" "$tmp/L" "AOS_OBJ through a link"
# exec of an executable file: AOS_OBJ and AOS_OP of the caller are removed; an exec metatable gets them
printf '#!/bin/sh\necho "${AOS_OBJ-no}|${AOS_OP-no}"\n' > "$tmp/prog"; chmod +x "$tmp/prog"
want "$(AOS_OBJ=junk AOS_OP=junk aos exec "$tmp/prog" 2>&1)" "no|no" "exec of a file kept AOS_OBJ/AOS_OP"
mt exec 'echo "$AOS_OP|$AOS_OBJ|$*"'; want "$(aos exec "$D" a b 2>&1)" "exec|$D|a b" "exec metatable: argv and env"

# the recursion guard: the same operation on the same object inside the program is the default; a link is another entry; AOS_MT_BUSY has "<operation> <path>"
rm -f "$D"/.*[a-z]; touch "$D/visible"; : > "$tmp/log"
mt read 'echo "$AOS_OBJ" >> '"$tmp/log"'; echo "$AOS_MT_BUSY"; aos ls "$AOS_OBJ"'
out=$(aos ls "$D" 2>&1)
want "$(wc -l < "$tmp/log")" 1 "the same op on the same object inside ran the metatable again"
printf '%s\n' "$out" | grep -qx "read $D" || fail "AOS_MT_BUSY lacks 'read $D': '$out'"
printf '%s\n' "$out" | grep -qx visible || fail "the inner ls did not do the default listing"
mt read 'echo "$AOS_OBJ" >> '"$tmp/log"'; if [ "$AOS_OBJ" = "'"$tmp/L"'" ]; then aos ls "'"$D"'"; else aos ls "'"$tmp/L"'"; fi'
: > "$tmp/log"; aos ls "$tmp/L" >/dev/null 2>&1
want "$(wc -l < "$tmp/log")" 2 "the same folder through a link is another entry: one more level, then the default"
# exec is exempt: a program may run itself with other argv, and gets no entry
mt exec 'if [ "$1" = a ]; then aos exec "$AOS_OBJ" b; else echo "b:${AOS_MT_BUSY-nobusy}"; fi'
want "$(aos exec "$D" a 2>&1)" "b:nobusy" "exec runs itself again and adds no AOS_MT_BUSY entry"
exit 0
