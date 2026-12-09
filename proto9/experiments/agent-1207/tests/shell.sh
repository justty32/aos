#!/bin/bash
# shell.sh: tests of the aoscall shell (bare `aoscall` starts a zsh with the aos entries of the folder; a pty of its own, no terminal needed); also run by run.sh section 23; usage: tests/shell.sh [PROTO]   (env SHELL_SH_SCRATCH: where test-<time>-XXXX/ goes)
[ -n "$SHELL_SH_CAPPED" ] || SHELL_SH_CAPPED=1 exec timeout -k 10 120 bash "$0" "$@"   # the whole run is capped at 120 s
P=$(cd "${1:-$(dirname "$0")/..}" && pwd) || exit 2
HERE=$(cd "$(dirname "$0")" && pwd)
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
SCR=${SHELL_SH_SCRATCH:-$HOME/.aos/scratch/aoscall-shell}     # run.sh section 23 gives its own scratch
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2
mkdir -p "$W/tmp" "$W/o"
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ ($2)}"; }
c() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else no "$n"; fi; }
# eq NAME GOT WANT
eq() { if [ "$2" = "$3" ]; then ok "$1"; else no "$1" "got [$2] want [$3]"; fi; }
rd() { cat "$W/o/$1" 2>/dev/null; }
echo "# shell tests: proto=$P  work=$W"

# ---- fake targets and homes
mk() { mkdir -p "$(dirname "$W/$1")"; cat > "$W/$1"; case $1 in */.exec) chmod +x "$W/$1";; esac; }
mk t1/agent/.exec <<'X'
#!/usr/bin/env python3
# fake agent: prints argv as JSON, then stdin, exit 7
import json, sys
print(json.dumps(sys.argv[1:], separators=(',', ':')))
print(sys.stdin.read(), end='')
sys.exit(7)
X
mk t1/zzentry/.exec <<'X'
#!/bin/sh
echo ZZENTRY-OUT
X
mk t1/ls/.exec <<'X'
#!/usr/bin/env python3
# fake ls target: prints argv as JSON
import json, sys
print(json.dumps(sys.argv[1:], separators=(',', ':')))
X
echo "just a plain file" > "$W/t1/print"
mk t2/agent/.exec <<'X'
#!/bin/sh
echo T2
X
mk t3/agent/say/.exec <<'X'
#!/bin/sh
echo say
X
mk t3/agent/ask/.exec <<'X'
#!/bin/sh
echo ask
X
mk tx/.exec <<'X'
#!/bin/sh
exit 5
X
mkdir -p "$W/home-a" "$W/home-b/zd"
cat > "$W/home-a/.zshrc" <<'X'
alias hi='echo HIS-ALIAS'
precmd(){ PROMPT='THEME> ' }
command_not_found_handler(){ print -r -- "HIS-CNF $1"; return 42 }
X
echo 'ZD_MARK=1' > "$W/home-b/zd/.zshrc"
CK0=$(cksum < "$W/home-a/.zshrc")

# pty NAME CWD HOME [K=V...] : runs the step script $W/NAME.steps; screen in $W/screen-NAME.txt; "EXIT n" in $W/NAME.exit
pty() {
  local name=$1 cwd=$2 home=$3; shift 3
  local e=() x; for x in "$@"; do e+=(--env "$x"); done
  python3 "$HERE/shell_pty.py" --proto "$P" --cwd "$cwd" --home "$home" --tmp "$W/tmp" --out "$W/screen-$name.txt" \
    --env "TW=$W/o" "${e[@]}" "$W/$name.steps" > "$W/$name.exit" 2> "$W/$name.err"
}
screen_has() { grep -aqF -- "$2" "$W/screen-$1.txt" 2>/dev/null; }

# ---- 1. no zsh needed
echo "# 1. entry, words, has"
U='error: usage: aoscall ROOT [argv...]   (stdin goes to the callee)'
out=$("$P/aoscall" </dev/null 2>&1); rc=$?
eq "1.1a aoscall </dev/null prints the old usage" "$out" "$U"; eq "1.1b ... and exits 2" "$rc" 2
python3 "$HERE/shell_pty.py" --proto "$P" --cwd "$W" --home "$W/home-b" --tmp "$W/tmp" --out "$W/screen-redir.txt" \
  --redirect-stdout "$W/o/redir" > "$W/redir.exit" 2>&1
eq "1.1c stdout not a terminal (stdin a pty): the old usage in the file" "$(rd redir | tr -d '\r')" "$U"
eq "1.1d ... and exits 2" "$(cat "$W/redir.exit")" "EXIT 2"
S="$P/aoscallsh.py"
python3 "$S" has "$W/t1" agent >/dev/null 2>&1; a=$?
python3 "$S" has "$W/t1" nosuch >/dev/null 2>&1; b=$?
python3 "$S" has "$W/tx" nosuch >/dev/null 2>&1; d=$?
eq "1.2 has: t1 agent=0, t1 nosuch=1, tx nosuch=3" "$a $b $d" "0 1 3"
w1=$(python3 "$S" words "$W/t1" 2>/dev/null | tr '\n' ' '); w3=$(python3 "$S" words "$W/t3" agent 2>/dev/null | tr '\n' ' ')
m=; for x in agent zzentry ls; do case " $w1" in *" $x "*) ;; *) m="$m $x";; esac; done
for x in say ask; do case " $w3" in *" $x "*) ;; *) m="$m $x";; esac; done
eq "1.3 words t1 has agent zzentry ls; words t3 agent has say ask" "${m:-none}" none
python3 "$S" has "$W/t1" print >/dev/null 2>&1; hp=$?
# 1.4 is finished after the pty runs (3.2): has=0 here, whence in target mode there

cat > "$W/unit.py" <<'X'
import sys
sys.path.insert(0, sys.argv[1])
import aoscallsh as S
root = 'usage: ctl stop | state | status | src | log | cwd [set <abs>] | kernel ... | agent ... | eca ... (an eca)'
r = S.parse_usage(root, [])
exp = ['ctl', 'state', 'status', 'src', 'log', 'cwd', 'kernel', 'agent', 'eca']
assert r is not None and [w for w, _ in r] == exp, r
assert {w for w, m in r if m} == {'kernel', 'agent', 'eca'}, r
ag = ('usage: agent say|ask|listen|chat|ctl|status|history|system|llm|tools|hook|emit|goal|tokens|'
      'compact|timer|mail ...')
r = S.parse_usage(ag, ['agent'])
ws = [w for w, _ in r]
assert ws[0] == 'say' and ws[-1] == 'mail' and 'ask' in ws and 'compact' in ws and len(ws) == 17, r
assert dict(r)['mail'] is True and dict(r)['say'] is False, r
kr = ('unknown call "" (nothing done): usage: kernel exec [--cwd <abs>] <target> | kill <id> | add <target> | rm [--kill] <id> | '
      'ls [-l] | start <id> | sleep <id> | wake <id> | procs <id> <argv...>; the proc calls here: state | status | log | ctl stop')
assert S.parse_usage(kr, []) is None
kk = ('usage: kernel exec [--cwd <abs>] <target> | kill <id> | add <target> | rm [--kill] <id> | ls [-l] | start <id> | '
      'sleep <id> | wake <id> | procs <id> <argv...>')
r = S.parse_usage(kk, ['kernel'])
assert [w for w, _ in r] == 'exec kill add rm ls start sleep wake procs'.split(), r
print('ok')
X
ut=$(python3 -I "$W/unit.py" "$P" 2>&1 | tail -3)
eq "1.5 parse_usage on the real usage lines" "$ut" ok

# ---- 2.-4. need zsh
if ! command -v zsh >/dev/null 2>&1; then
  echo "SKIP: no zsh"
  for n in 1.4 2.1 2.2 2.3 2.4 2.5 2.6 2.7 2.8 2.9 2.10 2.11 3.1 3.2 3.3 3.4 3.5 4.1; do no "$n" "no zsh"; done
  echo "TOTAL: $PASS PASS, $FAIL FAIL"; exit 1
fi

cat > "$W/s1.steps" <<'X'
true
hi > $TW/22
agent say "hello world" 'a  b' </dev/null > $TW/23; echo $? > $TW/23rc
echo piped | agent cat > $TW/24
nosuchcmd > $TW/25 2>&1; echo $? > $TW/25rc
ls > $TW/26
aoscall
cd ../t2
agent x </dev/null > $TW/28
cd ../t1
T:zze\t
 > $TW/29
print -l $TMPDIR/aoscall-zsh-*(N) > $TW/210a; env | grep -c '^_aos' > $TW/210b; env | grep -c '^ZDOTDIR' > $TW/210c
exit
X
pty s1 "$W/t1" "$W/home-a"
cat > "$W/s2.steps" <<'X'
print -r -- "$ZD_MARK" > $TW/31a; print -r -- "$ZDOTDIR" > $TW/31b
nosuch2 > $TW/34 2>&1; echo $? > $TW/34rc
exit
X
pty s2 "$W/t1" "$W/home-b" "ZDOTDIR=$W/home-b/zd"
cat > "$W/s3.steps" <<'X'
AOSCALL_PREFER=target
whence -w print > $TW/14
ls -l </dev/null > $TW/32
cd ../t2
ls > $TW/33
exit
X
pty s3 "$W/t1" "$W/home-b" "ZDOTDIR=$W/home-b/zd"
cat > "$W/s4.steps" <<'X'
typo1 a </dev/null > $TW/35 2> $TW/35e; echo $? > $TW/35rc
exit
X
pty s4 "$W/tx" "$W/home-b" "ZDOTDIR=$W/home-b/zd"
cat > "$W/s5.steps" <<'X'
T:agent \t
T:\x15
exit
X
pty s5 "$W/t3" "$W/home-b" "ZDOTDIR=$W/home-b/zd"

echo "# 1.4 / 2. home with a theme, alias and own handler"
eq "1.4 has t1 print=0, and in target mode print stays the builtin" "$hp $(rd 14 | tr -d '\r')" "0 print: builtin"
if screen_has s1 '[aos' && screen_has s1 'THEME>'; then ok "2.1 prompt has both [aos and THEME>"; else no "2.1 prompt has both [aos and THEME>"; fi
eq "2.2 alias hi" "$(rd 22 | tr -d '\r')" HIS-ALIAS
eq "2.3a agent say argv is three elements" "$(rd 23 | head -1 | tr -d '\r')" '["say","hello world","a  b"]'
eq "2.3b exit code 7" "$(rd 23rc | tr -d '\r')" 7
eq "2.4 stdin through a pipe" "$(rd 24 | sed -n 2p | tr -d '\r')" piped
eq "2.5a his handler runs" "$(rd 25 | tr -d '\r')" "HIS-CNF nosuchcmd"; eq "2.5b ... and returns 42" "$(rd 25rc | tr -d '\r')" 42
r26=$(rd 26)
if grep -qx zzentry <<<"$r26" && ! grep -q '^\[' <<<"$r26"; then ok "2.6 ls is the real ls"; else no "2.6 ls is the real ls" "$r26"; fi
screen_has s1 'already inside' && ok "2.7 aoscall inside says already inside" || no "2.7 aoscall inside says already inside"
if screen_has s1 't2]'; then t2p=1; else t2p=0; fi
eq "2.8 after cd ../t2 the prompt has t2] and agent x prints T2" "$t2p $(rd 28 | tr -d '\r')" "1 T2"
eq "2.9 zze<Tab> completes to zzentry and runs it" "$(rd 29 | tr -d '\r')" ZZENTRY-OUT
eq "2.10 no aoscall-zsh-* in TMPDIR (inside), no _aos / ZDOTDIR in env" "$(rd 210a | tr -d '\r')|$(rd 210b|tr -d '\r')|$(rd 210c|tr -d '\r')|$(ls "$W/tmp" | grep -c '^aoscall-zsh-')" "|0|0|0"
ex=$(cat "$W/s1.exit"); extra=$(cd "$W/home-a" && find . -mindepth 1 ! -name '.zcompdump*' ! -name .zshrc | head -3 | tr '\n' ' ')
if [ "$ex" = "EXIT 0" ] && [ "$(cksum < "$W/home-a/.zshrc")" = "$CK0" ] && [ -z "$extra" ]; then ok "2.11 exit -> EXIT 0, .zshrc unchanged, no extra files in home"
else no "2.11 exit -> EXIT 0, .zshrc unchanged, no extra files in home" "$ex; extra=[$extra]"; fi

echo "# 3. ZDOTDIR, prefer, no handler"
eq "3.1 ZDOTDIR home: ZD_MARK=1 and ZDOTDIR restored" "$(rd 31a | tr -d '\r') $(rd 31b | tr -d '\r')" "1 $W/home-b/zd"
eq "3.2 AOSCALL_PREFER=target: ls -l goes to t1/ls" "$(rd 32 | tr -d '\r')" '["-l"]'
r33=$(rd 33)
if grep -qx agent <<<"$r33" && ! grep -q '^\[' <<<"$r33"; then ok "3.3 after cd to t2, ls is the real ls again"; else no "3.3 after cd to t2, ls is the real ls again" "$r33"; fi
eq "3.4 no handler: zsh's own message, 127" "$(rd 34 | tr -d '\r') $(rd 34rc | tr -d '\r')" "zsh: command not found: nosuch2 127"
if [ "$(rd 35rc | tr -d '\r')" = 5 ] && grep -qF 'is not a command; the line went to' "$W/o/35e"; then ok "3.5 tx typo1 a: exit 5 and the explanation on stderr"
else no "3.5 tx typo1 a: exit 5 and the explanation on stderr" "rc=$(rd 35rc) err=$(head -c 200 "$W/o/35e" 2>/dev/null)"; fi
echo "# 4."
if screen_has s5 say && screen_has s5 ask; then ok "4.1 agent <Tab> in t3 shows say and ask"; else no "4.1 agent <Tab> in t3 shows say and ask"; fi

for s in s1 s2 s3 s4 s5; do [ "$(cat "$W/$s.exit")" = "EXIT 0" ] || echo "note: $s: $(cat "$W/$s.exit") $(head -c 200 "$W/$s.err")"; done
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
