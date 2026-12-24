# blueprint-ns.sh: part of harness blueprint-tree, sourced by blueprint-tree.sh: ns=, log=, args= blueprints (shut in, shared list, memory cap, read), build --start / --skip-stopped, destroy --force.
# Uses that harness's root ($R), helpers and boss. The shut-in cases need bwrap; the memory cap one also a systemd user session (a NOTE and no PASS counted without).
for p in kx tgt kept changed; do aos req "$R" kernel rm --kill "$p" >/dev/null 2>&1; done   # leftovers of the part above: only boss stays
BOXED=$(command -v bwrap)
ls_of() { aos req "$1" kernel ls -j 2>&1 | grep "\"id\": \"$2\""; }   # the line of one proc
answers() { aos req "$1" agent status >/dev/null 2>&1; echo $?; }
gone() { [ ! -e "$1" ] && echo yes; }
NT=$R/kernel/procs/nt; NL=$NT/kernel/procs/l; SK=$NT/kernel/procs/sk

if [ -z "$BOXED" ]; then echo "NOTE blueprint-ns: no bwrap, the shut-in cases are skipped (no PASS counted)"; else
mkdir -p "$W/ns"
printf '{"fs":{"rest":"hidden","ro":["sys","%s"]}}\n' "$H" > "$W/ns/box.json"
echo '{"fs":{"rest":"open"}}' > "$W/ns/open.json"
cat > "$W/ns.py" <<'P'
from aos_blueprint import blueprint, proc, var
box = [var('box')]
blueprint({'nt': proc('$AOS_HOME/src/kernel', procs={
    'l': proc('$AOS_HOME/src/human', ns=box, log='log.txt', ext_add={'agent': ['goal']}, goal='stay in',
              mail=[{'from': var('from'), 'title': 'ping'}]),
    'sk': proc('$AOS_HOME/src/kernel', ns=box, log='log.txt', procs={'c': proc('$AOS_HOME/src/human')}),
})})
P
nsb() { ab "$W/ns.py" "$1" --var box="$W/ns/box.json" --var from="$BOSS" "${@:2}"; }

ab "$W/ns.py" build --var box="$W/ns/none.json" --var from="$BOSS"
chk ns-missing-rc '^2 0$' "$RC $(lines "$OUT")"
chk ns-missing-why "nt/l: ns $W/ns/none.json is not a file\$" "$ERR"

nsb build
chk ns-build '^0 7$' "$RC $(lines "$OUT")"
[ -z "$ERR" ] || printf '  | build stderr: %s\n' "$ERR"
chk ns-build-line "^done aos req $NT kernel exec --name l --log log.txt --ns $W/ns/box.json $H/src/human\$" "$OUT"
chk ns-leaf-shut-in "\"log\": \"log.txt\".*\"ns\": \\[\"$W/ns/box.json\"\\]" "$(ls_of "$NT" l)"
chk ns-kernel-shut-in "\"ns\": \\[\"$W/ns/box.json\"\\]" "$(ls_of "$NT" sk)"
chk ns-files '^yes$' "$([ -f "$NL/ns/list.json" ] && [ -f "$NL/log.txt" ] && [ -f "$SK/ns/list.json" ] && [ -f "$SK/log.txt" ] && echo yes)"
chk ns-leaf-got-goal-and-letter '^goal: stay in 1$' "$(aos req "$NL" agent goal 2>&1) $(letters "$NL")"
chk ns-grandchild-answers '^0$' "$(answers "$SK/kernel/procs/c")"
nsb build
chk ns-again '^0$' "$RC"
chk ns-again-only-there '^$' "$(others "$OUT" there)"

# read: ns= and log= come back, and building from that text finds everything there
python3 -B "$BP" read "$R" > "$W/read.py" 2>"$W/.err" </dev/null
chk ns-read-rc '^0$' "$?"
chk ns-read-leaf "'l': proc\\('\\\$AOS_HOME/src/human'.*log='log.txt', ns=\\['$W/ns/box.json'\\]" "$(cat "$W/read.py")"
ab "$W/read.py" build
chk ns-read-build '^0$' "$RC"
chk ns-read-build-only-there '^$' "$(others "$OUT" there)"
chk ns-read-build-leaf "^there aos req $NT kernel exec --name l --log log.txt --ns $W/ns/box.json " "$OUT"

# the same ids with other --ns lists or another log: reported by build
ab "$W/ns.py" build --var box="$W/ns/open.json" --var from="$BOSS"
chk ns-other-list "^differs $NL: ns lists are \\['$W/ns/box.json'\\], the blueprint says \\['$W/ns/open.json'\\]\$" "$OUT"
nsb destroy
chk ns-destroy '^0$' "$RC"
chk ns-destroy-only-done '^$' "$(others "$OUT" done)"
chk ns-destroy-gone '^yes$' "$(gone "$NT")"

# the leaf started by hand without --log and --ns: kept, and it says which
cat > "$W/leaf.py" <<'P'
from aos_blueprint import blueprint, proc, var
blueprint({'leaf': proc('$AOS_HOME/src/human', ns=[var('box')], log='log.txt')})
P
LF=$R/kernel/procs/leaf
aos req "$R" kernel exec --name leaf "$H/src/human" >/dev/null 2>&1 || die exec-leaf "kernel exec leaf failed"
ab "$W/leaf.py" destroy --var box="$W/ns/box.json"
chk ns-hand-rc '^1$' "$RC"
chk ns-hand-log "^differs $LF: log is None, the blueprint says log.txt\$" "$OUT"
chk ns-hand-ns "^differs $LF: ns lists are \\[\\], the blueprint says \\['$W/ns/box.json'\\]\$" "$OUT"
chk ns-hand-kept '^0$' "$(answers "$LF")"
aos req "$R" kernel rm --kill leaf >/dev/null 2>&1

# a kernel with a shared list: the list is the kernel's own, never a difference, never written by read
cp "$W/ns/open.json" "$R/kernel/ns.json"
ab "$W/leaf.py" build --var box="$W/ns/box.json"
chk ns-shared-build '^0 1$' "$RC $(lines "$OUT")"
chk ns-shared-in-ls "\"ns\": \\[\"$R/kernel/ns.json\", \"$W/ns/box.json\"\\]" "$(ls_of "$R" leaf)"
ab "$W/leaf.py" build --var box="$W/ns/box.json"
chk ns-shared-again '^0$' "$RC"
chk ns-shared-again-only-there '^$' "$(others "$OUT" there)"
rd=$(python3 -B "$BP" read "$R" 2>&1 </dev/null)
chk ns-shared-read-comment "^    # $R/kernel/ns.json is given to every proc of this kernel; a blueprint does not write it\$" "$rd"
chk ns-shared-read-own-only "'leaf': proc\\(.*ns=\\['$W/ns/box.json'\\]\\)" "$rd"
ab "$W/leaf.py" destroy --var box="$W/ns/box.json"
chk ns-shared-destroy '^0$' "$RC"
chk ns-shared-gone '^yes$' "$(gone "$LF")"
rm -f "$R/kernel/ns.json"

# a list that only caps memory shuts nothing in (needs a systemd user session)
echo '{"mem":"768M"}' > "$W/ns/mem.json"
if ! got=$(aos req "$R" kernel exec --name probe --ns "$W/ns/mem.json" "$H/src/human" 2>&1); then
  echo "NOTE blueprint-ns: the memory cap case is skipped: $got (no PASS counted)"
else
  aos req "$R" kernel rm --kill probe >/dev/null 2>&1
  ab "$W/leaf.py" build --var box="$W/ns/mem.json"
  chk ns-mem-build '^0 1$' "$RC $(lines "$OUT")"
  ab "$W/leaf.py" build --var box="$W/ns/mem.json"
  chk ns-mem-again '^0$' "$RC"
  chk ns-mem-again-only-there '^$' "$(others "$OUT" there)"
  chk ns-mem-read "(ns=\\['$W/ns/mem.json'\\]|# leaf: started with an --ns list that only limits use)" "$(python3 -B "$BP" read "$R" 2>&1 </dev/null)"
  sed 's/ns=\[var(.box.)\], //' "$W/leaf.py" > "$W/nons.py"
  ab "$W/nons.py" destroy
  chk ns-mem-none-given-kept "^differs $LF: (ns lists are \\['$W/ns/mem.json'\\]|it was started with an --ns list that only limits use)" "$OUT"
  ab "$W/leaf.py" destroy --var box="$W/ns/mem.json"
  chk ns-mem-destroy '^0$' "$RC"
  chk ns-mem-gone '^yes$' "$(gone "$LF")"
fi
fi

# args=: build passes them, a rerun compares them, read writes them back (the program only sleeps, whatever it is given)
printf '#!/bin/sh\nexec sleep 600\n' > "$W/argp"; chmod +x "$W/argp"
cat > "$W/args.py" <<'P'
from aos_blueprint import blueprint, proc, var
blueprint({'ar': proc(var('prog'), args=['one', 'two words', '--log'])})
P
sed "s/args=\[.*\])})/args=['one'])})/" "$W/args.py" > "$W/args1.py"
sed "s/, args=\[.*\])})/)})/" "$W/args.py" > "$W/args0.py"
AR=$R/kernel/procs/ar
HAS="\\['one', 'two words', '--log'\\]"
ab "$W/args.py" build --var prog="$W/argp"
chk args-build '^0 1$' "$RC $(lines "$OUT")"
chk args-build-line "^done aos req $R kernel exec --name ar -- $W/argp one two words --log\$" "$OUT"
chk args-in-ls "\"args\": \\[\"one\", \"two words\", \"--log\"\\]" "$(ls_of "$R" ar)"
ab "$W/args.py" build --var prog="$W/argp"
chk args-again '^0$' "$RC"
chk args-again-only-there '^$' "$(others "$OUT" there)"
ab "$W/args1.py" build --var prog="$W/argp"
chk args-other "^differs $AR: args are $HAS, the blueprint says \\['one'\\]\$" "$OUT"
ab "$W/args0.py" destroy --var prog="$W/argp"
chk args-none-destroy-rc '^1$' "$RC"
chk args-none-destroy-why "^differs $AR: args are $HAS, the blueprint says \\[\\]\$" "$OUT"
python3 -B "$BP" read "$R" > "$W/argsread.py" 2>"$W/.err" </dev/null
chk args-read "'ar': proc\\('$W/argp', args=$HAS\\)" "$(cat "$W/argsread.py")"
ab "$W/argsread.py" build
chk args-read-build '^0$' "$RC"
chk args-read-build-only-there '^$' "$(others "$OUT" there)"
aos req "$R" kernel kill ar >/dev/null 2>&1
ab "$W/args1.py" build --start --var prog="$W/argp"
chk args-other-still-stopped '"status": "stopped"' "$(ls_of "$R" ar)"
ab "$W/args.py" build --start --var prog="$W/argp"
chk args-start "^done aos req $R kernel start ar\$" "$OUT"
ab "$W/args.py" destroy --var prog="$W/argp"
chk args-destroy '^0$' "$RC"
chk args-destroy-gone '^yes$' "$(gone "$AR")"

# build at a stopped proc: stop (default), --skip-stopped, --start
cat > "$W/st.py" <<'P'
from aos_blueprint import blueprint, proc
blueprint({'hold': proc('$AOS_HOME/src/kernel', procs={'c': proc('$AOS_HOME/src/human')}),
           'after': proc('$AOS_HOME/src/human')})
P
HO=$R/kernel/procs/hold; C=$HO/kernel/procs/c; AF=$R/kernel/procs/after
aos req "$R" kernel exec --name hold "$H/src/kernel" >/dev/null 2>&1 || die exec-hold "kernel exec hold failed"
aos req "$R" kernel kill hold >/dev/null 2>&1
ab "$W/st.py" build
chk stop-default '^1 0$' "$RC $(lines "$OUT")"
chk stop-default-names-flags "stopped at $HO: it is stopped;.*--start.*--skip-stopped" "$ERR"
chk stop-default-after-not-built '^yes$' "$(gone "$AF")"
ab "$W/st.py" build --skip-stopped
chk skip-rc '^0$' "$RC"
chk skip-line "^skipped $HO: it is stopped; nothing sent to it; the 1 proc\\(s\\) the blueprint puts under it are not built\$" "$OUT"
chk skip-builds-the-next '^0$' "$(answers "$AF")"
chk skip-child-not-built '^yes$' "$(gone "$C")"
ab "$W/st.py" build --start
chk start-rc '^0$' "$RC"
chk start-line "^done aos req $R kernel start hold\$" "$OUT"
chk start-builds-child "^done aos req $HO kernel exec --name c " "$OUT"
chk start-child-answers '^0$' "$(answers "$C")"
ab "$W/st.py" destroy
chk start-then-destroy '^0$' "$RC"

# a stopped agent: --start gives it no goal and no letter; one skipped cannot send a letter
cat > "$W/goal.py" <<'P'
from aos_blueprint import blueprint, proc, ref, var
blueprint({'g': proc('$AOS_HOME/src/human', ext_add={'agent': ['goal']}, goal='once', mail=[{'from': var('from'), 'title': 'once'}]),
           'h': proc('$AOS_HOME/src/human', mail=[{'from': ref('g'), 'title': 'from g'}])})
P
G=$R/kernel/procs/g
ab "$W/goal.py" build --var from="$BOSS"
chk goal-built '^0$' "$RC"
aos req "$R" kernel kill g >/dev/null 2>&1; aos req "$R" kernel rm --kill h >/dev/null 2>&1
ab "$W/goal.py" build --var from="$BOSS" --skip-stopped
chk skip-sender-rc '^1$' "$RC"
chk skip-sender-why "mail\\[0\\] from = ref\\('g'\\).*was not built or does not run" "$ERR"
aos req "$R" kernel exec --name h "$H/src/human" >/dev/null 2>&1 || die exec-h "kernel exec h failed"
ab "$W/goal.py" build --var from="$BOSS" --start
chk start-agent '^0$' "$RC"
chk start-agent-no-goal-no-letter '^0 1$' "$(printf '%s\n' "$OUT" | grep -Ec 'goal set|mail send') $(letters "$G")"
chk start-agent-answers '^0$' "$(answers "$G")"
ab "$W/goal.py" destroy --var from="$BOSS"

# --start never starts a proc that is not the blueprint's
aos req "$R" kernel exec --name after "$H/src/fsm-text" >/dev/null 2>&1 || die exec-after "kernel exec after failed"
aos req "$R" kernel kill after >/dev/null 2>&1
ab "$W/st.py" build --start
chk start-other-says "^differs $AF: target is $H/src/fsm-text, the blueprint says $H/src/human\$" "$OUT"
chk start-other-not-started '"status": "stopped"' "$(ls_of "$R" after)"
# destroy --force keeps it too
ab "$W/st.py" destroy --force
chk force-other-target-rc '^1$' "$RC"
chk force-other-target-stays '^yes$' "$([ -d "$AF" ] && echo yes)"
aos req "$R" kernel rm --kill after >/dev/null 2>&1

# destroy --force: a holder goes with what the blueprint does not list
cat > "$W/fo.py" <<'P'
from aos_blueprint import blueprint, proc
blueprint({'fo': proc('$AOS_HOME/src/kernel', procs={'a': proc('$AOS_HOME/src/human')})})
P
FO=$R/kernel/procs/fo
fobuild() { ab "$W/fo.py" build; chk "$1-build" '^0$' "$RC"; }
mine() { aos req "$FO" kernel exec --name mine "$H/src/human" >/dev/null 2>&1 || die exec-mine "kernel exec mine failed"; }
fobuild force-mine; mine
ab "$W/fo.py" destroy
chk force-without-keeps "^differs $FO: holds mine\$" "$OUT"
ab "$W/fo.py" build
OUT=$(AOS_AGENT_SELF=$FO python3 -B "$BP" destroy "$W/fo.py" "$R" --force 2>&1 </dev/null); RC=$?
chk force-caller-under "^differs $FO: the caller runs under it\$" "$OUT"
chk force-caller-under-kept '^1 yes$' "$RC $([ -d "$FO" ] && echo yes)"
ab "$W/fo.py" build
ab "$W/fo.py" destroy --force
chk force-mine '^0$' "$RC"
chk force-mine-a-first "^done aos req $FO kernel rm --kill a\$" "$(printf '%s\n' "$OUT" | head -1)"
chk force-mine-line "^done aos req $R kernel rm --kill fo \\(with: mine\\)\$" "$OUT"
chk force-mine-gone '^yes$' "$(gone "$FO")"
fobuild force-stopped
aos req "$R" kernel kill fo >/dev/null 2>&1
ab "$W/fo.py" destroy --force
chk force-stopped '^0 1$' "$RC $(lines "$OUT")"
chk force-stopped-line "^done aos req $R kernel rm --kill fo \\(with: a\\)\$" "$OUT"
chk force-stopped-gone '^yes$' "$(gone "$FO")"
fobuild force-add
TG=$R/kernel/procs/tgt
aos req "$R" kernel exec --name tgt "$H/src/human" >/dev/null 2>&1 || die exec-tgt "kernel exec tgt failed"
ready "$TG" || die tgt-ready "tgt does not answer agent status"
aos req "$FO" kernel add "$TG" >/dev/null 2>&1
ab "$W/fo.py" destroy --force
chk force-add-line "^done aos req $R kernel rm --kill fo \\(with: tgt\\)\$" "$OUT"
chk force-add-target-alive '^0 0$' "$RC $(answers "$TG")"
aos req "$R" kernel rm --kill tgt >/dev/null 2>&1
fobuild force-unlisted
aos req "$FO" kernel rm --kill a >/dev/null 2>&1
mkdir -p "$FO/kernel/procs/a"; echo note > "$FO/kernel/procs/a/notes"
ab "$W/fo.py" destroy --force
chk force-unlisted-says "^differs $FO/kernel/procs/a: a folder the kernel does not list\$" "$OUT"
chk force-unlisted-line "^done aos req $R kernel rm --kill fo \\(with: a\\)\$" "$OUT"
chk force-unlisted-gone '^0 yes$' "$RC $(gone "$FO")"
# a child that is not the blueprint's is reported, goes with its holder, and is not counted as kept
aos req "$R" kernel exec --name fo "$H/src/kernel" >/dev/null 2>&1 || die exec-fo "kernel exec fo failed"
for _ in $(seq 100); do aos req "$FO" kernel ls >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$FO" kernel exec --name a "$H/src/fsm-text" >/dev/null 2>&1 || die exec-a "kernel exec a failed"
ab "$W/fo.py" destroy --force
chk force-differing-child '^0$' "$RC"
chk force-differing-child-says "^differs $FO/kernel/procs/a: target is " "$OUT"
chk force-differing-child-line "^done aos req $R kernel rm --kill fo \\(with: a\\)\$" "$OUT"

# 6: the shared list by whatever path leads to <k>/kernel is left out; another ns.json is not (no kernel needed)
mkdir -p "$W/lk/real/kernel" "$W/lk/other"; ln -sfn real "$W/lk/lnk"
own() { python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from aos_blueprint_diff import own_lists; print(own_lists(sys.argv[3:], sys.argv[2]))' "$HERE/../../tool/blueprint" "$@" 2>&1; }
chk shared-by-link "^\['$W/lk/other/ns.json'\]\$" "$(own "$W/lk/real" "$W/lk/lnk/kernel/ns.json" "$W/lk/other/ns.json")"
chk shared-root-by-link '^\[\]$' "$(own "$W/lk/lnk" "$W/lk/real/kernel/ns.json")"

# 4: --start starts only a proc without any difference
mkdir -p "$W/ns"; [ -f "$W/ns/box.json" ] || echo '{"fs":{"rest":"open"}}' > "$W/ns/box.json"
cat > "$W/d4.py" <<'P'
from aos_blueprint import blueprint, proc, var
blueprint({'d4': proc('$AOS_HOME/src/human', ns=[var('box')])})
P
D4=$R/kernel/procs/d4
aos req "$R" kernel exec --name d4 "$H/src/human" >/dev/null 2>&1 || die exec-d4 "kernel exec d4 failed"
aos req "$R" kernel kill d4 >/dev/null 2>&1
ab "$W/d4.py" build --start --var box="$W/ns/box.json"
chk start-differing-rc '^0$' "$RC"
chk start-differing-says "^differs $D4: it is stopped; not started\$" "$OUT"
chk start-differing-why "^differs $D4: ns lists are \[\], the blueprint says \['$W/ns/box.json'\]\$" "$OUT"
chk start-differing-still-stopped '"status": "stopped"' "$(ls_of "$R" d4)"
aos req "$R" kernel rm --kill d4 >/dev/null 2>&1

# 5: a proc never started: its --ns lists are not known, whatever the blueprint says
sed "s/, ns=\[var(.box.)\]//" "$W/d4.py" > "$W/d5.py"
aos req "$R" kernel exec --stopped --name d4 --ns "$W/ns/box.json" "$H/src/human" >/dev/null 2>&1 || die exec-never "kernel exec --stopped failed"
UNKNOWN="^differs $D4: it was never started; its --ns lists are not known\$"
ab "$W/d4.py" build --start --var box="$W/ns/box.json"
chk never-given-build "$UNKNOWN" "$OUT"
chk never-given-still-stopped '"status": "stopped"' "$(ls_of "$R" d4)"
ab "$W/d5.py" build --start
chk never-none-build "$UNKNOWN" "$OUT"
chk never-none-still-stopped '"status": "stopped"' "$(ls_of "$R" d4)"
ab "$W/d4.py" destroy --var box="$W/ns/box.json"
chk never-destroy-given '^1$' "$RC"
chk never-destroy-given-why "$UNKNOWN" "$OUT"
ab "$W/d5.py" destroy --force
chk never-destroy-none '^1$' "$RC"
chk never-destroy-none-why "$UNKNOWN" "$OUT"
chk never-read-comment "^    # d4: it was never started; its --ns lists are not known\$" "$(python3 -B "$BP" read "$R" 2>&1 </dev/null)"
aos req "$R" kernel rm --kill d4 >/dev/null 2>&1

# 1: --start at a kernel that is still waking its children
cat > "$W/wk.py" <<'P'
from aos_blueprint import blueprint, proc
blueprint({'wk': proc('$AOS_HOME/src/kernel', procs={f'c{i}': proc('$AOS_HOME/src/human') for i in range(4)})})
P
WK=$R/kernel/procs/wk
ab "$W/wk.py" build
chk wake-build '^0$' "$RC"
for n in 1 2 3; do
  for i in 0 1 2 3; do ready "$WK/kernel/procs/c$i" || die wake-ready "c$i does not answer"; done
  aos req "$R" kernel kill wk >/dev/null 2>&1
  ab "$W/wk.py" build --start
  chk "wake-$n-rc" '^0$' "$RC"
  [ -z "$ERR" ] || printf '  | build stderr: %s\n' "$ERR"
  got=; for i in 0 1 2 3; do ready "$WK/kernel/procs/c$i" && got=$got$i; done
  chk "wake-$n-children-answer" '^0123$' "$got"
done
ab "$W/wk.py" destroy
chk wake-destroy '^0$' "$RC"

# a kernel that does not name lists that only limit use in "ls -j" (no "ns" in the entry, the record there): made up here,
# so it is checked whichever kernel is installed
mkdir -p "$W/fake/k/kernel/procs/a/ns"; echo '{}' > "$W/fake/k/kernel/procs/a/ns/list.json"
got=$(python3 -B - "$HERE/../../tool/blueprint" "$W/fake/k" 2>&1 <<'P'
import os, sys
sys.path.insert(0, sys.argv[1])
import aos_blueprint_read as rd
from aos_blueprint import proc
from aos_blueprint_run import _differs
k = sys.argv[2]
x = os.path.join(k, 'kernel', 'procs', 'a')
entry = {'id': 'a', 'kind': 'exec', 'status': 'running', 'target': '/t'}
rd.kernel_ls = lambda home, at: ({'a': dict(entry)}, '')
mem, box = (os.path.join(os.path.dirname(k), n) for n in ('mem.json', 'box.json'))
open(mem, 'w').write('{"mem": "768M", "cpu": "50%"}')
open(box, 'w').write('{"mem": "768M", "fs": {"rest": "open"}}')
def say(tag):
    given, none = (_differs(entry, proc('/t', ns=n), '/h', None, k, x)[0] for n in ([mem], []))
    print(f'{tag}-given {given}')
    for what, n in (('box', [mem, box]), ('unreadable', [mem + '.gone'])):
        print(f'{tag}-{what} {_differs(entry, proc("/t", ns=n), "/h", None, k, x)[0]}')
    print(f'{tag}-none {none}')
    print(''.join(f'{tag}-read {s.strip()}\n' for s in rd.read(k, '/h')[0] if 'only limits use' in s), end='')
say('own')
open(os.path.join(k, 'kernel', 'ns.json'), 'w').write('{}')
say('shared')
P
)
chk limited-given-no-difference '^own-given \[\]$' "$got"
ONLY="\\[\"it was started with an --ns list that only limits use, the blueprint says \\["
chk limited-box-given-differs "^own-box $ONLY.*/mem.json', .*/box.json'\\]\"\\]\$" "$got"
chk limited-unreadable-given-differs "^shared-unreadable $ONLY.*mem.json.gone'" "$got"
chk limited-none-given-differs "^own-none \\['it was started with an --ns list that only limits use; the blueprint gives none'\\]\$" "$got"
chk limited-read-comment "^own-read # a: started with an --ns list that only limits use; 'kernel ls -j' does not name it\$" "$got"
chk limited-shared-none-no-difference '^shared-none \[\]$' "$got"
chk limited-shared-no-read-comment '^0$' "$(printf '%s\n' "$got" | grep -c '^shared-read')"
