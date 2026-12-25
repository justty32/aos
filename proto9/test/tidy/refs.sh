#!/usr/bin/env bash
# refs.sh: harness aos-refs: AGENTS/tools/tidy/aos-refs finds every class on a made-up tree, and repoints llm lines on a real scratch root.
# Part 1 boots nothing (--outside points into <work>, a fake crontab is first on PATH). Part 2 boots a root at <work>/r.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init aos-refs "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
REFS=$(realpath "$HERE/../../../AGENTS/tools/tidy/aos-refs")
R=$W/r; SLEEPER=
trap '[ -n "$SLEEPER" ] && kill "$SLEEPER" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
yes_() { pass=$((pass+1)); echo "PASS $1"; }
no_() { fail=$((fail+1)); echo "FAIL $1"; shift; printf '%s\n' "$*" | head -40 | sed 's/^/  | /'; }
chk() { if printf '%s\n' "$3" | grep -Pq -- "$2"; then yes_ "$1"; else no_ "$1" "want /$2/" "$3"; fi; }
nochk() { if printf '%s\n' "$3" | grep -Pq -- "$2"; then no_ "$1" "not wanted /$2/" "$(printf '%s\n' "$3" | grep -P -- "$2")"; else yes_ "$1"; fi; }
eq() { if [ "$2" = "$3" ]; then yes_ "$1"; else no_ "$1" "want $2" "got  $3"; fi; }

# ----- part 1: a made-up tree -----
T=$W/t; python3 "$HERE/refs.py" make "$T" || die make "cannot make the tree"
F=$T/root; P=$F/kernel/procs; O=$P/sol; A=$P/a
snap() { (cd "$T" && find . -path ./repo/.git -prune -o -printf '%p %y %l\n' | sort; find . -path ./repo/.git -prune -o -type f -print0 | sort -z | xargs -0 sha1sum); }
refs() {   # refs ARGS...: -> OUT (stdout), ERR, RC
  PATH="$T/fakebin:$PATH" "$REFS" --root "$F" --outside "crontab:$T/out:$T/repo:$T/gone" "$@" >"$W/.out" 2>"$W/.err"
  RC=$?; OUT=$(cat "$W/.out"); ERR=$(cat "$W/.err")
}
AOS_KERNEL=$O sleep 120 & SLEEPER=$!
before=$(snap)
refs "$O"
eq exit-left 1 "$RC"
chk llm-word "^llm\tyes\t$A\tagent/save.json#llm word 3\t$O\$" "$OUT"
chk llm-inside-word "^hand\tno\t$A\tagent/save.json#llm word 4\t" "$OUT"
nochk llm-other-ids 'llm word [567]' "$OUT"
chk link-fixed-place "^unknown\tno\t$F\tkernel/srv/role#\tlink to ../procs/sol: look at it\$" "$OUT"
chk link-add "^link\tno\t$F\tkernel/procs/alias#\t" "$OUT"
chk link-outside "^link\tyes\t-\t$T/out/port#\t" "$OUT"
chk hand-cwd "^hand\tno\t$F\tkernel/registry.json#a.cwd\t" "$OUT"
chk hand-env "^hand\tno\t$F\tkernel/registry.json#a.env.MY_PEER\tenv MY_PEER:" "$OUT"
chk hand-args "^hand\tno\t$F\tkernel/registry.json#a.args.1\tnames $O: exec the proc again with a new args\$" "$OUT"
chk hand-timer "^hand\tno\t$A\tagent/timer/list.json#timers.0.argv.1\t" "$OUT"
chk restart-stale "^restart\tnone\t$A\teca/slot#kernel\tstale, harmless\$" "$OUT"
chk restart-proc "^restart\tno\t-\t/proc/$SLEEPER#\tenv AOS_KERNEL; restart it\$" "$OUT"
chk via-store "^via\tnone\t$A\tagent/save.json#cwd_set\t" "$OUT"
chk content-holder "^content\tnone\t$A\t-#\t3 mention\(s\) in 2 file\(s\)" "$OUT"
chk content-history "^content\tnone\t-\t$T/repo#\t1 mention" "$OUT"
chk unknown "^unknown\tno\t$A\tagent/system.md#line 2\t" "$OUT"
nochk other-ids-not-hit "$P/b\t" "$OUT"
chk outside-var "^hand\tno\t-\t$T/out/note.sh#line 1\tnames \\\$R/kernel/procs/sol;" "$OUT"
chk outside-other-machine "note.sh#line 2\tnames /home/nobody-here/aos/run/kernel/procs/sol: another machine's spelling\?" "$OUT"
nochk outside-deeper-or-other 'note.sh#line [3456]' "$OUT"
chk source-folder "^hand\tno\t-\t$T/src/agent/llm#line 1\t" "$OUT"
chk git-tracked "^hand\tno\t-\t$T/repo/doc.md#line 1\t" "$OUT"
chk full-stop-ends-it "doc.md#line 2\tnames $O;" "$OUT"
nochk git-untracked 'untracked.md' "$OUT"
chk watch-same-kernel "^hand\tno\t-\t$T/out/policy.json#procs.sol\tit watches this proc by id" "$OUT"
nochk watch-other-kernel 'elsewhere.json' "$OUT"
nochk watch-state 'state.json' "$OUT"
chk crontab-var "^hand\tno\t-\tcrontab#line 6\t" "$OUT"
nochk crontab-comment 'crontab#line 3' "$OUT"
chk gone-noted "not there, skipped: $T/gone" "$ERR"
chk summary '^aos-refs: [0-9]+ to change by --do, [0-9]+ by hand, [0-9]+ need nothing$' "$OUT"
nochk env-value-plain SEKRIT "$OUT$ERR"
nochk also-not-given 'also.sh' "$OUT"
refs --also "$T/extra/also.sh" "$O"; chk also-file "^hand\tno\t-\t$T/extra/also.sh#line 1\tnames \\\$R/kernel/procs/sol;" "$OUT"
refs -j "$O"; chk json-summary '^\{"summary": \{"yes": 2, ' "$OUT"; nochk env-value-json SEKRIT "$OUT$ERR"
refs -j --to "$P/b" "$O"; nochk env-value-to SEKRIT "$OUT$ERR"
chk to-llm "\"new\": \"$P/b\"" "$OUT"
chk to-fixed-place "\"new\": \"if the kernel's links.json names it, edit that and run aos-link; else make the link again by hand; the new path is $P/b\"" "$OUT"
refs --only llm "$O"; eq only-llm 'aos-refs: 1 to change by --do, 0 by hand, 0 need nothing' "$(printf '%s\n' "$OUT" | tail -1)"
eq read-only "$before" "$(snap)"

# NEW is a link that leads to OLD: links are left alone
ln -s ../procs/sol "$F/kernel/srv/role2"
refs --to "$F/kernel/srv/role2" --only unknown "$O"; chk link-to-old-inner "^unknown\tnone\t.*kernel/srv/role#.*NEW leads to OLD" "$OUT"
refs --to "$F/kernel/srv/role2" --do --only link "$O"
eq link-to-old-rc 0 "$RC"
chk link-to-old-none "^link\tnone\t.*NEW leads to OLD" "$OUT"
eq link-to-old-kept ../procs/sol "$(readlink "$F/kernel/srv/role")"
eq link-to-old-outer "$O" "$(readlink "$T/out/port")"
rm "$F/kernel/srv/role2"
refs --to "$P/b" --do --only link --only unknown --allow-stopped "$O"
eq fixed-place-left-rc 1 "$RC"
eq fixed-place-left ../procs/sol "$(readlink "$F/kernel/srv/role")"
chk fixed-place-advice "^\t-> if the kernel's links.json names it, edit that and run aos-link; else make the link again by hand; the new path is $P/b\$" "$OUT"
eq outer-absolute "$P/b" "$(readlink "$T/out/port")"
chk link-changed "^changed $T/out/port: now $P/b\$" "$OUT"
eq add-link-left "$O" "$(readlink "$P/alias")"
refs --to "$O" --do --only link "$P/b"
eq outer-undo "$O" "$(readlink "$T/out/port")"
kill "$SLEEPER"; wait "$SLEEPER" 2>/dev/null; SLEEPER=

refs "$P/nothing-names-this"; eq exit-clean 0 "$RC"
refs sol; eq bad-relative 2 "$RC"; chk bad-relative-line '^aos-refs: error: OLD is not an absolute path' "$ERR"
refs --do "$O"; eq bad-do-without-to 2 "$RC"
refs --only nope "$O"; eq bad-class 2 "$RC"
refs --to "$P/absent" --do "$O"; eq bad-new-missing 2 "$RC"
before=$(snap); refs --to "$P/b" --do "$O"; eq bad-new-no-state 2 "$RC"; eq bad-new-nothing-changed "$before" "$(snap)"

. "$HERE/refs_args.sh"

# ----- part 2: a real root -----
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); P=$R/kernel/procs; S1=$P/s1; S2=$P/s2; X=$P/a
for p in s1 s2 a; do
  aos req "$R" kernel exec --name $p "$H/src/fsm-text" </dev/null >/dev/null 2>&1 || die exec-$p "kernel exec failed"
done
up() { for i in $(seq 100); do aos req "$1" state </dev/null >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
up "$S1" && up "$S2" && up "$X" || die up "procs not up"
aos req "$X" agent llm set "$H/bin/aos" req "$S1" llm call '' "it's \"quoted\"" $'two\nlines' "$S1" </dev/null >/dev/null 2>&1 || die llm-set "llm set failed"
line() { python3 "$HERE/refs.py" llm "$X"; }
for i in $(seq 50); do line | grep -q quoted && break; sleep 0.1; done
was=$(line)
real() { "$REFS" --root "$R" --outside none "$@" >"$W/.out" 2>"$W/.err"; RC=$?; OUT=$(cat "$W/.out"); ERR=$(cat "$W/.err"); }
real --to "$S2" --do "$S1"
chk do-changed "^changed $X: 2 word\(s\) of the llm line\$" "$OUT"
nochk do-no-llm-left '^llm\t' "$OUT"
eq do-words "${was//kernel\/procs\/s1/kernel\/procs\/s2}" "$(line)"
real --to "$S1" --do "$S2"
eq undo-words "$was" "$(line)"
aos req "$R" kernel kill a </dev/null >/dev/null 2>&1 || die kill-a "kernel kill failed"
real --to "$S2" --do "$S1"
eq stopped-rc 1 "$RC"
chk stopped-named "^left $X: not running: start it, then run this again" "$OUT"
chk stopped-listed "^llm\tyes\t$X\t" "$OUT"
eq stopped-words "$was" "$(line)"
aos req "$R" kernel start a </dev/null >/dev/null 2>&1; up "$X"; aos req "$R" kernel kill s2 </dev/null >/dev/null 2>&1
real --to "$S2" --do "$S1"; eq new-stopped-refused 2 "$RC"
real --to "$S2" --do --allow-stopped "$S1"; eq allow-stopped-words "${was//kernel\/procs\/s1/kernel\/procs\/s2}" "$(line)"
finish
