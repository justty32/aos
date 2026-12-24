#!/usr/bin/env bash
# blueprint-tree.sh: harness blueprint-tree: aos-blueprint build sends a proc's letter and goal once and destroy takes away only what is the blueprint's, on a root of its own.
# Boots a root at <work>/r with a human `boss` as sender; the blueprints start src/kernel and src/human procs (no model); python3 runs the repo's tool/blueprint, which is not installed.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init blueprint-tree "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
export AOS_HOME=$H
BP=$HERE/../../tool/blueprint/aos-blueprint
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT: GOT (all lines) matches the regex
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
ready() { for _ in $(seq 150); do aos req "$1" agent status >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
ab() {   # ab FILE ACTION ARGS...: run the tool; OUT, ERR, RC are what it printed and its exit code
  local f=$1 a=$2; shift 2
  OUT=$(python3 -B "$BP" "$a" "$f" "$R" --src "$S" "$@" 2>"$W/.err" </dev/null); RC=$?; ERR=$(cat "$W/.err")
}
xbuild() { ab "$W/x.py" build --var cwd="$W/c1"; chk "$1-build" '^0 5$' "$RC $(lines "$OUT")"; [ -z "$ERR" ] || printf '  | build stderr: %s\n' "$ERR"; }
lines() { printf '%s\n' "$1" | grep -c . ; }   # how many nonempty lines
others() { printf '%s\n' "$1" | grep -v "^$2 " ; }   # the lines not starting with a word
letters() { aos req "$1" agent mail ls --in 2>&1 | grep -c . ; }

out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); S=$W/s; mkdir -p "$S"
aos req "$R" kernel exec --name boss "$H/src/human" >/dev/null 2>&1 || die exec-boss "kernel exec boss failed"
BOSS=$R/kernel/procs/boss
ready "$BOSS" || die boss-ready "boss does not answer agent status"

# the team: (a) a human whose only request is a letter from boss; (b) a src() of human that carries goal, has a timer, a goal and a letter from a
cat > "$W/tree.py" <<'P'
from aos_blueprint import blueprint, proc, src, ref, var
c = src('wsrc', base='$AOS_HOME/src/human', ext_add={'agent': ['goal']}, timers={'tick': {'run': 'true', 'every': '1h'}})
blueprint({'team': proc('$AOS_HOME/src/kernel', procs={
    'a': proc('$AOS_HOME/src/human', mail=[{'from': var('from'), 'title': 'ping', 'text': 'from boss'}]),
    'b': proc(c, goal='keep the notes', mail=[{'from': ref('team/a'), 'title': 'from a'}]),
})})
P
K=$R/kernel/procs/team; A=$K/kernel/procs/a; B=$K/kernel/procs/b
ab "$W/tree.py" build --var from="$BOSS"
chk build-rc '^0$' "$RC"
chk build-done-lines '^7$' "$(lines "$OUT")"
chk build-only-done '^$' "$(others "$OUT" done)"
chk build-no-stderr '^$' "$ERR"
chk a-has-one-letter '^1$' "$(letters "$A")"
chk a-letter-from-boss "ping\$" "$(aos req "$A" agent mail ls --in 2>&1)"
chk b-has-one-letter '^1$' "$(letters "$B")"
chk b-goal '^goal: keep the notes$' "$(aos req "$B" agent goal 2>&1)"
chk b-timer-source '"name": "tick".*"source": true' "$(aos req "$B" agent timer ls -j 2>&1)"
boss_mail=$(aos req "$BOSS" agent mail ls -a 2>&1)

ab "$W/tree.py" build --var from="$BOSS"
chk again-rc '^0$' "$RC"
chk again-lines '^4$' "$(lines "$OUT")"
chk again-only-there '^$' "$(others "$OUT" there)"
chk again-a-one-letter '^1$' "$(letters "$A")"
chk again-b-one-letter '^1$' "$(letters "$B")"

# a proc of someone else under the team kernel: destroy takes the leaves, keeps the kernel
aos req "$K" kernel exec --name mine "$H/src/human" >/dev/null 2>&1 || die exec-mine "kernel exec mine failed"
ready "$K/kernel/procs/mine" || die mine-ready "mine does not answer agent status"
ab "$W/tree.py" destroy --var from="$BOSS"
chk destroy-mine-rc '^1$' "$RC"
chk destroy-mine-b "^done aos req $K kernel rm --kill b\$" "$OUT"
chk destroy-mine-a "^done aos req $K kernel rm --kill a\$" "$OUT"
chk destroy-mine-kept "^differs $K: holds mine\$" "$OUT"
chk destroy-mine-src-kept "^differs $S: not looked at, a proc was kept\$" "$OUT"
chk destroy-mine-list '^mine$' "$(aos req "$K" kernel ls 2>&1)"
chk destroy-mine-answers '^0$' "$(aos req "$K/kernel/procs/mine" agent status >/dev/null 2>&1; echo $?)"
chk destroy-mine-folders '^yes$' "$([ -d "$K" ] && [ -d "$S/wsrc" ] && [ ! -e "$B" ] && [ ! -e "$A" ] && echo yes)"

# mine taken out: now everything goes
aos req "$K" kernel rm --kill mine >/dev/null 2>&1
ab "$W/tree.py" destroy --var from="$BOSS"
chk destroy-rc '^0$' "$RC"
chk destroy-lines '^4$' "$(lines "$OUT")"
chk destroy-not-there-leaves "^not there aos req $K kernel rm --kill a\$" "$OUT"
chk destroy-team "^done aos req $R kernel rm --kill team\$" "$OUT"
chk destroy-src "^done rm -r $S/wsrc\$" "$OUT"
chk destroy-folders-gone '^yes$' "$([ ! -e "$K" ] && [ ! -e "$S/wsrc" ] && echo yes)"
chk destroy-boss-answers '^0$' "$(aos req "$BOSS" agent status >/dev/null 2>&1; echo $?)"
chk destroy-boss-mail-intact '^same$' "$([ "$(aos req "$BOSS" agent mail ls -a 2>&1)" = "$boss_mail" ] && echo same)"
ab "$W/tree.py" destroy --var from="$BOSS"
chk destroy-again-rc '^0$' "$RC"
chk destroy-again-lines '^2$' "$(lines "$OUT")"
chk destroy-again-only-not-there '^$' "$(others "$OUT" 'not there')"

# a kernel with three leaves: l (a cwd), tgt (an id that kernel add may take), m (a source folder of its own)
mkdir -p "$W/c1" "$W/c2"
cat > "$W/x.py" <<'P'
from aos_blueprint import blueprint, proc, src, var
x = src('xsrc', base='$AOS_HOME/src/human', system='x\n')
blueprint({'kx': proc('$AOS_HOME/src/kernel', procs={
    'l': proc('$AOS_HOME/src/human', cwd=var('cwd')), 'tgt': proc('$AOS_HOME/src/human'), 'm': proc(x),
})})
P
KX=$R/kernel/procs/kx; L=$KX/kernel/procs/l
xbuild x

# l was started in another cwd than the blueprint (by --var): kept, with the kernel holding it; the others go
ab "$W/x.py" destroy --var cwd="$W/c2"
chk cwd-rc '^1$' "$RC"
chk cwd-differs "^differs $L: cwd is $W/c1, the blueprint says $W/c2\$" "$OUT"
chk cwd-m-gone "^done aos req $KX kernel rm --kill m\$" "$OUT"
chk cwd-kernel-kept "^differs $KX: holds l\$" "$OUT"
chk cwd-l-answers '^0$' "$(aos req "$L" agent status >/dev/null 2>&1; echo $?)"
chk cwd-list '^l$' "$(aos req "$KX" kernel ls 2>&1)"
ab "$W/x.py" destroy --var cwd="$W/c1"
chk cwd-then-rc '^0$' "$RC"
chk cwd-then-gone '^yes$' "$([ ! -e "$KX" ] && [ ! -e "$S/xsrc" ] && echo yes)"

# a stopped leaf is removed
xbuild stopped-leaf
aos req "$KX" kernel kill l >/dev/null 2>&1
chk stopped-leaf-is-stopped '"id": "l".*"status": "stopped"' "$(aos req "$KX" kernel ls -j 2>&1)"
ab "$W/x.py" destroy --var cwd="$W/c1"
chk stopped-leaf-rc '^0$' "$RC"
chk stopped-leaf-removed "^done aos req $KX kernel rm --kill l\$" "$OUT"
chk stopped-leaf-all-gone '^yes$' "$([ ! -e "$KX" ] && [ ! -e "$S/xsrc" ] && echo yes)"

# a stopped kernel with a child under it is kept: its children cannot be listed
xbuild stopped-kernel
aos req "$R" kernel kill kx >/dev/null 2>&1
ab "$W/x.py" destroy --var cwd="$W/c1"
chk stopped-kernel-rc '^1$' "$RC"
chk stopped-kernel-differs "^differs $KX: stopped with procs under it\$" "$OUT"
chk stopped-kernel-kept '^yes$' "$([ -d "$L" ] && [ -d "$S/xsrc" ] && echo yes)"
aos req "$R" kernel rm --kill kx >/dev/null 2>&1; rm -rf "$S/xsrc"

# the source folder edited by hand: the procs go, the folder stays
xbuild edited-src
echo edited >> "$S/xsrc/agent/system.md"
ab "$W/x.py" destroy --var cwd="$W/c1"
chk edited-src-rc '^1$' "$RC"
chk edited-src-procs "^done aos req $R kernel rm --kill kx\$" "$OUT"
chk edited-src-differs "^differs $S/xsrc\$" "$OUT"
chk edited-src-kept '^yes$' "$([ -d "$S/xsrc" ] && [ ! -e "$KX" ] && echo yes)"
rm -rf "$S/xsrc"

# an id taken by kernel add: kept, and the proc it points at keeps running
aos req "$R" kernel exec --name kx "$H/src/kernel" >/dev/null 2>&1 || die exec-kx "kernel exec kx failed"
aos req "$R" kernel exec --name tgt "$H/src/human" >/dev/null 2>&1 || die exec-tgt "kernel exec tgt failed"
ready "$R/kernel/procs/tgt" || die tgt-ready "tgt does not answer agent status"
chk add-taken '^tgt$' "$(aos req "$KX" kernel add "$R/kernel/procs/tgt" 2>&1 | tail -1)"
ab "$W/x.py" build --var cwd="$W/c1"
chk add-build-rc '^0$' "$RC"
chk add-build-differs "^differs $KX/kernel/procs/tgt: it was added with kernel add" "$OUT"
ab "$W/x.py" destroy --var cwd="$W/c1"
chk add-destroy-rc '^1$' "$RC"
chk add-destroy-differs "^differs $KX/kernel/procs/tgt: it was added with kernel add" "$OUT"
chk add-destroy-kernel "^differs $KX: holds tgt\$" "$OUT"
chk add-target-alive '^0$' "$(aos req "$R/kernel/procs/tgt" agent status >/dev/null 2>&1; echo $?)"

# read: an agent whose llm line was changed after start gets a comment, without the line; one left alone gets none
for p in kept changed; do
  aos req "$R" kernel exec --name $p "$H/src/fsm-text" >/dev/null 2>&1 || die exec-$p "kernel exec $p failed"
  ready "$R/kernel/procs/$p" || die $p-ready "$p does not answer agent status"
done
aos req "$R/kernel/procs/changed" agent llm set /bin/false key-file-name >/dev/null 2>&1
rd=$(python3 -B "$BP" read "$R" 2>&1 </dev/null)
chk read-llm-changed "^ *# changed: its llm line was changed after start; a blueprint does not write it" "$rd"
chk read-llm-not-printed '^0$' "$(printf '%s\n' "$rd" | grep -c key-file-name)"
chk read-llm-kept '^0$' "$(printf '%s\n' "$rd" | grep -c '# kept:')"
. "$HERE/blueprint-ns.sh"      # ns=, log=, build --start / --skip-stopped, destroy --force
finish
