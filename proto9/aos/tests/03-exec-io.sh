# 03-exec-io.sh: groups 12-14 -- aos exec, aos write, aos read / cat.
# 12. exec
mkd t12; X=$D/X; mt $X/.exec
run aos exec $X a b
want "exec X a b: X/.exec gets a b, AOS_OP is exec" '[ "$OUT" = "MT $X/.exec OP=exec OBJ=$X ARGV=[a][b]" ]'
mkdir $D/nomt
run aos exec $D/nomt
want "exec of a folder with no .exec: 126" '[ $RC = 126 ] && [[ $ERR == *"no exec metatable"* ]]'
run aos exec $D/nothere
want "exec of a path that is not there: 127" '[ $RC = 127 ] && [[ $ERR == *"no such file"* ]]'
printf '#!/bin/sh\necho ran\n' > $D/plain; chmod -x $D/plain
run aos exec $D/plain
want "exec of a file with no execute bit: 126" '[ $RC = 126 ] && [[ $ERR == *"not executable"* ]]'
printf 'just text\n' > $D/txt; chmod +x $D/txt
run aos exec $D/txt
want "exec of a text file with x (not a program): 126 and cannot run" '[ $RC = 126 ] && [[ $ERR == *"cannot run"* ]]'
mkd t12b; X=$D/X; mkdir $X
printf '#!/bin/sh\necho on-stdout\necho on-stderr >&2\n' > $X/.exec; chmod +x $X/.exec
run aos exec $X
want "what .exec writes to stderr stays out of stdout" '[ "$OUT" = on-stdout ] && [ "$ERR" = on-stderr ]'
printf '#!/bin/sh\necho "OBJ=${AOS_OBJ-unset} OP=${AOS_OP-unset} a=$1"\n' > $D/prog; chmod +x $D/prog
AOS_OBJ=/fake AOS_OP=read run aos exec $D/prog z
want "exec of an executable file: runs it, AOS_OBJ and AOS_OP are taken away" '[ "$OUT" = "OBJ=unset OP=unset a=z" ]'
mkd t12c; X=$D/X; mkdir $X
printf '#!/bin/sh\necho x >> "$CNT"\n[ "$(wc -l < "$CNT")" -ge 2 ] && exit 0\nexec aos exec "$AOS_OBJ"\n' > $X/.exec; chmod +x $X/.exec
run aos exec $X
want "a .exec calling aos exec on its own folder runs again (no recursion guard for exec)" '[ $RC = 0 ] && [ $(cnt) = 2 ]'

# 13. write
mkd t13; X=$D
IN='hello' run aos write $X/f
want "write F: stdin becomes the content" '[ $RC = 0 ] && [ "$(cat $X/f)" = hello ]'
python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.bind(sys.argv[1])' $X/sock
IN='x' run aos write $X/sock
want "write to a socket: rc 2, use aos req" '[ $RC = 2 ] && [[ $ERR == *"is a socket"*"aos req"* ]]'
mkd t13b; X=$D; mt $X/.create
IN='x' run aos write $X/new
want "write to a file not there, folder has .create: rc 2, F not made" '[ $RC = 2 ] && [[ $ERR == *"create metatable"* ]] && [ ! -e $X/new ]'
IN='x' run aos write $X
want "write to a folder: rc 2" '[ $RC = 2 ] && [[ $ERR == *"is a folder"* ]]'

# 14. read, cat
mkd t14; X=$D; printf 'one\n' > $X/f1; printf 'two\n' > $X/f2
run aos read $X/f1
want "read F prints F" '[ "$OUT" = one ]'
run aos cat $X/f1 $X/f2
want "cat F1 F2 (no metatables) prints both in order" '[ "$OUT" = "$(printf "one\ntwo")" ]'
mt $X/.read
run aos read $X
want "read of a folder with .read runs it" '[[ $OUT == "MT $X/.read OP=read "* ]]'
