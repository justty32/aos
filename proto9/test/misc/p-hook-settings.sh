#!/usr/bin/env bash
# p-hook-settings.sh: a source hook's <name>.json gives that hook its time limit and argv; a wrong one is a warning, not a hook; hook add's -t and name.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init hook-settings "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; X=$R/kernel/procs/g; S=$W/src
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
cp -a "$H/src/fsm-text" "$S"
N=$S/agent/hooks/cancelled/notify; mkdir -p "$N"
printf '#!/bin/sh\nfor a; do printf "[%%s]" "$a"; done >>"%s/argv"; echo >>"%s/argv"\n' "$W" "$W" >"$N/rec"; chmod +x "$N/rec"
cp "$N/rec" "$N/odd"; cp "$N/rec" "$N/plain"
mkdir -p "$S/agent/hooks/tool/notify"      # two files no time limit can be read from: warned about, and the agent still starts
for h in big deep; do cp "$N/rec" "$S/agent/hooks/tool/notify/$h"; done
python3 -c 'print("{\"timeout\": 1" + "0" * 400 + "}")' >"$S/agent/hooks/tool/notify/big.json"
python3 -c 'print("[" * 200000)' >"$S/agent/hooks/tool/notify/deep.json"
echo '{"timeout": 7, "argv": ["one two", "$$X"]}' >"$N/rec.json"
echo '{"timeout": 0, "argv": ["a"]}' >"$N/odd.json"
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; finish; exit 1; }
aos req "$R" kernel exec --name g --cwd "$W/work" "$S" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
A() { timeout 20 aos req "$X" agent "$@" </dev/null; }
A llm set "$H/lib/llm/fake-llm" >/dev/null
rows() { "$@" | grep '^cancelled' | awk -F'\t' '{print $2 "|" $5}'; }
t not-hooks 0 $'odd|60\nplain|60\nrec|7' '' rows A hook ls -l
t argv-listed 0 1 '' eval 'A hook cancelled ls | grep -c -F "\"one two\" \$\$X"'
t of-one-event 0 3 '' eval 'A hook cancelled ls -l | grep -c "	notify	"'
t one-shot 0 $'odd|60\nplain|60\nrec|7' '' rows aos exec "$S" agent hook ls -l
S2=$W/src2; cp -a "$H/src/fsm-text" "$S2"; mkdir -p "$S2/agent/hooks/cancelled/notify"      # the big one alone
cp "$N/rec" "$S2/agent/hooks/cancelled/notify/big"; cp "$S/agent/hooks/tool/notify/big.json" "$S2/agent/hooks/cancelled/notify/"
t big-alone 0 'big|60' '' rows aos exec "$S2" agent hook ls -l
t warned 0 1 '' eval 'A status | grep -c "odd.json.*timeout.*keeps the defaults"'
t unreadable-warned 0 2 '' eval 'A status | grep -c -E "(big|deep).json.*keeps the defaults"'
A ctl pause >/dev/null
m=$(A say x); A ctl cancel "$m" >/dev/null
for i in $(seq 50); do [ "$(cat "$W/argv" 2>/dev/null | wc -l)" = 3 ] && break; sleep 0.1; done
t run-with-argv 0 1 '' grep -c -F -x '[one two][$X]' "$W/argv"
t same-as-source 1 '' '' eval 'aos req "$X" src diff | grep hook'
echo '{"timeout": 9, "argv": ["new"]}' >"$N/rec.json"
t diff-sees-it 0 'take agent hook cancelled rec' '' eval 'aos req "$X" src diff | grep hook'
aos req "$X" src merge >/dev/null
t merged 0 $'odd|60\nplain|60\nrec|9' '' rows A hook ls -l
t merged-argv 0 1 '' eval 'A hook cancelled ls | grep -c "rec	notify	.* new$"'
# hook add -t: a finite number above 0, else exit 2 and nothing added
bad_t() {
  local out rc
  out=$(A hook done add -t "$1" --name "bad$1" /bin/true); rc=$?
  [[ $rc = 2 && $out = *'-t must be a number of seconds above 0'* ]] || { printf 'exit %s: %s\n' "$rc" "$out"; return 1; }
}
for v in -1 0 nan inf 1e999; do
  t "add-t-$v-refused" 0 '' '' bad_t "$v"
  t "add-t-$v-added-nothing" 0 '' '' A hook done ls
done
# its name: no blank, "/" or unprintable character, given or from the file name; else exit 2 and nothing added
bad_name() {
  local out rc
  out=$(A hook done add "$@"); rc=$?
  [[ $rc = 2 && $out = *'bad hook name'* ]] || { printf 'exit %s: %s\n' "$rc" "$out"; return 1; }
}
i=0
for n in 'a b' a/b $'a\tb' $'a\nb' $'a\001b'; do
  i=$((i+1)); t "add-bad-name-$i" 0 '' '' bad_name --name "$n" /bin/true
done
ln -s /bin/true "$W/a b.sh"
t add-bad-file-name 0 '' '' bad_name "$W/a b.sh"
t bad-names-added-nothing 0 '' '' A hook done ls
t add-t-half 0 half '' A hook done add -t 0.5 --name half /bin/true
finish
