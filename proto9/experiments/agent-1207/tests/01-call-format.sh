# tests/01-call-format.sh: run.sh section 1 (call format v0.0.9); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 1. call format v0.0.9"
xt "1.2 self-exec a file (N <argv>)" 0 '"name": "echo"' "$C" "$ME/tools/echo" tooldef
xt "1.2 self-exec a folder (N/.exec <argv>)" 0 'fake-llm --model alice-1' "$C" "$S" agent llm
IN='stdin is ignored' xt "1.4 S/agent cannot be called, so S/agent llm goes down to S/agent/llm, a plain file: printed as is" 0 '^\.\./\.\./\.\./fake-llm --model alice-1$' "$C" "$S/agent" llm
c "1.4 ... (just its content)" [ "$OUT" = "$(cat "$S/agent/llm")" ]
IN='ignored' xt "1.4 a plain file as the root: printed; the rest of argv and stdin are ignored" 0 '^\.\./\.\./\.\./fake-llm --model alice-1$' "$C" "$S/agent/llm" more args
xt "1.4 base spec 0.3.0 rule 4: deep first by default: look sub x -> look/sub/.exec gets x (not look/.exec)" 0 '^sub-exec: x$' "$C" "$W/look" sub x
xt "1.4 ... N/a when given as the root" 0 '^sub-exec: x$' "$C" "$W/look/sub" x
xt "1.4 never up: look/nosuch cannot be called -> nothing (look/.exec above it is not tried)" E127 'nothing to call at .*look/nosuch \(looked down only' "$C" "$W/look/nosuch" x
xt "1.4 ... nor S/agent/nosuch (S/.exec is above)" E127 'nothing to call' "$C" "$S/agent/nosuch"
xt "1.4 a plain file counts last: look notes -> look/.exec gets 'notes' (look/notes is not printed while look is callable)" 0 '^look-exec: notes$' "$C" "$W/look" notes
xt "1.4 ... the same with more argv: look notes extra -> look/.exec gets it all" 0 '^look-exec: notes extra$' "$C" "$W/look" notes extra
xt "1.4 ... nothing callable on the way and the deepest is a folder: S/agent tools -> nothing to call" E127 'nothing to call' "$C" "$S/agent" tools
xt "1.4 going down stops where nothing is there: look nosub x -> look/.exec gets it all" 0 '^look-exec: nosub x$' "$C" "$W/look" nosub x
xt "1.4 ... and at the first name that is not plain: look -x sub -> look/.exec (a leading -)" 0 '^look-exec: -x sub$' "$C" "$W/look" -x sub
xt "1.4 ... look .. look sub -> look/.exec (.. is not walked)" 0 '^look-exec: \.\. look sub$' "$C" "$W/look" .. look sub
xt "1.4 ... look . sub -> look/.exec (. is not walked)" 0 '^look-exec: \. sub$' "$C" "$W/look" . sub
xt "1.4 ... look sub/../sub x -> look/.exec (a name with / is not walked, though it names look/sub)" 0 '^look-exec: sub/\.\./sub x$' "$C" "$W/look" sub/../sub x
xt "1.4 .aosm {\"lookup\": \"shallow\"}: N callable -> all of argv to N (shallow/sub/.exec is not used)" 0 '^shallow-exec: sub x$' "$C" "$W/shallow" sub x
xt "1.4 ... shallow: shallow notes -> shallow/.exec gets 'notes'" 0 '^shallow-exec: notes$' "$C" "$W/shallow" notes
xt "1.4 .aosm {\"lookup\": \"deep\"} is the default too: the deepest callable wins (deep/sub/.exec)" 0 '^sub-exec: x$' "$C" "$W/deep" sub x
xt "1.4 ... deep: cannot call deep/nosub -> one level back (deep/.exec gets it all)" 0 '^deep-exec: nosub x$' "$C" "$W/deep" nosub x
xt "1.4 ... deep: the deepest is a plain file, deep/.exec above it is callable -> deep/.exec gets it (the file counts last)" 0 '^deep-exec: notes extra$' "$C" "$W/deep" notes extra
xt "1.4 ... a bad .aosm counts as the default (deep)" 0 '^sub-exec: x$' "$C" "$W/badaosm" sub x
xt "1.3a .sock: X kernel ls" 0 '' "$C" "$K" kernel ls; A1=$OUT
newagent; A0=$ID
x "$C" "$K" kernel ls; A1=$OUT
x "$C" "$K/kernel" ls; A2=$OUT
x "$C" "$K/kernel/ls"; A3=$OUT
c "1.4 X kernel ls == X/kernel ls == X/kernel/ls (the kernel serves K/kernel/ls.sock)" [ "$A1" = "$A2" -a "$A2" = "$A3" -a -n "$A1" ]
raw() { printf '%s\n' "$1" | timeout 5 python3 -c 'import socket,sys; c=socket.socket(socket.AF_UNIX); c.connect(sys.argv[1]); c.sendall(sys.stdin.buffer.read()); c.shutdown(1); sys.stdout.buffer.write(b"".join(iter(lambda: c.recv(9999), b"")))' "$2"; }
rhex() { raw "$@" | od -An -c | tr -s ' \n' ' '; }     # a raw reply, NUL and all, as od -c text (no NUL for $(...))
R1=$(rhex 'kernel ls' "$K/.sock"); R2=$(rhex ls "$K/kernel/.sock")
c "1.4 raw: 'kernel ls' to X/.sock == 'ls' to X/kernel/.sock (bytes, trailer and all)" [ "$R1" = "$R2" -a -n "$R1" ]
c "1.4 ... = the ls lines, then the trailer \\0exit 0\\n (v0.0.9 rule 6)" rawchk "$K/.sock" 'kernel ls' 'b == ("'"$A1"'" + "\n").encode() + b"\0exit 0\n"'
ln -s "$K/.sock" "$W/kalias.sock"
xt "1.4 N.sock == N/.sock (kalias.sock)" 0 "^$A0\$" "$C" "$W/kalias" kernel ls
IN='payload' xt "1.3b .in/.out (two FIFOs): argv line and stdin go to .in, the reply comes from .out" 0 '^io argv=\[kernel ls\] stdin=\[payload\]$' "$C" "$W/io" kernel ls
xt "1.4 ... N.in/N.out == N/.in/N/.out" 0 '^io argv=\[x y\] stdin=\[\]$' "$C" "$W/io2" x y
xt "1.4 ... found going down: W io -> W/io (W cannot be called)" 0 '^io argv=\[z\]' "$C" "$W" io z
IN='p' xt "1.3b .in/.out with no trailer before .out closes -> 125 (v0.0.9 rule 6)" 125 '^io argv=\[x\] stdin=\[p\]$' "$C" "$W/io3" x
c "1.3b ... the note names .in/.out's root and its log" bash -c 'printf "%s\n" "$0" | grep -qF "see its log (\"$1 log\""' "$OUT" "$W/io3"
xt "1.5 self-exec wins over .sock" 0 '^via-exec$' "$C" "$W/both" kernel ls
xt "1.5 .sock wins over .in/.out (iosock has both; its .in has nobody reading)" 0 "^$A0\$" "$C" "$W/iosock" kernel ls
xt "1.6 v0.0.9 rule 6: the exit code comes back over .sock (the trailer): kernel kill nosuch -> 1" E1 '^error: kernel .*/K: no proc "nosuch"$' "$C" "$K" kernel kill nosuch
c "1.6 ... aoscall stripped the trailer: one line, no NUL" [ "$(lines)" = 1 -a "$OUT" = "error: kernel $K: no proc \"nosuch\"" ]
c "1.6 ... the raw reply ends with the trailer \\0exit 1\\n, the only NUL in it" rawchk "$K/.sock" 'kernel kill nosuch' 'b == b"error: kernel '"$K"': no proc \"nosuch\"\n\0exit 1\n" and b.count(b"\0") == 1'
xt "1.6 ... usage error -> 2 (kernel rule 10: an unknown subcommand does nothing)" E2 '^error: unknown command "frobnicate" \(nothing done\); usage' "$C" "$K" kernel frobnicate
xt "1.6 ... at K/.sock a kernel's argv starts with \"kernel\": ls alone is an unknown call -> 2 (proc rule 6)" E2 'unknown call "ls" \(nothing done\)' "$C" "$K/.sock" ls
SK=$W/sk/fix
xt "1.6b a reply with trailer 0 -> 0, the content without the trailer" 0 '^fine$' "$C" "$SK" ok
xt "1.6b ... trailer 1 -> 1 (aoscall exits with N)" 1 '^bad thing$' "$C" "$SK" fail
xt "1.6b ... a reply that is only \\0exit 0\\n -> 0, empty" 0 '' "$C" "$SK" emptyok
c "1.6b ... (nothing printed)" [ -z "$OUT" ]
xt "1.6b no trailer: 0 bytes, then closed -> 125, an English line (see its log)" 125 '^error: the reply from .*/sk/fix\.sock ended without its closing "exit N" \(base spec, call rule 6\), so this call counts as failed \(exit 125\)\..*see its log' "$C" "$SK" none
xt "1.6b ... 'half' with no newline, then closed -> 125; the note goes on a line of its own" 125 '^half$' "$C" "$SK" half
c "1.6b ... (two lines: half, then the note)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = 2 ] && printf "%s\n" "$0" | sed -n 2p | grep -q "^error: the reply from"' "$OUT"
xt "1.6b ... N over 255 (\\0exit 256) counts as no trailer -> 125" 125 'ended without its closing' "$C" "$SK" big
xt "1.6b ... a leading 0 (\\0exit 007) -> 125" 125 'ended without its closing' "$C" "$SK" lead0
xt "1.6b ... something after the trailer -> 125" 125 'ended without its closing' "$C" "$SK" after
"$C" "$SK" inner < /dev/null > "$W/inner.out"; R=$?
c "1.6b the same bytes inside the content stay content: a\\0exit 1\\nb\\n then trailer 0 -> 0, content byte for byte" python3 -c 'import sys; sys.exit(0 if sys.argv[1] == "0" and open(sys.argv[2], "rb").read() == b"a\0exit 1\nb\n" else 1)' "$R" "$W/inner.out"
"$C" "$SK" fakeend < /dev/null > "$W/fakeend.out"; R=$?
c "1.6b only the last trailer counts: content ending \\0exit 0\\n, then trailer 3 -> 3, the content keeps its own" python3 -c 'import sys; sys.exit(0 if sys.argv[1] == "3" and open(sys.argv[2], "rb").read() == b"x\n\0exit 0\n" else 1)' "$R" "$W/fakeend.out"
xt "1.6b a trailer sent in 3 pieces (abc|\\0ex|it 12|4\\n) -> 124, content abc" 124 '^abc$' "$C" "$SK" split
c "1.6b a streamed reply: the first part is printed before the end (only the last 16 bytes are held back), exit 1" python3 -c '
import subprocess, sys, time
t0 = time.time(); p = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
first = p.stdout.read1(4096); t1 = time.time() - t0; rest = p.stdout.read(); rc = p.wait(); t2 = time.time() - t0
ok = rc == 1 and first.startswith(b"the first part") and t2 - t1 > 0.4 and (first + rest) == b"the first part, more than sixteen bytes\nsecond\n"
print(round(t1, 2), round(t2, 2), rc, first[:20]) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$SK" stream
c "1.6b ... a short line (3 bytes, then the trailer 0.8 s later) is printed at once too: only bytes from a NUL on are held back" python3 -c '
import subprocess, sys, time
t0 = time.time(); p = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
first = p.stdout.read1(4096); t1 = time.time() - t0; rest = p.stdout.read(); rc = p.wait(); t2 = time.time() - t0
ok = rc == 0 and first == b"hi\n" and rest == b"" and t2 - t1 > 0.4
print(round(t1, 2), round(t2, 2), rc, first, rest) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$SK" short
xt "aoscall: nothing to call -> 127, 'error: ' too" E127 'nothing to call' "$C" "$W/no/such/thing" x
x sh -c "\"$C\" \"$W/errer\" 2>/dev/null"; t "1.7 stderr goes with stdout (self-exec)" 0 'to-stderr'
kill "$IO1" "$IO2" "$IO3" 2>/dev/null; wait "$IO1" "$IO2" "$IO3" 2>/dev/null
