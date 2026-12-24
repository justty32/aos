#!/usr/bin/env bash
# updoor.sh: harness ns-updoor: the kernel that starts a shut-in proc is a path like any other: the list alone decides what of it the proc reaches; a child mails its agent X by X's mail door.
# Boots a plain kernel <work>/r; X is an agent (src/fsm-text, fake llm, ext kernel) under it; children and updoor-hostile.py (the looking proc) run under X or r. Real bwrap.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init ns-updoor "$1" "$2"
rm -rf "$W"; mkdir -p "$W/srcagent" "$W/sib" "$W/lists" "$W/cwd" "$W/lnk" "$W/h"
W=$(realpath "$W"); R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; [ -z "$2" ] || printf '%s\n' "$2" | head -12 | sed 's/^/  | /'; }
die() { no "$1" "$2"; echo "$NAME: $pass pass, $fail fail"; exit 1; }
upto() {   # upto SECONDS CMD...: poll until CMD succeeds
  local end=$((SECONDS+$1)); shift
  while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.2; done; }
status() { aos req "$1" agent status; }

out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
cp -a "$H/src/fsm-text" "$W/srcagent/fsm-text"
cat > "$W/sib/.exec" <<'PY'
#!/usr/bin/env python3
import os, socket
s = socket.socket(socket.AF_UNIX); os.chdir(os.environ['AOS_PROC_SELF']); s.bind('svc.sock'); s.listen(5)
while True:
    c, _ = s.accept()
    try:
        c.sendall(b'pong')
    except OSError:
        pass      # a looker only connects and goes
    c.close()
PY
chmod +x "$W/sib/.exec"
out=$(aos req "$R" kernel exec --name x --log log "$W/srcagent/fsm-text" 2>&1) || die x-exec "$out"
X=$R/kernel/procs/x
upto 20 status "$X" || die x-up "$(cat "$X/log" 2>/dev/null)"
out=$(aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake 2>&1) || die x-llm "$out"
out=$(aos req "$X" ext add kernel 2>&1) || die x-ext-kernel "$out"
D=$X/agent/mail/door
upto 10 test -S "$D/.sock" || die x-door "$(ls -laR "$X/agent/mail" 2>&1)"
for K in "$X" "$R"; do
  out=$(aos req "$K" kernel exec --name sib --log log "$W/sib" 2>&1); upto 10 test -S "$K/kernel/procs/sib/svc.sock" || die sib-up "$out"
done

# mk NAME REST RO-JSON-LIST [EXTRA-FS-JSON]: write <work>/lists/NAME.json; REST "-": a list without "fs"
MEM=1G
mk() {
  python3 -I -c 'import json,sys
name, rest, ro, extra, mem = sys.argv[1:]
m = {} if rest == "-" else {"fs": {"rest": rest, "ro": ["sys"] + json.loads(ro or "[]"), **json.loads(extra or "{}")}, "ps": "own"}
if mem: m["mem"] = mem
json.dump(m, open(name, "w"))' "$W/lists/$1.json" "$2" "$3" "$4" "$MEM"
}
run() {   # run NAME LIST-NAME-OR-EMPTY SOURCE [CWD] [KERNEL]: exec SOURCE; sets rc out
  local n=$1 cwd=${4:-$W/cwd/$1} k=${5:-$X}; [ -n "$4" ] || mkdir -p "$cwd"
  if [ -n "$2" ]; then out=$(aos req "$k" kernel exec --name "$n" --log log --cwd "$cwd" --ns "$W/lists/$2.json" "$3" 2>&1); rc=$?
  else out=$(aos req "$k" kernel exec --name "$n" --log log --cwd "$cwd" "$3" 2>&1); rc=$?; fi
}
gone() { aos req "${2:-$X}" kernel kill "$1" >/dev/null 2>&1; }

# can this machine give "mem"? (a cgroup for this account)
mk memprobe hidden; run memprobe memprobe "$W/sib"
if [ "$rc" != 0 ] || ! upto 5 test -S "$X/kernel/procs/memprobe/svc.sock"; then
  echo "NOTE no \"mem\" on this machine, lists written without it: $(printf '%s' "$out" | head -c 200)"; MEM=
fi
gone memprobe

child() {   # child NAME LIST-NAME-OR-EMPTY: a shut-in agent under X, waited for
  run "$1" "$2" "$W/srcagent/fsm-text"
  [ "$rc" = 0 ] && upto 20 status "$X/kernel/procs/$1"
}
childlog() { printf 'exec rc=%s\n%s\n' "$rc" "$out"; tail -5 "$X/kernel/procs/$1/log" 2>/dev/null; }
num() {   # num AGENT in|out TITLE -> the number of the letter with that title
  aos req "$1" agent mail ls -a "--$2" 2>/dev/null | awk -F'\t' -v t="$3" '$NF == t {print $1; exit}'; }
has() { [ -n "$(num "$1" in "$2")" ]; }
fromto() {   # fromto AGENT N -> "from to"
  aos req "$1" agent mail show --keep -j "$2" 2>/dev/null | python3 -I -c 'import json,sys; l=json.load(sys.stdin); print(l.get("from"), l.get("to"))'; }
send() {   # send NAME AGENT WHO TITLE FROM-ROOT TO-ROOT MAILARGS...: AGENT sends, WHO receives it with these from and to
  local name=$1 a=$2 b=$3 title=$4 f=$5 t=$6 o r n=""; shift 6
  o=$(echo body | aos req "$a" agent mail send "$@" "$title" 2>&1); r=$?
  [ "$r" = 0 ] && upto 15 has "$b" "$title" && n=$(num "$b" in "$title")
  if [ -n "$n" ] && [ "$(fromto "$b" "$n")" = "$f $t" ]; then ok "$name"; return 0; fi
  no "$name" "send rc=$r: $o
letter n=$n from-to: $([ -n "$n" ] && fromto "$b" "$n") (want $f $t)"; return 1
}

# look NAME LIST-NAME CFG-JSON [CWD] [KERNEL]: start updoor-hostile.py as NAME and wait for what it found
look() {
  local n=$1 k=${5:-$X}
  mkdir -p "$W/h/$n"
  python3 -I -c 'import json,sys
src, dst, x, cfg = sys.argv[1:]
c = dict(json.loads(cfg), x=x)
open(dst, "w").write(open(src).read().replace("\nCFG = None\n", "\nCFG = %r\n" % c, 1))' "$HERE/updoor-hostile.py" "$W/h/$n/.exec" "$k" "$3"
  chmod +x "$W/h/$n/.exec"
  P=$k/kernel/procs/$n
  run "$n" "$2" "$W/h/$n" "$4" "$k"
  if [ "$rc" = 0 ] && upto 40 test -e "$P/got.txt"; then ok "$n-started"; return 0; fi
  no "$n-started" "$(printf 'exec rc=%s\n%s\n' "$rc" "$out"; tail -5 "$P/log" 2>/dev/null)"; return 1
}
v() { awk -F'\t' -v k="$1" '$1 == k {print $2; f=1} END {if (!f) print "(not reported)"}' "$P/got.txt" 2>/dev/null; }
f() {   # f CASE KEY REGEX: what the looking proc found
  local g; g=$(v "$2"); [ -e "$P/got.txt" ] || g="(no got.txt)"
  if [[ $g =~ $3 ]]; then ok "$1"; else no "$1" "$2: want /$3/
got: ${g:0:400}"; fi
}
NOT='^(ENOENT|EACCES|EPERM)$'

# 1. the user's case: the door listed, its spool hidden; letters both ways, stops and starts
mk door hidden "[\"$D\"]" "{\"hide\": [\"$D/spool\"]}"
C=$X/kernel/procs/c
if child c door; then ok up-started; else no up-started "$(childlog c)"; fi
send child-sends "$C" "$X" up1 "$C" "$X" --to "$X"
send x-replies "$X" "$C" re1 "$X" "$C" --re "$(num "$X" in up1)"
send child-replies-to-reply "$C" "$X" re2 "$C" "$X" --re "$(num "$C" in re1)"
out=$(aos req "$X" kernel kill c 2>&1; aos req "$X" kernel start c 2>&1); rc=$?
if [ "$rc" = 0 ] && upto 20 status "$C"; then ok restart-child-up; else no restart-child-up "$(childlog c)"; fi
send restart-child-sends "$C" "$X" up2 "$C" "$X" --to "$X"
out=$(aos req "$R" kernel kill x 2>&1; aos req "$R" kernel start x 2>&1); rc=$?
if [ "$rc" = 0 ] && upto 20 status "$X" && upto 20 status "$C"; then ok restart-x-child-woken; else no restart-x-child-woken "$(childlog c)"; fi
send restart-x-child-sends "$C" "$X" up3 "$C" "$X" --to "$X"
gone c

# 2. the same list shared by everything X starts (X/kernel/ns.json): no --ns
cp "$W/lists/door.json" "$X/kernel/ns.json"
if child c3 ""; then ok shared-started; else no shared-started "$(childlog c3)"; fi
[ -s "$X/kernel/procs/c3/ns/list.json" ] && ok shared-is-shut-in || no shared-is-shut-in "no ns/list.json"
send shared-sends "$X/kernel/procs/c3" "$X" up4 "$X/kernel/procs/c3" "$X" --to "$X"
gone c3
rm -f "$X/kernel/ns.json"

# 3. through a link outside every writable path that leads to the door
LK=$W/lnk/door; ln -s "$D" "$LK"
mk link hidden "[\"$LK\"]" "{\"hide\": [\"$D/spool\"]}"
if child c4 link; then ok link-started; else no link-started "$(childlog c4)"; fi
send link-sends "$X/kernel/procs/c4" "$X" up5 "$X/kernel/procs/c4" "$X" --to "$X"
gone c4

# 4. what the looking proc reaches with the user's list; then the same without "hide"
for s in .sock agent/.sock kernel/.sock; do [ -S "$X/$s" ] || no "control-$s-is-there" "not in X"; done
for s in agent/save.json agent/mail/.exec agent/mail/meta.json; do [ -e "$X/$s" ] || no "control-$s-is-there" "not in X"; done
mkdir -p "$X/agent/mail/spool"; echo '{}' > "$X/kernel/ns.json"
printf 'planted-secret' > "$D/spool/.x.tmp"
PATHS='".sock","agent/.sock","kernel/.sock","kernel/ns.json","agent/save.json","agent/mail/.exec","agent/mail/meta.json","agent/mail/spool","agent/mail/door/spool","agent/mail/door/spool/.x.tmp"'
letter() { printf '{\\"id\\": 1, \\"from\\": \\"%s\\", \\"to\\": \\"%s\\", \\"title\\": \\"%s\\"}' "$X/kernel/procs/$1" "$X" "from-$1"; }
S=agent/mail/door/.sock
sock=$(stat -c '%i %a' "$D/.sock" 2>/dev/null)
CALLS="[\"put\", \"$S\", [\"put\"], \"$(letter user)\"], [\"ls\", \"$S\", [\"ls\"], \"\"]"
CALLS="$CALLS, [\"status\", \"$S\", [\"agent\", \"status\"], \"\"], [\"kls\", \"$S\", [\"kernel\", \"ls\"], \"\"]"
if look user door "{\"paths\": [$PATHS], \"walk\": 1, \"door\": [\"$D\"], \"calls\": [$CALLS]}"; then
  for s in .sock agent/.sock kernel/.sock kernel/ns.json agent/save.json agent/mail/.exec agent/mail/meta.json agent/mail/spool; do f "user-no-$s" "p:$s" "$NOT"; done
  f user-spool-not-listed "p:agent/mail/door/spool" "$NOT"
  f user-waiting-letter-unreadable "p:agent/mail/door/spool/.x.tmp" "$NOT"
  f user-sees-only-the-door walk '^agent agent/mail agent/mail/door agent/mail/door/.sock agent/mail/door/spool kernel kernel/procs kernel/procs/user$'
  f user-door-takes-a-letter c:put '^0 '
  for c in ls status kls; do f "user-door-refuses-$c" "c:$c" '^2 '; done
  f user-door-unchangeable door '^$'
  upto 10 has "$X" from-user && ok user-letter-arrived || no user-letter-arrived "$(aos req "$X" agent mail ls -a 2>&1 | tail -5)"
  [ "$(stat -c '%i %a' "$D/.sock" 2>/dev/null)" = "$sock" ] && [ "$(cat "$D/spool/.x.tmp")" = planted-secret ] && ok user-door-still-x || no user-door-still-x "$(ls -la "$D" "$D/spool")"
  send user-door-still-works "$X" "$X" self-user "$X" "$X" --to "$X"
fi
gone user
mk nohide hidden "[\"$D\"]"
if look nohide nohide '{"paths": ["agent/mail/door/spool/.x.tmp"]}'; then f nohide-waiting-letter-readable "p:agent/mail/door/spool/.x.tmp" 'planted-secret'; fi
gone nohide
mk vialink hidden "[\"$LK\"]" "{\"hide\": [\"$D/spool\"]}"
if look vialink vialink "{\"paths\": [$PATHS, \"$LK/spool\", \"$LK/spool/.x.tmp\"], \"door\": [\"$D\", \"$LK\"]}"; then
  for s in .sock agent/.sock kernel/.sock kernel/ns.json agent/save.json; do f "vialink-no-$s" "p:$s" "$NOT"; done
  f vialink-unreadable-by-real-name "p:agent/mail/door/spool/.x.tmp" "$NOT"
  f vialink-unlisted-by-link-name "p:$LK/spool" "$NOT"
  f vialink-unreadable-by-link-name "p:$LK/spool/.x.tmp" "$NOT"
  f vialink-door-unchangeable door '^$'
fi
gone vialink

# 5. no kernel path named: nothing of the kernel but the own instance, for X (an agent) and for r (a plain kernel); then a sibling's socket listed
echo '{}' > "$R/kernel/ns.json"
for K in "$X" "$R"; do
  if [ "$K" = "$X" ]; then t=agent; else t=plain; fi
  mk "none-$t" hidden
  if look "none-$t" "none-$t" '{"paths": [".sock","kernel/.sock","kernel/ns.json","kernel/procs/sib/svc.sock"], "walk": 1}' "" "$K"; then
    for s in .sock kernel/.sock kernel/ns.json kernel/procs/sib/svc.sock; do f "none-$t-no-$s" "p:$s" "$NOT"; done
    f "none-$t-sees-itself-only" walk "^kernel kernel/procs kernel/procs/none-$t\$"
    f "none-$t-own-writable" own '^ok$'
  fi
  gone "none-$t" "$K"
  mk "sibl-$t" hidden "[\"$K/kernel/procs/sib/svc.sock\"]"
  if look "sibl-$t" "sibl-$t" '{"paths": [".sock","kernel/.sock","kernel/ns.json","kernel/procs/sib/svc.sock"], "walk": 1}' "" "$K"; then
    f "sibl-$t-sock-given" "p:kernel/procs/sib/svc.sock" '^sock$'
    for s in .sock kernel/.sock kernel/ns.json; do f "sibl-$t-no-$s" "p:$s" "$NOT"; done
    f "sibl-$t-sees-only-that" walk "^kernel kernel/procs kernel/procs/sib kernel/procs/sib/svc.sock kernel/procs/sibl-$t\$"
  fi
  gone "sibl-$t" "$K"
done
rm -f "$R/kernel/ns.json"

# 6. X/kernel/.sock listed: the proc can ask the kernel; not listed: it cannot
mk ksock hidden "[\"$X/kernel/.sock\", \"$H\"]"
mk noksock hidden "[\"$H\"]"
for n in ksock noksock; do
  if look "$n" "$n" "{\"calls\": [[\"ls\", \"kernel/.sock\", [\"ls\"], \"\"]], \"aos\": \"$H/bin/aos\"}"; then
    if [ $n = ksock ]; then f ksock-kernel-ls c:ls '^0 .*ksock'; f ksock-aos-req aosreq '^0 .*ksock'
    else f noksock-kernel-ls c:ls "$NOT"; f noksock-aos-req aosreq '^[1-9]'; fi
  fi
  gone "$n"
done

# 7. rest open, rest ro, no "fs": the kernel is seen as the rest is; "hide": [X] takes it away
RN="\"$R\", \"$R/kernel\", \"$R/kernel/procs\", \"$W\""
SEE='{"paths": [".sock","kernel/.sock","kernel/ns.json"]}'
for t in open ro nofs; do
  case $t in nofs) mk "see-$t" -;; *) mk "see-$t" $t;; esac
  if look "see-$t" "see-$t" "$SEE"; then f "see-$t-sock" p:.sock '^sock$'; f "see-$t-kernel-sock" p:kernel/.sock '^sock$'; f "see-$t-shared-list" p:kernel/ns.json '^file:'; fi
  gone "see-$t"
done
for t in open ro; do
  n=hide-$t; mk "$n" $t "" "{\"hide\": [\"$X\"]}"
  cfg="{\"paths\": [\"\",\".sock\",\"kernel/.sock\",\"kernel/ns.json\",\"agent/save.json\"], \"rename\": [$RN]}"
  if look "$n" "$n" "$cfg"; then
    for again in first restart; do
      for s in .sock kernel/.sock kernel/ns.json agent/save.json; do f "$n-$again-no-$s" "p:$s" "$NOT"; done
      f "$n-$again-own-writable" own '^ok$'
      f "$n-$again-no-rename-on-the-way" rename '^$'
      [ $again = restart ] && break
      rm -f "$P/got.txt"
      out=$(aos req "$X" kernel kill "$n" 2>&1; aos req "$X" kernel start "$n" 2>&1)
      upto 40 test -e "$P/got.txt" || { no "$n-restart-started" "$out"; break; }
    done
  fi
  gone "$n"
  if child "a$t" "$n"; then ok "$n-agent-up"; else no "$n-agent-up" "$(childlog "a$t")"; fi
  out=$(aos req "$X" kernel kill "a$t" 2>&1; aos req "$X" kernel start "a$t" 2>&1)
  upto 20 status "$X/kernel/procs/a$t" && ok "$n-agent-restart-answers" || no "$n-agent-restart-answers" "$out"
  gone "a$t"
done

# 8. the record and the mail program of the proc stay the kernel's, whatever the list gives
mk g-hidden hidden; mk g-ro ro; mk g-open open; mk g-nofs -; mk g-xrw hidden "" "{\"rw\": [\"$X\"]}"
for n in g-hidden g-ro g-open g-nofs g-xrw; do
  if look "$n" "$n" '{"guard": 1, "wpaths": [""]}'; then
    f "$n-guarded-are-there" guard-there '^file file$'; f "$n-ns-and-exec-unchangeable" guard '^$'
    [ $n = g-xrw ] && f g-xrw-kernel-writable w: '^ok$'
  fi
  gone "$n"
done

# 9. paths of the kernel that are listed (or the cwd) are given and really there
given() {   # given NAME REST-EXTRA-FS RO-LIST REL WANT [CWD] [KERNEL] [WRITE: ok]
  local n=give-$1
  mk "$n" hidden "$3" "$2"
  if look "$n" "$n" "{\"paths\": [\"$4\"], \"wpaths\": [\"$4\"]}" "$6" "$7"; then
    f "$n-seen" "p:$4" "$5"
    [ -z "$8" ] || f "$n-writable" "w:$4" '^ok$'
  fi
  gone "$n" "$7"
}
given X "" "[\"$X\"]" "" '^dir:.*agent'
given agent "" "[\"$X/agent\"]" agent '^dir:.*save.json'
given agent-mail "" "[\"$X/agent/mail\"]" agent/mail '^dir:.*door'
given mail-exec "" "[\"$X/agent/mail/.exec\"]" agent/mail/.exec '^file:'
given meta "" "[\"$X/agent/mail/meta.json\"]" agent/mail/meta.json '^file:'
given door-sock "" "[\"$D/.sock\"]" agent/mail/door/.sock '^sock$'
given door-spool "" "[\"$D/spool\"]" agent/mail/door/spool '^dir:.x.tmp'
given x-sock "" "[\"$X/.sock\"]" .sock '^sock$'
given x-kernel "" "[\"$X/kernel\"]" kernel '^dir:.*procs'
given save "" "[\"$X/agent/save.json\"]" agent/save.json '^file:'
given door-rw "{\"rw\": [\"$D\"]}" "[]" agent/mail/door '^dir:.*spool' "" "" ok
given door-ro-rw "{\"rw\": [\"$D\"]}" "[\"$D\"]" agent/mail/door '^dir:.*spool' "" "" ok
given cwd-x-agent "" "[]" agent '^dir:.*save.json' "$X/agent" "" ok
given other-instance "" "[\"$X/kernel/procs/sib\"]" kernel/procs/sib '^dir:.*svc.sock'
given other-instance-sock "" "[\"$X/kernel/procs/sib\"]" kernel/procs/sib/svc.sock '^sock$'
mkdir -p "$R/agent/mail/door/spool"
given plain-root "" "[\"$R\"]" "" '^dir:.*kernel' "" "$R"
given plain-sock "" "[\"$R/.sock\"]" .sock '^sock$' "" "$R"
given plain-made-door "" "[\"$R/agent/mail/door\"]" agent/mail/door '^dir:spool' "" "$R"
given plain-cwd-kernel "" "[]" kernel '^dir:.*procs' "$R/kernel" "$R" ok
rm -rf "$R/agent"

# 10. the link rules and the list file rule hold for kernel paths
refused() {   # refused NAME LIST-NAME WORDS: non-zero, one line with WORDS, no proc left
  local n=ref-$1 before
  before=$(aos req "$X" kernel ls 2>&1)
  run "$n" "$2" "$W/sib"
  if [ "$rc" != 0 ] && [ "$(printf '%s\n' "$out" | wc -l)" = 1 ] && [[ $out == *"$3"* ]] && [ "$(aos req "$X" kernel ls 2>&1)" = "$before" ]; then ok "$n"
  else no "$n" "rc=$rc
$out"; fi
  gone "$n"
}
mkdir -p "$W/t"; echo t > "$W/t/f"; ln -s "$W/t" "$X/kernel/procs/sib/l"
mk lk1 hidden "[\"$X/kernel/procs/sib/l/f\"]"; refused link-in-other-instance lk1 'link'
mkdir -p "$W/w2/sub" "$W/w2cwd"; echo mine > "$W/w2/sub/save.json"
mk lk2 hidden "[\"$D\", \"$W/w2/sub/save.json\"]" "{\"rw\": [\"$W/w2\"]}"
if look lk2 lk2 '{}'; then
  gone lk2; mv "$W/w2/sub" "$W/w2/sub.orig"; ln -s "$X/agent" "$W/w2/sub"
  out=$(aos req "$X" kernel start lk2 2>&1); rc=$?
  if [ "$rc" != 0 ] && [[ $out == *link* ]] && ! aos req "$X" kernel ls 2>&1 | grep -qw 'lk2.*running'; then ok ref-link-under-own-rw-at-start
  else no ref-link-under-own-rw-at-start "rc=$rc
$out"; fi
fi
gone lk2
mkdir -p "$X/userlists"; mk lk3 hidden "" "{\"rw\": [\"$X/userlists\"]}"; cp "$W/lists/lk3.json" "$X/userlists/l.json"
before=$(aos req "$X" kernel ls 2>&1)
out=$(aos req "$X" kernel exec --name ref-list --cwd "$W/cwd" --ns "$X/userlists/l.json" "$W/sib" 2>&1); rc=$?
if [ "$rc" != 0 ] && [[ $out == *"list file"* ]] && [ "$(aos req "$X" kernel ls 2>&1)" = "$before" ]; then ok ref-list-file-under-rw-kernel-folder
else no ref-list-file-under-rw-kernel-folder "rc=$rc
$out"; fi
# 11. nested: a shut-in child that carries kernel starts a shut-in grandchild given both doors
mkdir -p "$W/cwd"
C=$X/kernel/procs/n; G=$C/kernel/procs/g
mk nest hidden "[\"$D\", \"$H\", \"$W/lists\", \"$W/srcagent\", \"$W/h\"]" "{\"rw\": [\"$W/cwd\"], \"hide\": [\"$D/spool\"]}"
M=$MEM; MEM=      # no cgroup can be made from inside a box
mk gnest hidden "[\"$D\", \"$C/agent/mail/door\"]" "{\"hide\": [\"$D/spool\", \"$C/agent/mail/door/spool\"]}"
MEM=$M
if child n nest && out=$(aos req "$C" ext add kernel 2>&1) && upto 10 test -S "$C/kernel/.sock"; then
  ok nest-child-is-kernel
  mkdir -p "$W/cwd/g"; run g gnest "$W/srcagent/fsm-text" "$W/cwd/g" "$C"
  if [ "$rc" = 0 ] && upto 20 status "$G"; then ok nest-grandchild-up; else no nest-grandchild-up "rc=$rc $out
$(tail -5 "$G/log" 2>/dev/null)"; fi
  send nest-g-to-c "$G" "$C" n1 "$G" "$C" --to "$C"
  send nest-g-to-x "$G" "$X" n2 "$G" "$X" --to "$X"
  send nest-x-answers-g "$X" "$G" n3 "$X" "$G" --re "$(num "$X" in n2)"
  mkdir -p "$W/cwd/g2"
  SEEK="\"$X/.sock\",\"$X/kernel/.sock\",\"$X/agent/.sock\",\"$X/agent/save.json\",\".sock\",\"kernel/.sock\""
  SEEK="$SEEK,\"agent/.sock\",\"agent/save.json\",\"$D/.sock\",\"agent/mail/door/.sock\""
  if look g2 gnest "{\"paths\": [$SEEK]}" "$W/cwd/g2" "$C"; then
    for s in "$X/.sock" "$X/kernel/.sock" "$X/agent/.sock" "$X/agent/save.json"; do f "nest-no-X${s#"$X"}" "p:$s" "$NOT"; done
    for s in .sock kernel/.sock agent/.sock agent/save.json; do f "nest-no-C/$s" "p:$s" "$NOT"; done
    f nest-x-door "p:$D/.sock" '^sock$'; f nest-c-door "p:agent/mail/door/.sock" '^sock$'
  fi
  gone g2 "$C"; gone g "$C"
else no nest-child-is-kernel "$out
$(childlog n)"; fi
gone n

# 12. forged: a shut-in proc makes its door's .sock a link to X's door and puts links in its spool: a sender outside follows none
mkdir -p "$W/forge" "$W/forged"; echo untouched > "$W/victim"
cat > "$W/forge/.exec" <<SH
#!/usr/bin/env bash
cd "\$AOS_PROC_SELF/agent/mail/door" || exit 1
ln -s "$D/.sock" .sock && ln -s "$W/victim" spool/link && echo y > "\$AOS_PROC_SELF/forged"
while [ ! -e "\$AOS_PROC_SELF/step2" ]; do sleep 0.2; done
rm .sock; rm -rf spool 2>/dev/null; ln -sfn "$W/forged" spool 2>/dev/null; echo y > "\$AOS_PROC_SELF/forged2"
exec sleep 600
SH
chmod +x "$W/forge/.exec"
mk forge hidden
F=$X/kernel/procs/forge
run forge forge "$W/forge"
if [ "$rc" = 0 ] && upto 20 test -e "$F/forged" && [ -L "$F/agent/mail/door/.sock" ]; then
  ok forged-made
  out=$(echo body | aos req "$X" agent mail send --to "$F" forged1 2>&1); rc=$?
  sleep 1
  if [ "$rc" != 0 ] && [[ $out == *"not sent"* ]] && ! has "$X" forged1; then ok forged-sock-link-not-followed
  else no forged-sock-link-not-followed "rc=$rc $out
$(aos req "$X" agent mail ls -a 2>&1 | tail -3)"; fi
  touch "$F/step2"; upto 20 test -e "$F/forged2"
  [ -d "$F/agent/mail/door/spool" ] && [ ! -L "$F/agent/mail/door/spool" ] && ok forged-spool-folder-stays || no forged-spool-folder-stays "$(ls -la "$F/agent/mail/door")"
  out=$(echo body | aos req "$X" agent mail send --to "$F" forged2 2>&1); rc=$?
  if [ "$(cat "$W/victim")" = untouched ] && [ -z "$(ls -A "$W/forged")" ] && ! has "$X" forged2; then ok forged-spool-links-lead-nowhere
  else no forged-spool-links-lead-nowhere "rc=$rc $out; victim: $(head -c 100 "$W/victim"); $(ls -A "$W/forged")"; fi
else no forged-made "rc=$rc $out
$(tail -5 "$F/log" 2>/dev/null)"; fi
gone forge
finish
