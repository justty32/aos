# 05-which-usage.sh: groups 18-21 -- aos which, wrong usage, aos' own words on stderr, line counts.
# 18. which
mkd t18; X=$D; mt $X/.ls; mkdir $X/e; : > $CNT
run aos which ls $X
want "which ls X with .ls: rc 0 and the absolute path of the metatable" '[ $RC = 0 ] && [ "$OUT" = "ls $X: $X/.ls" ]'
cd $X; run aos which ls .; cd "$A"
want "which with a relative path prints the metatable as an absolute path" '[ $RC = 0 ] && [ "$OUT" = "ls .: $X/.ls" ]'
run aos which ls $X/e
want "which ls on a folder with no metatable: rc 1, default (ls)" '[ $RC = 1 ] && [ "$OUT" = "ls $X/e: default (ls)" ]'
run aos which rm $X/e/a
want "which rm P with no metatable: rc 1, default (rm)" '[ $RC = 1 ] && [ "$OUT" = "rm $X/e/a: default (rm)" ]'
AOS_MTPP=.aos run aos which -a ls $X
want "which -a lists every candidate with yes or no" '[ $RC = 0 ] && [ "$OUT" = "$(printf "%s/.aosls no\n%s/.aos/ls no\n%s/.aosread no\n%s/.aos/read no\n%s/.ls yes\n%s/.read no" $X $X $X $X $X $X)" ]'
run aos which --any $X
want "which --any on a folder with .ls: rc 0, prints nothing" '[ $RC = 0 ] && [ -z "$OUT" ]'
mt $X/e/.remove
run aos which --any $X/e; a=$RC
run aos which --any $X/e/..; 
want "which --any: a folder with .remove gives 0" '[ $a = 0 ]'
mkdir $X/empty; run aos which --any $X/empty
want "which --any on an empty folder: rc 1, prints nothing" '[ $RC = 1 ] && [ -z "$OUT$ERR" ]'
run aos which ls $X/e/nope $X
want "which with several paths: one line each, rc 0 when one has a metatable" '[ $RC = 0 ] && [ "$(printf %s "$OUT" | wc -l)" = 1 ] && [[ $OUT == *"ls $X: $X/.ls" ]]'
run aos which mv $X/e/a $X/e/b
want "which mv A B (one folder) finds .wstat if any, else default (mv)" '[ $RC = 1 ] && [ "$OUT" = "mv $X/e/a $X/e/b: default (mv)" ]'
run aos which exec $X
want "which exec on a folder with no .exec: refused line, rc 1" '[ $RC = 1 ] && [[ $OUT == "exec $X: refused ("* ]]'
AOS_MTPP=/x run aos which ls $X
want "which with a refused AOS_MTPP: rc 2 and the English line" '[ $RC = 2 ] && [[ $ERR == "aos: AOS_MTPP:"*refused* ]]'
want "which ran nothing (the counter is still 0)" '[ $(cnt) = 0 ]'

# 19. wrong usage
run aos
want "aos with no arguments and no terminal: rc 2 and the usage" '[ $RC = 2 ] && [[ $ERR == *"usage: aos"* ]]'
run aos frob
want "aos frob: rc 2" '[ $RC = 2 ] && [[ $ERR == "aos: unknown subcommand: frob"* ]]'
run aos exec
want "aos exec with no X: rc 2" '[ $RC = 2 ]'
run aos req
want "aos req with no X: rc 2" '[ $RC = 2 ]'
run aos -h
want "aos -h prints the usage (rc 0)" '[ $RC = 0 ] && [[ $ERR == "usage: aos"* ]]'

# 20. aos' own words go to stderr
run aos exec /nonexistent 2>/dev/null
want "aos exec /nonexistent 2>/dev/null: stdout is empty" '[ -z "$OUT" ] && [ $RC = 127 ]'

# 21. sizes
for f in "$A"/aos "$A"/*.py "$A"/test.sh "$A"/tests/*; do
  n=$(wc -l < "$f"); want "wc -l $(basename "$f") = $n, at most 300" '[ $n -le 300 ]'
done
