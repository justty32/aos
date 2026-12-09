#!/bin/bash
# iface-ls.sh: test proto9/py/iface-ls (how iface-check would read an interface: checkers, descriptions, entries, reserved names, .aosm, escapes like .aosmi, places written wrong) on scratch trees and the iface-dir-1206 demo; checks it runs nothing. usage: tests/iface-ls.sh > tests/iface-ls.out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
PY=$PWD; LS=$PY/iface-ls; IC=$PY/iface-check; DIR=$(cd ../experiments/iface-dir-1206 && pwd)
mkdir -p "$HOME/.aos/scratch/base-check-1206"
W=$(mktemp -d "$HOME/.aos/scratch/base-check-1206/ls-XXXXXX") || exit 2
trap 'chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"' EXIT
. tests/aos-home.sh "$W/home" || exit 2                     # a scratch AOS_HOME, for the iface-check runs that use schema-check
cd "$W" || exit 2
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g; s|$DIR/|DIR/|g"; }
t() {  # t <wanted exit> <command and args...>: run, show the output, check the exit code
  local want=$1 out e; shift; out=$("$@" 2>&1); e=$?
  echo "\$ $(basename "$1") ${*:2}" | show; [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
yes_() { if eval "$2"; then ok=$((ok+1)); echo "  ok: $1"; else no=$((no+1)); echo "  NOT AS WANTED: $1"; fi; }
L=$W/log
logger() { printf '#!/bin/sh\necho "$0 $1" >> %s\n%s\n' "'$L'" "${2:-exit 0}" > "$1"; chmod 755 "$1"; }

echo "# a mixed tree: every kind of node"
mkdir -p i/M/.aos i/M/sub i/M/ent/inside
printf '{"description": "a mixed demo, \\"quoted\\"\\nsecond line", "rules": "later", "by": "hand"}\n' > i/M/.aosm
: > i/M/.aosmi; : > i/M/.aos/.meta; printf 'TARGET/.aos/x: a file\n' > i/M/.aos/x   # A/.aos is layout
: > i/M/.aosmii; : > i/M/.aos/.metai; : > i/M/.aosi   # .aosmii: T/.aosmi; .aos/.metai, .aosi are just names
logger i/M/run
printf '# notes\nTARGET/notes.md is any file.\n' > i/M/notes.md
printf '#!/bin/sh\necho "$0 $1" >> %s\n' "'$L'" > i/M/sh-text; chmod 644 i/M/sh-text   # pasted script text, no x
printf 'just words\n' > i/M/xtext; chmod 755 i/M/xtext                                  # x, but not a program
mkfifo i/M/fifo; chmod 200 i/M/fifo
: > i/M/none; chmod 000 i/M/none
printf 'oops, not json' > i/M/sub/.aosm; : > i/M/sub/.aosmi; printf 'a leaf\n' > i/M/sub/leaf
logger i/M/ent/.exec; : > i/M/ent/.aosmi; printf '{}' > i/M/ent/.aosm
rm -f "$L"; t 0 "$LS" i/M
yes_ "nothing ran" "[ ! -e '$L' ]"
t 0 "$LS" --with=/bin/sh i/M
yes_ "still nothing ran" "[ ! -e '$L' ]"

echo; echo "# what iface-ls says is what iface-check does"
mkdir -p i/C/sub i/C/ent o/C/sub o/C/ent; logger i/C/run; logger i/C/sub/run2; cp i/M/sh-text i/C/sub/desc
logger i/C/ent/.iface; : > o/C/run; : > o/C/sub/run2; : > o/C/sub/desc
t 0 "$LS" i/C
listed=$("$LS" i/C | awk '$2=="check"||$2=="entry"{print $1}' | sort | tr '\n' ' ')
rm -f "$L"; "$IC" i/C o/C > /dev/null 2>&1
ran=$(sed 's| .*||; s|^i/C/||; s|/\.iface$|/|' "$L" | sort | tr '\n' ' ')
echo "  listed as run: $listed"; echo "  iface-check ran: $ran"
yes_ "the same nodes" '[ "$listed" = "$ran" ]'
yes_ "the #! description was not run by iface-check" "! grep -q desc '$L'"
rm -f "$L"; "$IC" --with=/bin/sh i/C o/C > /dev/null 2>&1
yes_ "with --with, iface-check ran it, as iface-ls --with lists" "grep -qx 'i/C/sub/desc o/C/sub/desc' '$L' && $LS --with=/bin/sh i/C | grep -q '^sub/desc  *rule2 '"

echo; echo "# places written wrong: WRONG, exit 2, the rest still listed"
mkdir -p i/B/bad i/B/dotaos i/B/ok/.aos i/B/loop; : > i/B/bad/.iface; : > i/B/dotaos/.aos; ln -s /nonexistent-$$ i/B/dead   # dotaos/.aos: just a name (12-07)
logger i/B/ok/.aos/.exec; ln -s .. i/B/loop/up; printf 'fine\n' > i/B/zz
t 2 "$LS" i/B
mkdir -p i/B2; : > i/B2/.iface; t 2 "$LS" i/B2                 # A's own entry not executable
mkdir -p i/B5/.aos; : > i/B5/.aos/.iface; t 2 "$LS" i/B5       # 12-07: A/.aos/.iface is the entry of the subfolder .aos, not executable
mkdir -p i/B3; : > i/B3/.aos; t 0 "$LS" i/B3                    # 12-07: a file .aos is an ordinary name, not wrong
mkdir -p i/B4; printf 'not a program\n' > i/B4/.iface; chmod 755 i/B4/.iface; t 0 "$LS" i/B4   # iface-check finds out by running

echo; echo "# A is a file"
rm -f "$L"; logger i/f-run; t 0 "$LS" i/f-run
cp i/M/notes.md i/f-text; t 0 "$LS" i/f-text
cp i/M/sh-text i/f-sh; t 0 "$LS" i/f-sh
t 0 "$LS" --with=/bin/sh i/f-sh
t 0 "$LS" i/M/xtext
t 0 "$LS" i/M/fifo
yes_ "nothing ran" "[ ! -e '$L' ]"

echo; echo "# the iface-dir-1206 demo"
for n in proc-demo proc-test kernel-demo agent-src-demo agent-src-layout; do t 0 "$LS" "$DIR/iface/$n"; done
t 0 "$LS" "$DIR/demo/prog"; t 0 "$LS" "$DIR/demo/kernel-like"

echo; echo "# bad usage (want 2)"
t 2 "$LS"; t 2 "$LS" i/M i/C; t 2 "$LS" --frob i/M; t 2 "$LS" i/no-such

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
