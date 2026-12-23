#!/bin/sh
# cmd-main.sh: checks "Dispatch by the seven base operations" of base/cmd main on the aos executable in a temp folder of its own: the defaults of write, create, remove, wstat, several paths, mv, exec.
# Usage: cmd-main.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base/cmd folder). Exit 0: all hold; 1: the first that fails (named on stderr).
# Starts with the probe `aos -h` (so a folder or a stopped object fails); then works only in its own temp folder.
. "${AOS_SPEC:?}/test/cmd-lib.sh"
D=$tmp/d; mkdir "$D"; cd "$D" || exit 1

# write: all of stdin is the content, a missing file is made, an old content is replaced; a folder is refused; a missing name where the folder has a create metatable is refused
printf 'one\n\nx' | "$A" write "$D/f" || fail "write of a new file failed"; same "$D/f" 'one\n\nx'
printf 'a' | "$A" write "$D/f"; same "$D/f" 'a'
"$A" write "$D/f" </dev/null; same "$D/f" ''
printf 'x' | "$A" write "$D" >/dev/null 2>&1; [ $? -eq 2 ] || fail "write to a folder did not exit 2"
mkdir "$D/c"; mt "$D/c" create 'exit 0'
printf 'x' | "$A" write "$D/c/new" >/dev/null 2>&1; [ $? -eq 2 ] && [ ! -e "$D/c/new" ] || fail "write of a missing name in a folder with a create metatable did not exit 2 and stop"
touch "$D/c/old"; printf 'x' | "$A" write "$D/c/old" || fail "write of an existing file in a folder with a create metatable failed"; same "$D/c/old" 'x'
python3 "$FAKEEP" stale "$D/s.sock"; printf 'x' | "$A" write "$D/s.sock" >/dev/null 2>&1; [ $? -eq 2 ] || fail "write to a sock did not exit 2"

# write and options: without a metatable any option is exit 2 and nothing is written; after -- a "-" word is a path; a write metatable still gets the option
mkdir "$tmp/wo" "$tmp/wm"; printf 'keep' > "$tmp/wo/f"
printf 'x' | "$A" write --append "$tmp/wo/f" >/dev/null 2>&1; [ $? -eq 2 ] || fail "write --append of an existing file did not exit 2"; same "$tmp/wo/f" 'keep'
printf 'x' | "$A" write --append "$tmp/wo/new" >/dev/null 2>&1; [ $? -eq 2 ] && [ ! -e "$tmp/wo/new" ] || fail "write --append of a missing file did not exit 2 and stop"
(cd "$tmp/wo" && printf 'y' | "$A" write -- -x) || fail "write -- -x failed"; same "$tmp/wo/-x" 'y'
mt "$tmp/wm" write 'echo "got:$*" > "$AOS_OBJ/wopt"'
"$A" write --append "$tmp/wm" </dev/null || fail "write --append with a write metatable failed"; same "$tmp/wm/wopt" 'got:--append\n'

# create, touch, mkdir, remove, rm: the ordinary commands, options kept
"$A" create "$D/n1" && "$A" touch "$D/n2" && [ -f "$D/n1" ] && [ -f "$D/n2" ] || fail "create or touch did not make a file"
"$A" create -d "$D/d1" && "$A" mkdir "$D/d2" && "$A" mkdir -p "$D/p/q/r" && [ -d "$D/d1" ] && [ -d "$D/d2" ] && [ -d "$D/p/q/r" ] || fail "create -d, mkdir or mkdir -p did not make a folder"
"$A" rm "$D/n1" && "$A" remove "$D/n2" && [ ! -e "$D/n1" ] && [ ! -e "$D/n2" ] || fail "rm or remove did not remove a file"
rc 0 "rm -f of a missing name" "$A" rm -f "$D/nothere"
"$A" rm "$D/nothere" >/dev/null 2>&1 && fail "rm of a missing name exited 0"
"$A" rm -r "$D/p" && [ ! -e "$D/p" ] || fail "rm -r did not remove a folder"

# wstat: name= renames inside the folder, a / in the new name is exit 2, mode= is chmod
touch "$D/w"; "$A" wstat "$D/w" name=w2 && [ ! -e "$D/w" ] && [ -f "$D/w2" ] || fail "wstat name= did not rename"
rc 2 "wstat name= with a /" "$A" wstat "$D/w2" name=d1/w3; [ -f "$D/w2" ] && [ ! -e "$D/d1/w3" ] || fail "wstat name= with a / changed something"
"$A" wstat "$D/w2" mode=640 && want "$(stat -c %a "$D/w2")" 640 "wstat mode="
"$A" wstat "$D/w2" mode=600 && want "$(stat -c %a "$D/w2")" 600 "wstat mode= again"

# several paths: no metatable, the list goes to the ordinary command (read and cat: each in turn); any metatable: exit 2, nothing done, one aos: line on stderr
"$A" touch "$D/t1" "$D/t2" && "$A" mkdir "$D/m1" "$D/m2" && [ -f "$D/t1" ] && [ -f "$D/t2" ] && [ -d "$D/m1" ] && [ -d "$D/m2" ] || fail "touch or mkdir of two paths"
"$A" rm "$D/t1" "$D/t2" && [ ! -e "$D/t1" ] && [ ! -e "$D/t2" ] || fail "rm of two paths"
mkdir "$D/m"; touch "$D/m/x" "$D/y"; mt "$D/m" remove 'echo ran >> "$0.log"'
out=$("$A" rm "$D/m/x" "$D/y" 2>"$tmp/err"); r=$?
[ "$r" -eq 2 ] && [ -z "$out" ] && [ -e "$D/m/x" ] && [ -e "$D/y" ] && [ ! -e "$D/m/.remove.log" ] || fail "rm of two paths with a remove metatable: exit $r, did not stop"
[ "$(wc -l < "$tmp/err")" -eq 1 ] && grep -q '^aos: ' "$tmp/err" || fail "the refusal is not one aos: line: $(cat "$tmp/err")"
mkdir "$D/r"; mt "$D/r" read 'echo ran'
for op in ls cat; do
  out=$("$A" "$op" "$D/r" "$D/m" 2>&1); r=$?; [ "$r" -eq 2 ] && ! printf '%s' "$out" | grep -q '^ran' || fail "$op of two paths, one with a read metatable: exit $r '$out'"
done
mt "$D/m" stat 'echo ran'; rc 2 "stat of two paths, one with a stat metatable" "$A" stat "$D/m" "$D/y"

# aos mv, the same folder: no wstat metatable there: ordinary mv (a remove or create metatable there does not matter); a wstat metatable gets "<A> name=<B>" and nothing is moved
touch "$D/a"; "$A" mv "$D/a" "$D/b" && [ ! -e "$D/a" ] && [ -e "$D/b" ] || fail "mv inside a folder without metatables"
mt "$D" remove 'echo ran >> "$AOS_OBJ/rlog"'; mt "$D" create 'echo ran >> "$AOS_OBJ/rlog"'
"$A" mv "$D/b" "$D/a" && [ -e "$D/a" ] && [ ! -e "$D/rlog" ] || fail "mv inside a folder with remove and create metatables only"
rm "$D/.remove" "$D/.create"; mt "$D" wstat 'echo "$*" > "$AOS_OBJ/wlog"'
"$A" mv "$D/a" "$D/b" && [ -e "$D/a" ] && [ ! -e "$D/b" ] && same "$D/wlog" 'a name=b\n' || fail "mv inside a folder with a wstat metatable did not run it with 'a name=b'"
rm "$D/.wstat" "$D/wlog"

# aos mv across folders or into a folder: any remove, create or wstat metatable in the source or the destination folder refuses (exit 2, nothing moved); other metatables do not
mkdir "$D/S" "$D/U"; touch "$D/S/f" "$D/S/g"
mt "$D/S" read 'exit 9'; mt "$D/U" stat 'exit 9'
"$A" mv "$D/S/f" "$D/U/f" && [ -e "$D/U/f" ] && [ ! -e "$D/S/f" ] || fail "mv across folders with a read and a stat metatable only"
for m in remove create wstat; do
  mt "$D/S" "$m" 'exit 9'; rc 2 "mv out of a folder with a $m metatable" "$A" mv "$D/S/g" "$D/U/g"; [ -e "$D/S/g" ] && [ ! -e "$D/U/g" ] || fail "mv out of a $m folder moved"; rm "$D/S/.$m"
  mt "$D/U" "$m" 'exit 9'; rc 2 "mv into a folder with a $m metatable" "$A" mv "$D/S/g" "$D/U/g"; [ -e "$D/S/g" ] && [ ! -e "$D/U/g" ] || fail "mv into a $m folder moved"
  rc 2 "mv into an existing folder with a $m metatable" "$A" mv "$D/S/g" "$D/U"; [ -e "$D/S/g" ] && [ ! -e "$D/U/g" ] || fail "mv into an existing $m folder moved"; rm "$D/U/.$m"
done
"$A" mv "$D/S/g" "$D/U" && [ -e "$D/U/g" ] && [ ! -e "$D/S/g" ] || fail "mv into an existing folder without metatables"
# three paths: judged as across folders, every source's folder is checked
touch "$D/S/h" "$D/S/i"; mkdir "$D/V"; touch "$D/V/j"; mt "$D/V" remove 'exit 9'
rc 2 "mv of three paths, one source folder with a remove metatable" "$A" mv "$D/S/h" "$D/V/j" "$D/U"; [ -e "$D/S/h" ] && [ -e "$D/V/j" ] && [ ! -e "$D/U/h" ] || fail "three paths: something moved"
"$A" mv "$D/S/h" "$D/S/i" "$D/U" && [ -e "$D/U/h" ] && [ -e "$D/U/i" ] || fail "mv of two files into a folder without metatables"

# exec: the words after X are not parsed (an option is a word); no other subcommand can be added
prog "$D/prog" 'echo "$#:$*"'; want "$("$A" exec "$D/prog" -h -- -x '' 2>&1)" "4:-h -- -x " "exec passes every word after X"
prog "$tmp/bin/aos-xyz-$$" 'echo ran > "'"$tmp"'/xyz"'; PATH=$tmp/bin:$PATH "$A" "xyz-$$" >/dev/null 2>&1; r=$?
[ "$r" -eq 2 ] && [ ! -e "$tmp/xyz" ] || fail "an executable aos-<name> on PATH became a subcommand (exit $r)"
exit 0
