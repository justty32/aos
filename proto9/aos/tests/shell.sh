#!/bin/bash
# shell.sh: tests of the interactive mode (a bare `aos` starts a zsh; a pty of its own, no terminal needed); also run at the end of ../test.sh; usage: tests/shell.sh   (env SHELL_SH_SCRATCH: where test-<time>-XXXX/ goes)
[ -n "$SHELL_SH_CAPPED" ] || SHELL_SH_CAPPED=1 exec timeout -k 10 120 bash "$0" "$@"   # the whole run is capped at 120 s
HERE=$(cd "$(dirname "$0")" && pwd)
A=$(cd "$HERE/.." && pwd)
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
SCR=${SHELL_SH_SCRATCH:-$HOME/.aos/scratch/aos-shell-test}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%m%d-%H%M%S)-XXXX") || exit 2
mkdir -p "$W/tmp" "$W/o"
PASS=0; FAIL=0; N=0; PIDS=()
trap 'for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done' EXIT
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ ($2)}"; }
# eq NAME GOT WANT
eq() { N=$((N+1)); if [ "$2" = "$3" ]; then ok "S.$N $1"; else no "S.$N $1" "got [$2] want [$3]"; fi; }
rd() { cat "$W/o/$1" 2>/dev/null | tr -d '\r'; }
screen_has() { grep -aqF -- "$2" "$W/screen-$1.txt" 2>/dev/null; }
echo "# shell tests: aos=$A  work=$W"

# pty NAME CWD HOME [K=V...] : runs the step script $W/NAME.steps; screen in $W/screen-NAME.txt; "EXIT n" in $W/NAME.exit
pty() {
  local name=$1 cwd=$2 home=$3; shift 3
  local e=() x; for x in "$@"; do e+=(--env "$x"); done
  python3 "$HERE/shell_pty.py" --aos "$A" --cwd "$cwd" --home "$home" --tmp "$W/tmp" --out "$W/screen-$name.txt" \
    --env "TW=$W/o" "${e[@]}" "$W/$name.steps" > "$W/$name.exit" 2> "$W/$name.err"
}

# ---- no zsh needed: a stdout that is not a terminal, and no zsh on PATH
python3 "$HERE/shell_pty.py" --aos "$A" --cwd "$W" --home "$W" --tmp "$W/tmp" --out "$W/screen-redir.txt" \
  --redirect-stdout "$W/o/redir" > "$W/redir.exit" 2>&1
eq "stdout not a terminal (stdin a pty): the usage goes to the file's stderr side, nothing in the file, exit 2" \
   "$(head -c 300 "$W/o/redir" | wc -c) $(cat "$W/redir.exit") $(grep -ac 'aos: no subcommand' "$W/screen-redir.txt")" "0 EXIT 2 1"
mkdir -p "$W/nozsh"; ln -s "$(command -v python3)" "$W/nozsh/python3"
python3 "$HERE/shell_pty.py" --aos "$A" --cwd "$W" --home "$W" --tmp "$W/tmp" --out "$W/screen-nozsh.txt" \
  --env "PATH=$W/nozsh" > "$W/nozsh.exit" 2>&1
eq "no zsh on PATH: exit 127 and the message says so" \
   "$(cat "$W/nozsh.exit") $(grep -ac 'aos: zsh not found' "$W/screen-nozsh.txt")" "EXIT 127 1"

if ! command -v zsh >/dev/null 2>&1; then
  echo "SKIP: no zsh (the rest of the shell tests)"
  echo "TOTAL: $PASS PASS, $FAIL FAIL"; [ "$FAIL" = 0 ]; exit
fi

# ---- folders and the user's home
mk() { mkdir -p "$(dirname "$W/$1")"; cat > "$W/$1"; case $1 in */.*) chmod +x "$W/$1";; esac; }
mkdir -p "$W/w/plain" "$W/w/xx"; touch "$W/w/plain/a" "$W/w/plain/b" "$W/w/plain/c"
mk w/mt/.ls <<'X'
#!/bin/sh
echo "MT-LS $AOS_OP $*"
X
mk w/mt/.remove <<'X'
#!/bin/sh
echo "MT-RM $*" >> "$TW/rm"
X
mk w/ex/.exec <<'X'
#!/bin/sh
echo "EXEC-OUT $*"
X
mkdir -p "$W/w/rq"
mkdir -p "$W/rc"
cat > "$W/rc/.zshrc" <<'X'
alias ls='ls -1 --ignore=c'
stat() { echo mine }
f() { exec 3>"$1"; echo hi >&3; exec 3>&- }
X
CK0=$(cksum < "$W/rc/.zshrc")
python3 "$HERE/sockfix.py" "$W/w/rq/.sock:echo" & PIDS+=($!)
for i in $(seq 100); do [ -S "$W/w/rq/.sock" ] && break; sleep 0.05; done

cat > "$W/s1.steps" <<'X'
ls > $TW/ls_plain
command ls > $TW/ls_cmd
stat x > $TW/stat_fn
f $TW/f_out
agentsay > $TW/cnf 2>&1; echo $? > $TW/cnf_rc
req ../rq echo hi </dev/null > $TW/req
aos
cd ../mt
ls > $TW/ls_mt
rm a
cd ../ex
exec ../ex a b > $TW/ex_out
echo alive > $TW/alive
print -l $TMPDIR/aos-zsh-*(N) > $TW/tmpleft; env | grep -c '^_aos' > $TW/envleft
exit
X
pty s1 "$W/w/plain" "$W/rc"
cat > "$W/s2.steps" <<'X'
ls > $TW/ls_here
exit
X
pty s2 "$W/w/mt" "$W/rc"

screen_has s1 '[aos ' && p1=1 || p1=0
screen_has s1 '[aos* ' && p2=1 || p2=0
eq "enters; the prompt has [aos  in a folder without a metatable, [aos*  after cd to one with" "$p1 $p2" "1 1"
screen_has s2 '[aos* ' && p3=1 || p3=0
eq "started in a folder with .ls: the prompt has [aos* " "$p3" 1
eq "ls in the folder with .ls runs it (AOS_OP=read)" "$(rd ls_here)" "MT-LS read "
eq "ls in the folder with .ls, after cd into it" "$(rd ls_mt)" "MT-LS read "
eq "ls without a metatable runs the old alias (one per line, c ignored)" "$(rd ls_plain | tr '\n' ' ')" "a b "
eq "command ls is the plain ls (c is listed)" "$(rd ls_cmd | tr '\n' ' ')" "a b c "
eq "the user's function stat, no metatable: prints mine" "$(rd stat_fn)" mine
eq "the user's function f (exec 3>file inside) still works: file has hi" "$(rd f_out)" hi
eq "rm a in a folder with .remove runs it" "$(rd rm)" "MT-RM a"
eq "exec X a b runs X/.exec and the shell stays" "$(rd ex_out) $(rd alive)" "EXEC-OUT a b alive"
eq "req X echo hi goes through" "$(rd req | head -1)" "argv=[echo][hi]"
eq "an unknown word is zsh's own command not found (127)" "$(rd cnf | grep -c 'command not found: agentsay') $(rd cnf_rc)" "1 127"
screen_has s1 'aos: already inside (exit or Ctrl-D leaves)' && p4=1 || p4=0
eq "a bare aos inside says already inside (and does not nest)" "$p4" 1
eq "no aos-zsh-* left in TMPDIR, no _aos in the environment" "$(rd tmpleft)|$(rd envleft)|$(ls "$W/tmp" | grep -c '^aos-zsh-')" "|0|0"
eq "exit -> EXIT 0 (both runs), the user's .zshrc unchanged" "$(cat "$W/s1.exit") $(cat "$W/s2.exit") $(cksum < "$W/rc/.zshrc" | cmp -s - <(echo "$CK0") && echo same)" "EXIT 0 EXIT 0 same"

for s in s1 s2; do [ "$(cat "$W/$s.exit")" = "EXIT 0" ] || echo "note: $s: $(cat "$W/$s.exit") $(head -c 200 "$W/$s.err")"; done
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
