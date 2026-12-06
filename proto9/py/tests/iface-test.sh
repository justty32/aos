#!/bin/bash
# iface-test.sh: test proto9/py/iface-test (fixture runner: ok/ bad/ why/) -- all pass, an ok case failing, a bad case fitting, a reason not found, broken interfaces, fixtures written wrong, a real interface. usage: tests/iface-test.sh > tests/iface-test.out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C
umask 022
PY=$PWD; IT=$PY/iface-test; D=tests/iface-test-demo; REAL=../experiments/iface-dir-1206/iface/agent-src-demo
mkdir -p "$HOME/.aos/scratch/base-fixture-1206"
W=$(mktemp -d "$HOME/.aos/scratch/base-fixture-1206/it-XXXXXX") || exit 2
trap 'chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"' EXIT
export TMPDIR=$W/tmp; mkdir -p "$TMPDIR"                     # fixture scripts' temp folders go here; must be left empty
. tests/aos-home.sh "$W/home" || exit 2                      # a scratch AOS_HOME: tool -> proto9/py, so #! lines find schema-check
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g; /^ *\^\{1,\}\$/d"; }   # caret lines: only some pythons print them
t() {  # t <wanted exit> <args to iface-test...>
  local want=$1 out e; shift; out=$("$IT" "$@" 2>&1); e=$?
  echo "\$ iface-test $*" | show; [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
yes_() { if eval "$2"; then ok=$((ok+1)); echo "  ok: $1"; else no=$((no+1)); echo "  NOT AS WANTED: $1"; fi; }
fx() { rm -rf "$W/$1"; cp -a "$D/cases" "$W/$1"; }           # fx <name>: a scratch copy of the note fixtures to break

echo "# all as wanted"
t 0 $D/note $D/cases
t 0 --show $D/note $D/cases
t 0 $D/note $D/make-cases                                     # a fixture script: makes ok/ bad/ why/ in a temp folder
yes_ "the fixture script's temp folder is gone" '[ -z "$(ls -A "$TMPDIR")" ]'
fx nowhy; rm -r "$W/nowhy/why"; t 0 $D/note "$W/nowhy"       # no why/: passes, warns that reasons were not checked

echo; echo "# not as wanted (want 1)"
fx okfail; rm "$W/okfail/ok/full/title"; t 1 $D/note "$W/okfail"            # an ok case that does not fit
fx badfit; mkdir -p "$W/badfit/bad/fine/body"; echo T > "$W/badfit/bad/fine/title"; t 1 $D/note "$W/badfit"   # a bad case that fits
fx why; echo "bad/no-title/body: missing" > "$W/why/why/no-title"; t 1 $D/note "$W/why"   # right exit, wrong reason
fx why2; printf 'title: empty\nsecond line not printed\n' > "$W/why2/why/empty-title"; t 1 $D/note "$W/why2"   # every line must be there

echo; echo "# broken interfaces: never all pass"
t 1 $D/note-typo-sh $D/cases                                  # "[" without "]": everything fits
t 1 $D/note-typo-py $D/cases                                  # a typo: exit 1 everywhere, looks like "does not fit"
t 1 $D/note-typo-py "$W/nowhy"                                # ... without why/ files only the ok cases catch it
t 1 $D/note-no-tool $D/cases                                  # #! program not there: env exits 127, cannot tell
mkdir -p "$W/i/wrong/.aos"; printf 'not a program\n' > "$W/i/wrong/.aos/.iface"; chmod 644 "$W/i/wrong/.aos/.iface"
t 1 "$W/i/wrong" $D/cases                                     # A written wrong: iface-check exits 2, cannot tell
printf '#!/bin/sh\nsleep 5\n' > "$W/i/slow"; chmod 755 "$W/i/slow"
s=$SECONDS; t 1 --wait=1 "$W/i/slow" $D/make-cases            # --wait goes to iface-check: timed out is cannot tell
yes_ "the slow checker was cut off" '[ $((SECONDS - s)) -lt 5 ]'

echo; echo "# one-sided fixtures"
fx onlyok; rm -r "$W/onlyok/bad" "$W/onlyok/why"; t 1 $D/note "$W/onlyok"; t 0 --one-sided $D/note "$W/onlyok"
fx onlybad; rm -r "$W/onlybad/ok"; t 1 $D/note "$W/onlybad"; t 0 --one-sided $D/note "$W/onlybad"

echo; echo "# fixtures written wrong, bad usage (want 2)"
t 2 $D/note "$W/no-such"
fx stray; mkdir "$W/stray/oks"; t 2 $D/note "$W/stray"       # a typo next to ok/
fx orphan; echo "x" > "$W/orphan/why/no-such"; t 2 $D/note "$W/orphan"
fx empty; : > "$W/empty/why/file"; t 2 $D/note "$W/empty"
fx whydir; rm "$W/whydir/why/file"; mkdir "$W/whydir/why/file"; t 2 $D/note "$W/whydir"
fx okfile; rm -r "$W/okfile/ok"; : > "$W/okfile/ok"; t 2 $D/note "$W/okfile"
mkdir -p "$W/none/ok" "$W/none/bad"; t 2 $D/note "$W/none"
printf '#!/bin/sh\nmkdir "$1/ok"; exit 3\n' > "$W/failing"; chmod 755 "$W/failing"; t 2 $D/note "$W/failing"
yes_ "the failing script's temp folder is gone" '[ -z "$(ls -A "$TMPDIR")" ]'
printf 'ok/x\n' > "$W/plain"; t 2 $D/note "$W/plain"         # a file that is not executable
t 2 "$W/no-such-iface" $D/cases
t 2; t 2 $D/note; t 2 --frob $D/note $D/cases; t 2 --wait=0 $D/note $D/cases; t 2 --run=maybe $D/note $D/cases

echo; echo "# a real interface: iface-dir-1206's agent-src-demo (read in place) with the fixtures in $D/agent-src"
t 0 $REAL $D/agent-src
mkdir -p "$W/home2/tool"; printf '#!/bin/sh\n: > "%s"\nexec "%s" "$@"\n' "$W/used" "$PY/iface-check" > "$W/home2/tool/iface-check"
chmod 755 "$W/home2/tool/iface-check"; ln -s "$PY/schema-check" "$W/home2/tool/schema-check"
AOS_HOME=$W/home2 t 0 $REAL $D/agent-src
yes_ "iface-check was taken from \$AOS_HOME/tool" '[ -e "$W/used" ]'
(unset AOS_HOME; t 1 $REAL $D/agent-src; echo "$ok $no" > "$W/count")   # no AOS_HOME: iface-check next to iface-test; schema-check is not found
read ok no < "$W/count"

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
