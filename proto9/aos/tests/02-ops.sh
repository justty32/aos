# 02-ops.sh: groups 5-11 -- ls, rm, mkdir/touch, wstat/mv, mv across folders, several paths, the recursion guard.
# 5. aos ls X
mkd t5; X=$D; mt $X/.ls
run aos ls -l -a $X
want "ls X with .ls: runs it, AOS_OBJ is X and AOS_OP is read" '[ "$OUT" = "MT $X/.ls OP=read OBJ=$X ARGV=[-l][-a]" ]'
mkd t5b; X=$D; echo hi > $X/f1; mkdir $X/sub; echo y > $X/sub/f2
run aos ls -l $X; a=$OUT; ls -l $X > $T/ref
want "ls X without .ls: the same output as ls X" '[ "$a" = "$(cat $T/ref)" ] && [ -n "$a" ]'
run aos ls
want "ls with no path lists the current folder" '[ $RC = 0 ]'

# 6. rm X/a
mkd t6; X=$D; mt $X/.remove; mt $X/a/.remove
run aos rm $X/a
want "rm X/a runs X/.remove with a as argv 1" '[ "$OUT" = "MT $X/.remove OP=remove OBJ=$X ARGV=[a]" ]'
want "rm X/a does not run X/a/.remove" '[ $(cnt) = 1 ]'
run aos rm -r $X/a
want "rm keeps the other options after the name" '[ "$OUT" = "MT $X/.remove OP=remove OBJ=$X ARGV=[a][-r]" ]'

# 7. mkdir, touch
mkd t7; X=$D; mt $X/.create
run aos mkdir $X/b; a=$OUT
want "mkdir X/b: X/.create gets b -d" '[ "$a" = "MT $X/.create OP=create OBJ=$X ARGV=[b][-d]" ]'
run aos touch $X/c
want "touch X/c: X/.create gets c" '[ "$OUT" = "MT $X/.create OP=create OBJ=$X ARGV=[c]" ]'
run aos create -d $X/e
want "create -d X/e: X/.create gets e -d" '[ "$OUT" = "MT $X/.create OP=create OBJ=$X ARGV=[e][-d]" ]'
mkd t7b; X=$D
run aos mkdir $X/b; aos touch $X/c
want "mkdir and touch without .create do the real thing" '[ -d $X/b ] && [ -f $X/c ]'

# 8. wstat, mv in one folder
mkd t8; X=$D; mt $X/.wstat; touch $X/a
run aos wstat $X/a name=b
want "wstat X/a name=b runs X/.wstat with a name=b" '[ "$OUT" = "MT $X/.wstat OP=wstat OBJ=$X ARGV=[a][name=b]" ]'
run aos mv $X/a $X/b
want "mv X/a X/b (one folder) runs X/.wstat with a name=b" '[ "$OUT" = "MT $X/.wstat OP=wstat OBJ=$X ARGV=[a][name=b]" ]'
mkd t8b; X=$D; touch $X/a $X/m
run aos wstat $X/a name=b; aos wstat $X/m mode=600
want "wstat without .wstat renames and chmods" '[ -f $X/b ] && [ ! -e $X/a ] && [ "$(stat -c %a $X/m)" = 600 ]'
run aos wstat $X/b name=x/y
want "wstat name with a / is refused (rc 2)" '[ $RC = 2 ] && [ -f $X/b ]'

# 9. mv across folders
mkd t9; X=$D/X; Y=$D/Y; mkdir $X $Y; touch $X/a; mt $X/.remove
run aos mv $X/a $Y/a
want "mv X/a Y/a with X/.remove: rc 2, nothing moved" '[ $RC = 2 ] && [[ $ERR == *"mv across folders"* ]] && [ -f $X/a ] && [ ! -e $Y/a ]'
mkd t9b; X=$D/X; Y=$D/Y; mkdir $X $Y; touch $X/a
run aos mv $X/a $Y/a
want "mv X/a Y/a with no metatables: moved" '[ $RC = 0 ] && [ ! -e $X/a ] && [ -f $Y/a ]'

# 10. several paths
mkd t10; X=$D; touch $X/p $X/q; mkdir $X/m; mt $X/m/.ls
run aos ls $X/p $X/q; a=$OUT; ls $X/p $X/q > $T/ref
want "ls P Q with no metatable: handed to ls" '[ "$a" = "$(cat $T/ref)" ]'
run aos ls $X/p $X/m
want "ls P M with a metatable in M: rc 2, nothing run" '[ $RC = 2 ] && [[ $ERR == *"more than one path"* ]] && [ $(cnt) = 0 ]'

# 11. recursion guard
mkd t11; X=$D; touch $X/inside
printf '#!/bin/sh\nexec aos ls "$AOS_OBJ"\n' > $X/.ls; chmod +x $X/.ls
run aos ls $X
want "a .ls that calls aos ls on its own folder gets the plain ls" '[ "$OUT" = inside ] && [ $RC = 0 ]'
