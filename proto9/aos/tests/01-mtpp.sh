# 01-mtpp.sh: groups 1-4 -- AOS_MTPP prefixes, refused segments, what does not count as a metatable, read's two names.
# 1. AOS_MTPP
mkd t1; X=$D; mt $X/.ls
run aos ls $X
want "AOS_MTPP unset: .ls is found" '[ $RC = 0 ] && [[ $OUT == "MT $X/.ls "* ]]'
mt $X/.aosls; mt $X/.aos/ls
AOS_MTPP=.aos run aos ls $X; r1=$OUT
rm $X/.aosls; AOS_MTPP=.aos run aos ls $X; r2=$OUT
rm $X/.aos/ls; AOS_MTPP=.aos run aos ls $X; r3=$OUT
want "AOS_MTPP=.aos: .aosls, then .aos/ls, then .ls" '[[ $r1 == "MT $X/.aosls "* && $r2 == "MT $X/.aos/ls "* && $r3 == "MT $X/.ls "* ]]'
mt $X/.aosls
AOS_MTPP=.aos/ run aos ls $X
want "AOS_MTPP=.aos/: .aosls is not tried" '[[ $OUT == "MT $X/.ls "* ]]'
mt $X/.aos/ls
AOS_MTPP=.aos/ run aos ls $X
want "AOS_MTPP=.aos/: .aos/ls is found" '[[ $OUT == "MT $X/.aos/ls "* ]]'
rm -r $X/.aos $X/.aosls
AOS_MTPP= run aos ls $X; e1=$OUT
AOS_MTPP=::: run aos ls $X; e2=$OUT
mt $X/.aosls
AOS_MTPP=:.aos: run aos ls $X; e3=$OUT
want "empty segments and an empty AOS_MTPP count as not written" '[[ $e1 == "MT $X/.ls "* && $e2 == "MT $X/.ls "* && $e3 == "MT $X/.aosls "* ]]'

# 2. refused segments
for seg in /x a/../b ..; do
  AOS_MTPP=$seg run aos ls $X
  want "AOS_MTPP=$seg is refused: rc 2 and an English line" '[ $RC = 2 ] && [[ $ERR == "aos: AOS_MTPP:"*refused* ]] && [ -z "$OUT" ]'
done
mkd t2; mt $D/.exec
AOS_MTPP=/x run aos exec $D
want "AOS_MTPP=/x aos exec FOLDER-WITH-.exec: rc 2, nothing run" '[ $RC = 2 ] && [ $(cnt) = 0 ]'

# 3. what does not count
mkd t3; X=$D; : > $CNT
printf '#!/bin/sh\necho ran\n' > $X/.ls; chmod -x $X/.ls; echo f > $X/file
run aos ls $X
want "a .ls with no execute bit does not count (plain ls)" '[ "$OUT" = file ]'
chmod +x $X/.ls; rm $X/.ls; mkdir $X/.ls; chmod +x $X/.ls
run aos ls $X
want "a .ls that is a folder does not count" '[ "$OUT" = file ]'
rmdir $X/.ls; mt $X/real-ls; ln -s real-ls $X/.ls
run aos ls $X
want "a .ls that is a link to an executable counts" '[[ $OUT == "MT $X/.ls "* ]]'

# 4. read has two names
mkd t4; X=$D; mt $X/.read; mt $X/.ls
run aos ls $X; a=$OUT
rm $X/.ls; run aos ls $X
want "same prefix: .ls before .read (and .read alone also answers)" '[[ $a == "MT $X/.ls "* && $OUT == "MT $X/.read "* ]]'
