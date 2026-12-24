#!/usr/bin/env bash
# blueprint-cli.sh: harness blueprint-cli: aos-blueprint show with --var prints the exact plan, and every bad use or bad blueprint is exit 2 with nothing on stdout.
# No kernel: python3 runs the repo's tool/blueprint (it is not installed) against the scratch install; show looks at nothing, the other cases stop before any request.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init blueprint-cli "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
BP=$HERE/../../tool/blueprint/aos-blueprint
export AOS_HOME=$H
R=$W/root           # a root nobody serves: nothing below may reach it
S=$W/src

bp() { cat > "$W/$1.py"; }   # bp NAME < python: a blueprint file
ab() { python3 -B "$BP" "$@"; }
chk() {   # chk NAME WANT-RC WANT-STDERR-REGEX CMD...: stdout empty, the exit code, a stderr matching the regex
  local name=$1 rc=$2 re=$3; shift 3
  local out err got
  out=$("$@" 2>"$W/.err" </dev/null; echo "rc=$?"); got=${out##*rc=}; out=${out%rc=*}; err=$(cat "$W/.err")
  if [ "$got" = "$rc" ] && [ -z "$out" ] && printf '%s\n' "$err" | grep -Eq -- "$re"; then pass=$((pass+1)); echo "PASS $name"
  else fail=$((fail+1)); echo "FAIL $name"; printf '  want rc=%s, empty stdout, stderr /%s/\n  got rc=%s\n  stdout: %s\n  stderr: %s\n' "$rc" "$re" "$got" "$out" "$err" | sed 's/^/  | /'; fi
}

bp plan <<'P'
from aos_blueprint import blueprint, proc, src, ref, var
c = src('c', base='$AOS_HOME/src/human', ext_add={'agent': ['goal']},
        timers={'tick': {'run': 'echo hi', 'every': '10m'}, 'once': {'run': ['echo', 'x'], 'after': '5'}})
blueprint({'team': proc('$AOS_HOME/src/kernel', procs={
    'a': proc('$AOS_HOME/src/human', mail=[{'from': var('from'), 'title': 'hello', 'text': 'body', 'topic': 'tp'}]),
    'b': proc(c, goal=var('g'), mail=[{'from': ref('team/a'), 'title': '-dash'}]),
})})
P
K=$R/kernel/procs/team
t show-plan 0 "write $S/c from \$AOS_HOME/src/human: agent ext +goal, timers tick,once
aos req $R kernel exec --name team $H/src/kernel
aos req $K kernel exec --name a $H/src/human
aos req /boss agent mail send --to $K/kernel/procs/a --topic=tp -- hello <<< \"body\"
aos req $K kernel exec --name b $S/c
aos req $K/kernel/procs/b agent goal set <<< \"do it\"
aos req $K/kernel/procs/a agent mail send --to $K/kernel/procs/b -- -dash" "" \
  ab show "$W/plan.py" "$R" --src "$S" --var from=/boss --var g='do it'
t show-var-order 0 "$(ab show "$W/plan.py" "$R" --src "$S" --var from=/boss --var g='do it')" "" \
  ab show "$W/plan.py" --var g='do it' --src "$S" "$R" --var from=/boss

bp goal <<'P'
from aos_blueprint import blueprint, proc, var
blueprint({'a': proc('$AOS_HOME/src/human', goal=var('t'))})
P
t var-dash-value 0 "aos req $R kernel exec --name a $H/src/human
aos req $R/kernel/procs/a agent goal set <<< \"-n=1\"" "" ab show "$W/goal.py" "$R" --var t=-n=1
t var-value-with-eq 0 "aos req $R kernel exec --name a $H/src/human
aos req $R/kernel/procs/a agent goal set <<< \"a=b=c\"" "" ab show "$W/goal.py" "$R" --var t=a=b=c

# exit 2: bad use (nothing on stdout, nothing sent)
chk var-not-given 2 "var\('t'\): not given; add --var t=" ab show "$W/goal.py" "$R"
chk var-not-read 2 "--var zz is given, and the blueprint never reads it" ab show "$W/goal.py" "$R" --var t=x --var zz=1
chk var-twice 2 "--var t is given twice" ab show "$W/goal.py" "$R" --var t=x --var t=y
chk var-no-eq 2 "--var takes name=value.*got 'x'" ab show "$W/goal.py" "$R" --var x
chk var-then-src 2 "--var takes name=value.*got '--src'" ab show "$W/goal.py" "$R" --var --src "$S"
chk var-bad-name 2 "--var takes name=value" ab show "$W/goal.py" "$R" --var =x
chk src-twice 2 "--src is given twice" ab show "$W/goal.py" "$R" --var t=x --src "$S" --src "$S/2"
chk unknown-option 2 "-x: not an option of aos-blueprint" ab show "$W/goal.py" "$R" -x
chk var-on-read 2 "read takes only <root>, not --var" ab read "$R" --var t=x
chk src-on-read 2 "read takes only <root>, not --src" ab read "$R" --src "$S"
chk no-action 2 "the first word is show, build, destroy or read" ab "$W/goal.py" "$R"
chk missing-root 2 "show takes <blueprint.py> <root>" ab show "$W/goal.py" --var t=x

# exit 2: a blueprint that is wrong, found at the call
bp bad-from <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', mail=[{'from': 'relative/path', 'title': 'x'}])})
P
chk bad-letter-from 2 "from must be an absolute path or a ref\(\)" ab show "$W/bad-from.py" "$R"
bp bad-key <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', mail=[{'from': '/x', 'title': 'x', 'body': 'y'}])})
P
chk bad-letter-key 2 "must be a dict with the keys from and title" ab show "$W/bad-key.py" "$R"
bp bad-title <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', mail=[{'from': '/x', 'title': 'two\nlines'}])})
P
chk bad-letter-title 2 "title must be one non-empty line" ab show "$W/bad-title.py" "$R"
bp goal-rm <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', goal='x', ext_rm={'agent': ['goal']})})
P
chk goal-with-ext-rm 2 "goal is set but ext_rm takes goal out" ab show "$W/goal-rm.py" "$R"
bp timers-run <<'P'
from aos_blueprint import blueprint, proc, src
blueprint({'a': proc(src('c', base='$AOS_HOME/src/human', timers={'t': {'every': '1m'}}))})
P
chk bad-timers-no-run 2 "run must be a non-empty string" ab show "$W/timers-run.py" "$R" --src "$S"
bp timers-when <<'P'
from aos_blueprint import blueprint, proc, src
blueprint({'a': proc(src('c', base='$AOS_HOME/src/human', timers={'t': {'run': 'x'}}))})
P
chk bad-timers-no-when 2 "give one of every, after, at" ab show "$W/timers-when.py" "$R" --src "$S"
bp timers-dur <<'P'
from aos_blueprint import blueprint, proc, src
blueprint({'a': proc(src('c', base='$AOS_HOME/src/human', timers={'t': {'run': 'x', 'every': '0m'}}))})
P
chk bad-timers-duration 2 "every must be D" ab show "$W/timers-dur.py" "$R" --src "$S"
bp timers-key <<'P'
from aos_blueprint import blueprint, proc, src
blueprint({'a': proc(src('c', base='$AOS_HOME/src/human', timers={'t': {'run': 'x', 'every': '1m', 'when': 1}}))})
P
chk bad-timers-key 2 "must be a dict with the keys run, every" ab show "$W/timers-key.py" "$R" --src "$S"

# ns= and log=: after --cwd, before --env; $AOS_HOME expanded in ns
bp nslog <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', cwd='/tmp', env=['K'], ns=['/l/b.json', '$AOS_HOME/l/a.json', '/l//c.json'], log='log.txt')})
P
t show-ns-log 0 "aos req $R kernel exec --name a --cwd /tmp --log log.txt --ns /l/b.json --ns $H/l/a.json --ns /l/c.json --env K=... $H/src/human" "" \
  ab show "$W/nslog.py" "$R"
badkw() {   # badkw NAME REGEX KEYWORD: proc(..., KEYWORD) is exit 2
  printf "from aos_blueprint import blueprint, proc\nblueprint({'a': proc('\$AOS_HOME/src/human', %s)})\n" "$3" > "$W/$1.py"
  chk "$1" 2 "$2" ab show "$W/$1.py" "$R"
}
badkw ns-string "ns must be a list" "ns='/l/a.json'"
badkw ns-relative "ns 'a.json' is relative" "ns=['a.json']"
badkw ns-twice "is given twice" "ns=['/l/a.json', '/l/./a.json']"
badkw log-path "log must be one file name" "log='a/b'"
badkw log-dots "log must be one file name" "log='..'"
badkw log-dash "log must be one file name" "log='-x'"
badkw log-empty "log must be one file name" "log=''"
badkw log-newline "log must be one file name" "log='a\\nb'"

# args=: '--' and then the target and its arguments, after every flag; none: as without args
bp args <<'P'
from aos_blueprint import blueprint, proc
blueprint({'a': proc('$AOS_HOME/src/human', log='log.txt', args=['x', '-y', '--']), 'b': proc('$AOS_HOME/src/human', args=[])})
P
t show-args 0 "aos req $R kernel exec --name a --log log.txt -- $H/src/human x -y --
aos req $R kernel exec --name b $H/src/human" "" ab show "$W/args.py" "$R"
badkw args-string "args must be a list of strings" "args='x'"
badkw args-number "args must be a list of strings" "args=['x', 1]"
badkw args-nul "args must be a list of strings without NUL" "args=['a\\0b']"

# the flags of build and destroy
chk start-on-destroy 2 "--start is for build, not destroy" ab destroy "$W/goal.py" "$R" --var t=x --start
chk skip-on-show 2 "--skip-stopped is for build, not show" ab show "$W/goal.py" "$R" --var t=x --skip-stopped
chk force-on-build 2 "--force is for destroy, not build" ab build "$W/goal.py" "$R" --var t=x --force
chk start-and-skip 2 "--start and --skip-stopped: give one of them" ab build "$W/goal.py" "$R" --var t=x --start --skip-stopped

# src() without --src: show and destroy both say so (destroy before it asks the root anything)
chk show-src-no-dir 2 "give the folder for them: --src" ab show "$W/plan.py" "$R" --var from=/boss --var g=x
chk destroy-src-no-dir 2 "give the folder for them: --src" ab destroy "$W/plan.py" "$R" --var from=/boss --var g=x
chk build-src-no-dir 2 "give the folder for them: --src" ab build "$W/plan.py" "$R" --var from=/boss --var g=x
t nothing-written 0 "" "" sh -c "ls -A '$S' 2>/dev/null; true"
finish
