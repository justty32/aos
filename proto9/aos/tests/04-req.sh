# 04-req.sh: groups 15-17 -- aos req over .sock, X.sock, .in/.out, the failures (also an argument that is not UTF-8), req never runs, a long socket path.
mkd t15; X=$D/X; mkdir $X
startsock $X/.sock:echo $D/Y.sock:echo $D/R.sock:rc3 $D/N.sock:notrailer
mkdir $D/Y $D/R $D/N
IN='in text' run aos req $X "a b" c '"q'
want "req X/.sock: argv with a blank round-trips, stdin goes over, rc 0" '[ $RC = 0 ] && [ "$OUT" = "$(printf "argv=[a b][c][\"q]\nstdin=in text")" ]'
run aos req $X ok $'\xff\xfe'
want "req with an argument that is not UTF-8: rc 2, one English line, no Python error" '[ $RC = 2 ] && [ -z "$OUT" ] && [ "$ERR" = "aos: req: argument 2 is not valid UTF-8; nothing sent" ]'
run aos req $D/Y hello
want "req Y over Y.sock" '[ $RC = 0 ] && [[ $OUT == "argv=[hello]"* ]]'
run aos req $D/R
want "req: the trailer exit 3 comes back as rc 3 and is not printed" '[ $RC = 3 ] && [ "$OUT" = three ]'
run aos req $D/N
want "req with no trailer: rc 125, stderr says ended without" '[ $RC = 125 ] && [[ $ERR == "aos: "*"ended without"* ]] && [ "$OUT" = "no trailer here" ]'
out=$(aos req $D/N 2>&1)
want "req 2>&1: the reply line comes before the note" '[ "$(printf "%s\n" "$out" | sed -n 1p)" = "no trailer here" ] && [[ $(printf "%s\n" "$out" | sed -n 2p) == "aos: "*"ended without"* ]]'
mkdir $D/none
run aos req $D/none x
want "req with no socket: rc 127, a line on stderr" '[ $RC = 127 ] && [[ $ERR == "aos: "*"takes no requests"* ]] && [ -z "$OUT" ]'
mkdir $D/dead; python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.bind(sys.argv[1])' $D/dead/.sock
run aos req $D/dead x
want "req to a socket file nobody listens on: rc 126" '[ $RC = 126 ] && [[ $ERR == "aos: "*"is not running"* ]]'
mkd t15b; X=$D/X; mkdir $X; mkfifo $X/.in $X/.out
( { IFS= read -r line; rest=$(cat); } < $X/.in; printf 'fifo got:%s:%s\n\0exit 4\n' "$line" "$rest" > $X/.out ) &
PIDS+=($!)
IN='body' run aos req $X "a b" c
want "req over .in/.out: the reply and the exit code are right" '[ $RC = 4 ] && [ "$OUT" = "fifo got:\"a b\" c:body" ]'

# 16. req never runs
mkd t16; X=$D/X; mt $X/.exec
run aos req $X a
want "req of a folder with .exec and no .sock: 127, .exec not run" '[ $RC = 127 ] && [ $(cnt) = 0 ]'

# 17. long socket path
mkd t17; X=$D; for i in 1 2 3 4; do X=$X/aaaaaaaaaaaaaaaaaaaaaaaaaaa; done; mkdir -p $X
startsock $X/.sock:echo
IN='long' run aos req $X hi
want "req over a socket path over 107 bytes works (${#X} + 6 bytes)" '[ $((${#X} + 6)) -gt 107 ] && [ $RC = 0 ] && [ "$OUT" = "$(printf "argv=[hi]\nstdin=long")" ]'
