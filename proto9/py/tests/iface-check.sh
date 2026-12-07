#!/bin/bash
# iface-check.sh: test proto9/py/iface-check (rules 1-5 of aos interface rules v0.1 as of 12-07: answers on stdout, entries .iface/.exec, the edge cases, --run/--wait/--with, description leaves, .aosm, escapes like .aosmi) on scratch objects, plus aos's own interface files as rule 1 cases. usage: tests/iface-check.sh > tests/iface-check.out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
PY=$PWD; IC=$PY/iface-check; MOD=$(cd ../experiments/iface-modules-1205/iface && pwd)
mkdir -p "$HOME/.aos/scratch/base-check-1206"
W=$(mktemp -d "$HOME/.aos/scratch/base-check-1206/ic-XXXXXX") || exit 2
PIDS=                                                        # background procs this test started: only these get killed
trap 'for p in $PIDS; do kill "$p" 2>/dev/null; done; chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"' EXIT
. tests/aos-home.sh "$W/home" || exit 2                     # a scratch AOS_HOME: the interface files' #! line finds schema-check there
cd "$W" || exit 2                                            # paths below are relative to the scratch folder
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g; s|$MOD/|MOD/|g; s|iface-check-[A-Za-z0-9_]\{8\}/|iface-check-XXXXXXXX/|g"; }
t() {  # t <wanted exit> <args to iface-check...>
  local want=$1 out e; shift; out=$("$IC" "$@" 2>&1); e=$?
  echo "\$ iface-check $*" | show; [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
yes_() { if eval "$2"; then ok=$((ok+1)); echo "  ok: $1"; else no=$((no+1)); echo "  NOT AS WANTED: $1"; fi; }
sh_() { printf '#!/bin/sh\n%s\n' "$2" > "$1"; chmod 755 "$1"; }   # sh_ <file> <body>: a small executable checker
L=$W/log                                                     # checkers that log what they were run with
logger() { sh_ "$1" "echo \"\$0 \$1\" >> '$L'; ${2:-exit 0}"; }

mkdir -p i o tmp                                              # i: interfaces, o: targets
export TMPDIR=$W/tmp                                         # rule 3 makes its reply path here; it must be left empty
mkdir -p o/D/sub o/D/.aos; : > o/D/f; : > o/D/sub/g; : > o/D/.aos/x; : > o/D/extra; : > o/F
ln -s /nonexistent-$$ o/D/dead
sh_ i/isdir 'test -d "$1"'
sh_ i/absent 'test ! -e "$1"'
sh_ i/isfile 'test -f "$1"'
sh_ i/prog2 'test -d "$2"'                                   # a rule 2 program: PROG A TARGET
sh_ i/slow 'sleep 30'
sh_ i/noint 'exit 0'; sed -i '1s|.*|#!/no/such/interpreter|' i/noint
printf 'just words, no #! line\n' > i/text; cp i/text i/xtext; chmod 755 i/xtext
printf '#!/bin/sh\ntest -d "$1"\n' > i/rdir; chmod 644 i/rdir    # readable, not executable, a #! line: still a description
: > i/none; chmod 000 i/none
: > i/wonly; chmod 200 i/wonly; mkfifo i/fifo; chmod 200 i/fifo

echo "# rule 1: an executable file -- run  A TARGET"
t 0 /usr/bin/true o/D
t 1 /usr/bin/false o/D
t 0 i/isdir o/D
t 1 i/isdir o/F
t 0 i/absent o/nothing                                        # a missing target goes to the checker as it is
t 1 i/noint o/D                                               # the #! program is not there: does not fit
s=$SECONDS; t 1 --wait=1 i/slow o/D
yes_ "the slow checker was killed within the limit" '[ $((SECONDS - s)) -lt 5 ]'
logger i/argv; t 0 i/argv 'o/a b;$(touch PWNED)'               # no sh: the target goes through as one word
yes_ "target passed literally, nothing ran from it" "[ ! -e PWNED ] && grep -qF 'o/a b;\$(touch PWNED)' '$L'"
t 2 --run=no i/isdir o/D
echo "## executable, but the system says it is not a program: on to rule 2"
t 2 i/xtext o/D
t 0 --with=i/prog2 i/xtext o/D
echo "## the answer is on stdout (12-07, spec 3.2): line 1 \"ok\" fits, \"error: ...\" cannot tell, anything else does not; empty: the exit code"
sh_ i/says-ok1 'echo ok; exit 1'; t 0 i/says-ok1 o/D                 # stdout wins over the exit code
sh_ i/says-why0 'echo "$1: too small"; exit 0'; t 1 i/says-why0 o/D   # reasons on stdout: does not fit, even with 0
sh_ i/says-err 'echo "error: cannot read the thing"'; t 2 i/says-err o/D
sh_ i/says-blank 'echo "   "'; t 0 i/says-blank o/D                  # blanks only count as empty: exit 0 fits
sh_ i/says-blank3 'printf "\n\n"; exit 3'; t 1 i/says-blank3 o/D
sh_ i/says-none2 'echo "usage: ..." >&2; exit 2'; t 2 i/says-none2 o/D   # empty and exit 2: cannot tell (12-07, seg. 95)
mkdir -p i/Lnone2; cp i/says-none2 i/Lnone2/f; t 2 i/Lnone2 o/D            # the same as a node in a layout
sh_ i/says-why2 'echo "$1: too small"; exit 2'; t 1 i/says-why2 o/D       # not empty: stdout wins, the 2 does not count
sh_ i/says-late 'echo; echo ok'; t 1 i/says-late o/D                 # line 1 is blank, not "ok"
sh_ i/says-noise 'echo "a warning" >&2; exit 0'; t 0 i/says-noise o/D   # a checker's stderr is kept apart, not the answer
yes_ "stdout is just \"ok\"; the checker's stderr comes after it on stderr" "[ \"\$('$IC' i/says-noise o/D 2>/dev/null)\" = ok ] && [ \"\$('$IC' i/says-noise o/D 2>&1 | head -n1)\" = ok ]"
yes_ "does not fit: line 1 is ours, then the checker's stdout" "[ \"\$('$IC' i/says-why0 o/D 2>/dev/null)\" = \"\$(printf 'o/D: does not fit i/says-why0 (exit 0)\\no/D: too small')\" ]"

echo; echo "# rule 2: a readable file without x -- a description, unless --with: PROGRAM A TARGET"
t 2 i/text o/D                                                # no --with: a description, cannot tell
rm -f "$L"; printf '#!/bin/sh\necho "$0 $1" >> %s\ntest -e "$1"\n' "'$L'" > i/rlog; chmod 644 i/rlog
t 2 i/rlog o/D                                                # a #! line without x does not count: still 2
t 2 i/rlog o/nothing
yes_ "the #! text was not run" "[ ! -e '$L' ]"
t 2 i/rdir o/F
t 0 --with=i/prog2 i/text o/D
t 1 --with=i/prog2 i/text o/F
t 0 --with=/bin/sh i/rdir o/D                                  # --with names the program: then it runs
t 1 --with=/bin/sh i/rdir o/F
t 2 --with=/no/such/program i/text o/D
t 2 --run=no i/rdir o/D
t 2 --run=no --with=/bin/sh i/rdir o/D

echo; echo "# rule 3: writable only -- append \"TARGET RESULT\" to A, wait for one line at RESULT (\"ok\" fits, as a stdout)"
DEMO=$PY/tests/iface-check-fifo-demo; RL=$W/rlog
serve() {  # serve <fifo> [mode]: start the demo other end in the background, wait until it is reading
  rm -f "$W/ready"; "$DEMO" "$1" "$W/ready" "$RL" "${2:-dir}" & PIDS="$PIDS $!"
  for _ in $(seq 50); do [ -e "$W/ready" ] && return 0; sleep 0.1; done; echo "  the demo did not start"; return 1
}
mkdir -p "o/a b"; serve i/q3
t 0 i/q3 o/D
yes_ "the line was TARGET and a reply path in TMPDIR" "tail -n1 '$RL' | grep -qx 'o/D $W/tmp/iface-check-[^ /]*/result'"
t 1 i/q3 o/F
t 0 i/q3 "o/a b"                                              # a blank in TARGET is fine: split at the last blank
yes_ "a target with a blank went in whole" "tail -n1 '$RL' | grep -q '^o/a b $W/tmp/'"
n=$(wc -l < "$RL"); t 2 i/q3 "$(printf 'o/D\nx')"            # a newline in TARGET: refused, nothing written
yes_ "nothing was written for it" "[ \"\$(wc -l < '$RL')\" = $n ]"
mkfifo i/q3err; serve i/q3err err; t 2 i/q3err o/D                     # answered "error: ...": cannot tell
mkfifo i/q3mute; serve i/q3mute mute
s=$SECONDS; t 2 --wait=1 i/q3mute o/D                         # read but never answered: cannot tell
yes_ "gave up within the limit" '[ $((SECONDS - s)) -lt 4 ]'
s=$SECONDS; t 2 i/fifo o/D                                    # a FIFO nobody reads: 2 at once, no hang
yes_ "no reader is known at once" '[ $((SECONDS - s)) -lt 2 ]'
printf 'old\n' > i/wonly; chmod 200 i/wonly; t 2 --wait=1 i/wonly o/D   # a plain file nobody answers: 2 after the limit
chmod 600 i/wonly; yes_ "appended, not truncated" "[ \"\$(head -n1 i/wonly)\" = old ] && grep -q '^o/D $W/tmp/' i/wonly"
t 2 --run=no i/q3 o/D
t 2 i/none o/D                                                # no r, w or x: no rule applies
yes_ "every reply path was cleaned up" '[ -z "$(ls -A tmp)" ]'

echo; echo "# rule 4: a folder with an entry, A/.iface else A/.exec (12-07: no .aos/ level) -- only the entry runs"
rm -f "$L"
mkdir -p i/E1/must-not-matter; logger i/E1/.iface 'test -d "$1"'
t 0 i/E1 o/D
t 1 i/E1 o/F
yes_ "the entry got the target as its one argument" "grep -qx 'i/E1/.iface o/F' '$L'"
mkdir -p i/E2/must-not-matter; logger i/E2/.exec; t 0 i/E2 o/F           # no .iface: .exec
yes_ "A/.exec got the target as its one argument" "grep -qx 'i/E2/.exec o/F' '$L'"
mkdir -p i/E4/.iface; t 2 i/E4 o/D                                       # an entry that is a folder
mkdir -p i/E5; cp i/xtext i/E5/.iface; t 2 i/E5 o/D                      # an entry that is not a program
mkdir -p i/E6; ln -s ../isdir i/E6/.iface; t 0 i/E6 o/D                  # an entry that is a link
mkdir -p i/E7; ln -s /nonexistent-$$ i/E7/.iface; t 2 i/E7 o/D
mkdir -p i/E8; sh_ i/E8/.iface 'echo "error: this entry cannot tell"'; t 2 i/E8 o/D   # an entry answering error:
t 2 --run=no i/E1 o/D
echo "## the order: A/.iface, then A/.exec -- only the first one there runs"
mkdir -p i/P; for n in .iface .exec; do logger i/P/$n; done
for n in .iface .exec; do
  rm -f "$L"; t 0 i/P o/D; yes_ "only i/P/$n ran" "[ \"\$(cat '$L')\" = 'i/P/$n o/D' ]"; rm -f i/P/$n
done
rm -f "$L"; t 0 i/P o/D; yes_ "neither left: rule 5 (empty layout), nothing ran" "[ ! -e '$L' ]"
echo "## the first one there not executable: written wrong (2), the later one not tried, no fall back to rule 5"
mkdir -p i/Eb3/sub; : > i/Eb3/.iface; logger i/Eb3/.exec; rm -f "$L"
t 2 i/Eb3 o/D                                                 # rule 5 would fit (o/D/sub is there)
yes_ "A/.exec was not run" "[ ! -e '$L' ]"
mkdir -p i/Eb5/.exec; t 2 i/Eb5 o/D                            # A/.exec is a folder
mkdir -p i/Eb6; cp i/xtext i/Eb6/.iface; t 2 i/Eb6 o/D           # not a program
echo "## 12-07: A/.aos/.iface and A/.aos/.exec are no entry of A; they make A/.aos a subfolder with an entry (rule 5)"
mkdir -p i/Eo1/.aos; logger i/Eo1/.aos/.iface 'test -d "$1"'; rm -f "$L"
t 0 i/Eo1 o/D
yes_ "A/.aos/.iface got TARGET/.aos" "grep -qx 'i/Eo1/.aos/.iface o/D/.aos' '$L'"
mkdir -p o/N; t 1 i/Eo1 o/N; t 1 i/Eo1 o/F                     # o/N has no .aos; o/F is not a folder
mkdir -p i/Eo2/.aos; logger i/Eo2/.aos/.exec; t 0 i/Eo2 o/D
mkdir -p i/Eo3/.aos; : > i/Eo3/.aos/.exec; t 2 i/Eo3 o/D          # the subfolder's entry not executable: written wrong
echo "## with an entry, A/.aosm and A/.aos/.meta change nothing: there or not, file or folder"
for m in f d; do
  cp -a i/E1 i/Em$m; cp -a i/E1 i/Et$m; mkdir -p i/Et$m/.aos
  if [ $m = f ]; then sh_ i/Em$m/.aosm 'exit 7'; sh_ i/Et$m/.aos/.meta 'exit 7'; else mkdir i/Em$m/.aosm i/Et$m/.aos/.meta; fi
  t 0 i/Em$m o/D; t 1 i/Em$m o/F; t 0 i/Et$m o/D; t 1 i/Et$m o/F
done
mkdir -p i/Lm1/.aos/.meta/x; t 1 i/Lm1 o/D                     # rule 5: A/.aos is layout (2026-12-06 evening): TARGET/.aos/.meta/x
echo "## A/.aos is an ordinary name (12-07): a file there is layout, not written wrong"
mkdir -p i/Ef o/Fa; : > i/Ef/.aos; : > o/Fa/.aos; t 1 i/Ef o/D; t 0 i/Ef o/Fa; t 0 --run=no i/Ef o/Fa   # o/D/.aos is a folder
mkdir -p i/Ef2/sub; : > i/Ef2/sub/.aos; t 1 i/Ef2 o/D          # o/D/sub/.aos missing

echo; echo "# rule 5: a folder without an entry -- compare the layout, then judge each node"
mkdir -p i/L/sub i/L/.aos; : > i/L/f; : > i/L/sub/g; : > i/L/.aos/x
t 0 i/L o/D                                                   # o/D/extra: not in A, does not matter
mkdir -p i/Lm; : > i/Lm/f; : > i/Lm/gone; mkdir i/Lm/gonedir; : > i/Lm/gonedir/deep
t 1 i/Lm o/D
mkdir -p i/Lk/f i/Lk/sub; t 1 i/Lk o/D                         # o/D/f is a file, want a folder
mkdir -p i/Lk2; : > i/Lk2/sub; t 1 i/Lk2 o/D                   # o/D/sub is a folder, want a file
mkdir -p i/Le; t 0 i/Le o/D; t 1 i/Le o/F; t 1 i/Le o/nothing   # empty A: any folder fits
echo "## A/.aos is layout like any folder (2026-12-06 evening \"都按照推薦\"): A/.aos/x is TARGET/.aos/x; .aos stacked twice is gone"
mkdir -p i/La/.aos; : > i/La/.aos/x; t 0 i/La o/D
: > i/La/.aos/y; t 1 i/La o/D
mkdir -p i/La0/.aos; t 0 i/La0 o/D; t 1 i/La0 o/Y              # an empty A/.aos: TARGET must have a .aos folder
mkdir -p i/La2/.aos/.aos; : > i/La2/.aos/.aos/x; t 1 i/La2 o/D   # A/.aos/.aos/x now means TARGET/.aos/.aos/x
mkdir -p o/D2/.aos/.aos; : > o/D2/.aos/.aos/x; t 0 i/La2 o/D2
mkdir -p i/La3/.aos/sub; logger i/La3/.aos/sub/.exec; t 1 i/La3 o/D2; mkdir -p o/D2/.aos/sub; t 0 i/La3 o/D2   # an entry deeper in .aos: a subfolder with an entry
echo "## nodes are judged by rules 1-4, each against its TARGET node"
rm -f "$L"; mkdir -p i/Ln/sub; logger i/Ln/f; logger i/Ln/sub/g 'exit 3'
t 1 i/Ln o/D
yes_ "each executable node ran once with its own target node" "grep -qx 'i/Ln/f o/D/f' '$L' && grep -qx 'i/Ln/sub/g o/D/sub/g' '$L'"
mkdir -p i/Lerr; sh_ i/Lerr/f 'echo "error: broke"'; t 2 i/Lerr o/D   # a node answering "error: ...": cannot tell
mkdir -p i/Lmix; sh_ i/Lmix/f 'echo "$1: no"'; sh_ i/Lmix/sub 'echo "error: broke"'; t 2 i/Lmix o/D
yes_ "line 1 is the error even after a node that did not fit" "[ \"\$('$IC' i/Lmix o/D 2>/dev/null | head -n1 | cut -c1-7)\" = 'error: ' ]"
echo "## a checker node is not held to the same kind (12-07, agent 75th para.): TARGET must have the name, the checker judges"
mkdir -p i/Kc; ln -s ../isdir i/Kc/sub; t 0 i/Kc o/D             # an executable leaf against the folder o/D/sub
ln -s ../isdir i/Kc/f; t 1 i/Kc o/D                             # o/D/f is a file: the checker says no
mkdir -p i/Kc2; ln -s ../absent i/Kc2/gone; t 1 i/Kc2 o/D        # a missing name is still missing; the checker is not asked
mkdir -p i/Kc3/f; ln -s /usr/bin/true i/Kc3/f/.iface; t 0 i/Kc3 o/D   # a subfolder with an entry against the file o/D/f
mkdir -p i/Kc4; cp i/xtext i/Kc4/sub; t 1 i/Kc4 o/D              # x but not a program: a description, so kinds count again
t 0 --run=no i/Kc o/D
echo "## a readable leaf without x is a description: counts as fits, silently, never run -- even with a #! line"
mkdir -p i/Lr; cp i/text i/Lr/f; t 0 i/Lr o/D
rm -f "$L"; mkdir -p i/Lr2/sub; cp i/rlog i/Lr2/f; cp i/rlog i/Lr2/sub/g; printf '#!/bin/sh\nexit 1\n' > i/Lr2/no; chmod 644 i/Lr2/no
: > o/D/no; t 0 i/Lr2 o/D
yes_ "none of the #! texts ran" "[ ! -e '$L' ]"
t 1 i/Lr2 o/F                                                 # the layout still counts
mkdir -p i/Lr3; cp i/xtext i/Lr3/f; t 0 i/Lr3 o/D             # x but not a program: a description, with a warning
echo "## --with: then every readable leaf without x runs as  PROGRAM LEAF TARGET-NODE"
rm -f "$L"; t 1 --with=/bin/sh i/Lr2 o/D                       # i/Lr2/no exits 1
yes_ "both #! texts ran with their target nodes" "grep -qx 'i/Lr2/f o/D/f' '$L' && grep -qx 'i/Lr2/sub/g o/D/sub/g' '$L'"
rm -f i/Lr2/no; t 0 --with=/bin/sh i/Lr2 o/D
t 1 --with=i/prog2 i/Lr o/D                                   # prog2 wants TARGET/f a folder
rm -f "$L"; mkdir -p i/Lr4; logger i/Lr4/f; t 0 --with=/bin/false i/Lr4 o/D   # an executable leaf is rule 1: --with does not touch it
yes_ "the executable leaf ran itself" "grep -qx 'i/Lr4/f o/D/f' '$L'"
t 0 --run=no --with=/bin/sh i/Lr2 o/D
mkdir -p i/Lw; : > i/Lw/f; chmod 200 i/Lw/f; t 2 --wait=1 i/Lw o/D   # rule 3 in a tree, nobody answers: 2
mkdir -p i/L3; ln -s ../q3 i/L3/f; t 1 i/L3 o/D           # a rule 3 node: o/D/f is not a folder
mkdir -p i/L3b/sub; ln -s ../../q3 i/L3b/sub/g; t 1 i/L3b o/D
mkdir -p i/Lt; cp i/slow i/Lt/f; t 1 --wait=1 i/Lt o/D
echo "## a subfolder with an entry (its .iface, else its .exec): only its entry runs, its insides are not compared"
rm -f "$L"; mkdir -p i/Ls/sub/not-required; logger i/Ls/sub/.iface
t 0 i/Ls o/D
mkdir -p i/Lb2/sub/not-required; logger i/Lb2/sub/.exec; t 0 i/Lb2 o/D
yes_ "the subfolder's .iface / .exec got TARGET/sub" "grep -qx 'i/Ls/sub/.iface o/D/sub' '$L' && grep -qx 'i/Lb2/sub/.exec o/D/sub' '$L'"
mkdir -p i/Ls2/sub; : > i/Ls2/sub/.iface; t 2 i/Ls2 o/D            # its entry not executable: written wrong
echo "## ...but the subfolder itself is layout: TARGET must have the name; its kind is the entry's to judge (12-07)"
mkdir -p i/Ls3/nosuch; ln -s /usr/bin/true i/Ls3/nosuch/.iface; t 1 i/Ls3 o/D     # o/D/nosuch missing
mkdir -p i/Ls4/f; ln -s /usr/bin/true i/Ls4/f/.iface; t 0 i/Ls4 o/D                # o/D/f is a file: the entry says fine
mkdir -p i/Lb4/f; ln -s ../../isdir i/Lb4/f/.exec; t 1 i/Lb4 o/D                   # ...this entry wants a folder
mkdir -p i/Ls5/sub/.aos; ln -s /usr/bin/true i/Ls5/sub/.aos/.iface; t 1 i/Ls5 o/D   # sub/.aos/.iface: o/D/sub/.aos missing
echo "## a .aosm anywhere in A is not a requirement (2026-12-06): TARGET need not have it; it is never run or walked into"
mkdir -p o/Mf o/Md/.aosm; : > o/Mf/.aosm
rm -f "$L"; mkdir -p i/Lmf; logger i/Lmf/.aosm 'exit 7'; t 0 i/Lmf o/D; t 0 i/Lmf o/Mf; t 0 i/Lmf o/Md; t 1 i/Lmf o/F
yes_ "the executable .aosm was not run" "[ ! -e '$L' ]"
mkdir -p i/Lmd/.aosm/x; t 0 i/Lmd o/D; t 0 i/Lmd o/Mf                     # a .aosm folder: its insides are no requirement either
mkdir -p i/Lms/sub; : > i/Lms/sub/.aosm; t 0 i/Lms o/D                  # in a subfolder too: o/D/sub/.aosm not needed
: > i/Lms/gone; t 1 i/Lms o/D                                           # the rest of the layout still counts
echo "## .aosm is read first, as a JSON object (2026-12-06 \"A.description\"); it changes no answer, a bad one is a warning"
mkdir -p i/Ma/sub; printf '{"description": "a demo", "rules": ["kept"]}\n' > i/Ma/.aosm; : > i/Ma/sub/g
printf '{"description": "sub"}' > i/Ma/sub/.aosm; t 0 i/Ma o/D; t 1 i/Ma o/F
for bad in 'not json' '[1, 2]' '{"description": 5}' ''; do
  mkdir -p i/Mb; printf '%s' "$bad" > i/Mb/.aosm; : > i/Mb/sub; t 1 i/Mb o/D; rm i/Mb/sub; t 0 i/Mb o/D
done
printf '\377\376' > i/Mb/.aosm; t 0 i/Mb o/D                     # not UTF-8
rm i/Mb/.aosm; mkfifo i/Mb/.aosm; t 0 i/Mb o/D                     # a FIFO .aosm: never opened, no hang
mkdir -p i/Mc; printf 'oops' > i/Mc/.aosm; logger i/Mc/.iface 'test -d "$1"'; t 0 i/Mc o/D; t 1 i/Mc o/F  # with an entry
mkdir -p i/Md/sub; printf '{' > i/Md/sub/.aosm; logger i/Md/sub/.iface; t 0 i/Md o/D   # a subfolder with an entry
t 0 --run=no i/Mb o/D
yes_ "iface-check's own warnings are on stdout, after the answer (12-07 pm): .aosm bad, --run=no skip, x but not a program" "[ \"\$('$IC' i/Mb o/D 2>/dev/null | sed -n '1p;2s/: .*//p' | tr '\\n' ' ')\" = 'ok iface-check ' ] && '$IC' --run=no i/Kc o/D 2>/dev/null | sed -n 2p | grep -q 'iface-check: warning: .*--run=no' && [ -z \"\$('$IC' i/Lr3 o/D 2>&1 >/dev/null)\" ] && '$IC' i/Lr3 o/D 2>/dev/null | sed -n 2p | grep -q 'iface-check: warning: '"
echo "## escape (2026-12-06 evening): .aosm plus i is an ordinary node for TARGET/.aosm -- .aosmi"
mkdir -p o/Y/sub o/Yd/.aosm o/Yd/sub; : > o/Y/.aosm; : > o/Y/sub/g; mkdir -p o/Yl2; ln -s /nonexistent-$$ o/Yl2/.aosm
mkdir -p i/Ye; : > i/Ye/.aosmi                                       # an empty text .aosmi: TARGET/.aosm, a file
t 0 i/Ye o/Y; t 1 i/Ye o/D                                           # o/D has no .aosm
t 1 i/Ye o/Yd                                                        # a .aosm folder: same kind as .aosmi, so not
t 1 i/Ye o/Yl2                                                       # a broken link is not there
t 1 i/Ye o/F                                                         # TARGET not a folder: that one line
rm -f "$L"; mkdir -p i/Yr; logger i/Yr/.aosmi 'grep -q description "$1"'   # an executable .aosmi: run with TARGET/.aosm
printf '{"description": "y"}' > o/Yd/sub/.aosm; mkdir -p o/Yj; printf '{}' > o/Yj/.aosm
t 0 i/Yr o/Yd/sub; t 1 i/Yr o/Yj; t 1 i/Yr o/D
yes_ "the .aosmi checker ran with TARGET/.aosm" "grep -qx 'i/Yr/.aosmi o/Yd/sub/.aosm' '$L'"
mkdir -p i/Yf/.aosmi; t 0 i/Yf o/Yd; t 1 i/Yf o/Y                     # a .aosmi folder: TARGET/.aosm must be a folder
mkdir -p i/Ys/sub; : > i/Ys/sub/.aosmi; : > i/Ys/sub/g
t 1 i/Ys o/Y                                                         # in a subfolder: o/Y/sub has no .aosm
: > o/Y/sub/.aosm; t 0 i/Ys o/Y; t 1 i/Ys o/D
mkdir -p i/Yo; : > i/Yo/.aosme; t 1 i/Yo o/Y; : > o/Y/.aosme; t 0 i/Yo o/Y   # .aosme is just a name now: TARGET/.aosme
mkdir -p i/Yx; : > i/Yx/.aosmi; ln -s /usr/bin/true i/Yx/.iface; t 0 i/Yx o/D   # a folder with an entry: escapes do not count
mkdir -p i/Yy/sub; : > i/Yy/sub/.aosmi; ln -s /usr/bin/true i/Yy/sub/.iface; t 0 i/Yy o/D
t 0 --run=no i/Ye o/Y; t 1 --run=no i/Ye o/D
echo "## .aosm is the one reserved name (2026-12-06 evening): .aosi, .aos/.metai are just names"
mkdir -p o/Z/.aos; : > o/Z/.aos/.meta; : > o/Z/.aosm
mkdir -p i/Zb; : > i/Zb/.aosi; t 1 i/Zb o/Z; : > o/Z/.aosi; t 0 i/Zb o/Z   # .aosi: TARGET/.aosi
mkdir -p i/Zm/.aos; : > i/Zm/.aos/.metai; t 1 i/Zm o/Z; : > o/Z/.aos/.metai; t 0 i/Zm o/Z   # TARGET/.aos/.metai
mkdir -p i/Zu/.aos; : > i/Zu/.aos/.aosmi; t 1 i/Zu o/D; : > o/Z/.aos/.aosm; t 0 i/Zu o/Z   # .aos/.aosmi: TARGET/.aos/.aosm, like any folder
echo "## one more i, one more level: .aosmii is TARGET/.aosmi"
mkdir -p i/Zr; : > i/Zr/.aosmii; t 1 i/Zr o/Z; : > o/Z/.aosmi; t 0 i/Zr o/Z
mkdir -p i/Zr3; : > i/Zr3/.aosmiii; t 1 i/Zr3 o/Z; : > o/Z/.aosmii; t 0 i/Zr3 o/Z

echo "## links, loops, unreadable folders, A missing"
mkdir -p i/Lln; ln -s ../isfile i/Lln/f; t 0 i/Lln o/D           # a link to a shared checker
ln -s ../isfile i/Lln/sub; t 1 i/Lln o/D                        # a checker against the folder o/D/sub: isfile says no
mkdir -p i/Lb; ln -s /nonexistent-$$ i/Lb/x; t 2 i/Lb o/D
mkdir -p i/Lloop/a; ln -s .. i/Lloop/a/up; t 2 i/Lloop o/D
mkdir -p i/Ld; : > i/Ld/dead; t 1 i/Ld o/D                       # TARGET's broken link counts as missing
mkdir -p i/Lu/sub; chmod 000 i/Lu/sub; t 2 i/Lu o/D; chmod 755 i/Lu/sub
t 2 i/no-such o/D
rm -f "$L"; mkdir -p i/Self/sub; logger i/Self/run; t 0 i/Self i/Self   # A and TARGET the same: runs with itself
yes_ "the node ran once, with itself as target" "[ \"\$(cat '$L')\" = 'i/Self/run i/Self/run' ]"
echo "## --run=no: compare layouts only, run and write nothing"
rm -f "$L"; t 0 --run=no i/Ln o/D; t 0 --run=no i/Lw o/D; t 1 --run=no i/Lm o/D
yes_ "nothing ran" "[ ! -e '$L' ]"

echo; echo "# aos's own interface files (rule 1: a #! line to schema-check, then JSON), read in place"
x() { : > "$1"; chmod "$2" "$1"; }
mkdir -p o/K/procs/a/.aos; x o/K/exec 555; x o/K/procs_ctl 555; ln -s /proc/$$ o/K/procs/a/.aos/proc
mkdir -p o/Kbad/procs; x o/Kbad/exec 644; : > o/Kbad/procs/junk
mkdir -p o/S/prompts o/S/tools; x o/S/.exec 755; x o/S/llm 755
same() {  # same <iface> <target>: iface-check and running the file directly must answer the same
  local d; "$MOD/$1" "$2" > /dev/null 2>&1; d=$?; t "$d" "$MOD/$1" "$2"
}
same kernel-demo o/K; same kernel-demo o/Kbad; same proc-demo o/K/procs/a; same proc-demo o/K
same agent-src-demo o/S; same agent-src-demo o/K; same kernel-ns o/K
echo "## the same file without x: a description; with --with=schema-check, rule 2, same answers"
cp "$MOD/proc-demo" i/proc-demo-r; chmod 644 i/proc-demo-r
for f in kernel-demo kernel-ns; do sed "s|\"proc-demo\"|\"$MOD/proc-demo\"|; s|\"kernel-demo\"|\"$MOD/kernel-demo\"|" "$MOD/$f" > i/$f-r; done
SC=--with=$PY/schema-check
t 2 i/proc-demo-r o/K/procs/a
t 0 "$SC" i/proc-demo-r o/K/procs/a; t 1 "$SC" i/proc-demo-r o/K; t 0 "$SC" i/kernel-demo-r o/K; t 1 "$SC" i/kernel-demo-r o/Kbad
echo "## a folder interface whose leaves are those files"
mkdir -p i/KF/procs/a; ln -s "$MOD/proc-demo" i/KF/procs/a/.iface   # entry: a link to the proc-demo file
ln -s /usr/bin/true i/KF/exec; ln -s /usr/bin/true i/KF/procs_ctl
t 0 i/KF o/K; t 1 i/KF o/Kbad

echo; echo "# bad usage (want 2)"
t 2; t 2 i/isdir; t 2 --frob i/isdir o/D; t 2 --wait=0 i/isdir o/D; t 2 --run=maybe i/isdir o/D

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
