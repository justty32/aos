#!/bin/bash
# test-hire.sh: checks aos9-hire on a scratch aos9 root (never ~/aos9) -- new without --go (the folder, the template, the system text, the ledger, nothing started), --dry-run, the refusals, the memory kept, --go for an eca and an fsm, park, down/up, fire and hiring back, the ledger counts, aos9-switch templates on them (the running ones keep their own), the repo it names, the name rule, --dry-run's list, the real roots in notes.md/status/system, the mail lines per kind, --peer and the job's {{...}}, --block normal (system-normal.md, --sub-max, the block recorded), all without a model CLI.
# usage: proto9/install/test-hire.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/h-<time>-XXXX/ (left in place)
# It installs a home from the proto9 it is in (run it from a git archive copy). Prints PASS/FAIL per item and
# "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-hire.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-hire.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 400 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
for v in $(env | grep -o '^AOS9_[A-Za-z0-9_]*'); do unset "$v"; done
unset TMUX
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/h-$(date +%m%d-%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-hire.sh "$RUN" || exit 2
case "$(realpath -m "$A")" in "$(realpath -m "$HOME/aos9")"|"$(realpath -m "$HOME/aos9")"/*) echo "refused: the scratch root is ~/aos9"; exit 2;; esac
echo "scratch: $W"
mkdir -p "$RUN" "$W/tmux" || exit 2
export TMUX_TMPDIR=$W/tmux AOS9_REPO=$W/repo
HI=$HERE/aos9-hire
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
up() { AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$W "$A/home/bin/aos9-up"; }
down() { AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
  for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null
}
trap cleanup EXIT
snap() { find "$A" -path "$RUN/main" -prune -o -printf '%P %y %m %s %T@ %l\n' | sort; }
procs() { pgrep -f -- "$W" | sort; }
hire() { "$HI" --root "$A" "$@"; }

"$HERE/install" "$A/home-t" > "$W/install.out" 2>&1 && ln -s home-t "$A/home" || { echo "install failed: $(tail -3 "$W/install.out")"; exit 2; }
OUT=$(up 2>&1) || { echo "aos9-up failed: $OUT"; exit 2; }
AOS=$A/home/bin/aos; K=$RUN/main; X=$K/kernel/procs/eca-claude    # X: the boss (the kernel's own eca)
printf 'JOBMARK: answer every letter with its title.\nThe repo is {{REPO}}.\n' > "$W/job.txt"
HEADS='# Who you are, who you report to|# Your job|# Mail and reporting|# Your memory|# Never'
five() { [ "$(grep -E "^($HEADS)\$" "$1" | tr '\n' '|')" = "$HEADS|" ]; }

echo "# 0. the parts"
OUT=$("$HI" -h); [ $? = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1 | cut -c1-5)" = "exit:" ] && ! printf '%s\n' "$OUT" | grep -q '^import ' \
  && ok "0.1 -h -> 0, the header only (ends with the exit line)" || no "0.1 -h" "$OUT"
S=$HERE/hire/system-simple.md
[ "$(wc -c < "$S")" -le 2560 ] && [ "$(wc -c < "$HERE/hire/job-recorder.md")" -le 3072 ] && ok "0.2 hire/system-simple.md <= 2.5 KB, job-recorder.md <= 3 KB" || no "0.2 sizes" "$(wc -c "$S" "$HERE/hire/job-recorder.md")"
[ "$(wc -c < "$HERE/hire/system-normal.md")" -le 3328 ] && [ "$(wc -c < "$HERE/hire/job-dev-lead.md")" -le 3072 ] && ok "0.3 hire/system-normal.md <= 3.25 KB, job-dev-lead.md <= 3 KB" || no "0.3 sizes" "$(wc -c "$HERE/hire/system-normal.md" "$HERE/hire/job-dev-lead.md")"

echo; echo "# 1. new without --go: the folder, the template, the ledger; nothing started"
P0=$(procs)
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" 2>&1); rc=$?
F=$A/persist/main/think/rec; T=$RUN/src/think-rec; R=$K/kernel/procs/think-rec
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qxF "aos9-hire: to start it: aos req $K kernel exec --cwd $F $T" \
  && ok "1.1 new -> 0; prints the line that starts it (kernel exec --cwd <folder> <template>)" || no "1.1 new" "rc=$rc: $OUT"
[ "$(sed -n 1p "$F/notes.md" | cut -c1-10)" = "who I am: " ] && [ "$(sed -n 2p "$F/notes.md" | cut -c1-17)" = "who I report to: " ] \
  && [ "$(sed -n 3p "$F/notes.md" | cut -c1-21)" = "what I am doing now: " ] && grep -q "^More: $F/cabinet/" "$F/notes.md" && grep -q '2 KB' "$F/notes.md" \
  && [ -d "$F/cabinet" ] && [ "$(wc -l < "$F/status")" = 1 ] && grep -q "think/rec .*reports to $X" "$F/status" \
  && ok "1.2 the folder ROOT/persist/main/think/rec: notes.md (the three lines, cabinet, 2 KB), cabinet/, status (one line)" || no "1.2 folder" "$(cat "$F/notes.md" "$F/status" 2>&1)"
bad=; n=0
while IFS= read -r -d '' l; do n=$((n+1)); case "$(readlink "$l")" in "$A/home/"*) [ -e "$l" ] || bad="$bad $l";; *) bad="$bad $l";; esac; done < <(find "$T" -type l -print0)
[ -f "$T/.aosm" ] && [ -f "$T/meta.json" ] && [ -f "$T/agent/meta.json" ] && [ -f "$T/eca/meta.json" ] && [ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] \
  && [ "$(ls "$T/agent/tools" | wc -l)" = 10 ] && [ -L "$T/agent/hooks/new_mail/notify/mail_notify" ] && [ $n = 12 ] && [ -z "$bad" ] \
  && ok "1.3 the template RUN/src/think-rec: .exec, .aosm, meta.json, agent/, eca/ as in home/src/eca-claude; its 12 links absolute through ROOT/home" || no "1.3 template" "$n:$bad"
five "$T/agent/system.md" && grep -qxF 'JOBMARK: answer every letter with its title.' "$T/agent/system.md" && grep -qxF "The repo is $W/repo." "$T/agent/system.md" \
  && grep -qF "You report to $X." "$T/agent/system.md" && grep -qF "$RUN/user/" "$T/agent/system.md" && grep -qF 'Message from @aos-notify' "$T/agent/system.md" \
  && ! grep -q '{{' "$T/agent/system.md" && ok "1.4 agent/system.md: the five parts, the job's text, the boss's root, the user's mailboxes, no {{...}} left" || no "1.4 system" "$(cat "$T/agent/system.md")"
[ "$(cat "$T/notes_path")" = "$F/notes.md" ] && grep -qF "L1: $F/notes.md" "$T/agent/system.md" && ok "1.5 notes_path: the absolute path of the folder's notes.md" || no "1.5 notes_path" "$(cat "$T/notes_path")"
[ "$(cat "$T/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --model haiku" ] \
  && ok "1.6 agent/llm: eca-llm through ROOT/home, + --model haiku" || no "1.6 llm" "$(cat "$T/agent/llm")"
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["from"] == "eca-claude" and d["model"] == "haiku" and d["cwd"] == sys.argv[2] else 1)' "$T.hire" "$F" \
  && [ "$(cat "$T.from")" = "from eca-claude
notes $F/notes.md" ] && ok "1.7 beside it: <template>.from (aos9-switch mark's lines: from eca-claude, notes <notes.md>) and <template>.hire (one line of JSON)" || no "1.7 .from/.hire" "$(cat "$T.from" "$T.hire" 2>&1)"
python3 -c 'import json, sys; L = [json.loads(l) for l in open(sys.argv[1])]; d = L[0]; sys.exit(0 if len(L) == 1 and d["root"] == sys.argv[2] and d["state"] == "hired" and d["by"] == "shell" and d["kind"] == "eca" and d["model"] == "haiku" and d["dept"] == "think" and d["name"] == "rec" and d["at"] else 1)' "$A/persist/main/slots.jsonl" "$R" \
  && ok "1.8 ROOT/persist/main/slots.jsonl: one line (at, root to be, kind, model, dept, name, by shell, state hired)" || no "1.8 slots" "$(cat "$A/persist/main/slots.jsonl" 2>&1)"
[ "$(procs)" = "$P0" ] && [ "$("$AOS" req "$K" kernel ls)" = eca-claude ] && [ ! -e "$R" ] && ok "1.9 nothing started: the same processes, kernel ls only eca-claude" || no "1.9 started" "$("$AOS" req "$K" kernel ls)"
OUT=$("$AOS" exec "$T" agent system 2>&1); printf '%s\n' "$OUT" | grep -qx '# Your job' && ok "1.10 the template answers S agent system with the text (agent-src rule 3)" || no "1.10 S agent system" "$OUT"

echo; echo "# 2. --dry-run writes nothing; the refusals"
B=$(snap); P0=$(procs)
OUT=$(hire --dry-run new --kernel main --under "$K" --dept think --name dry --job "$W/job.txt" --go 2>&1); rc=$?
[ $rc = 0 ] && [ "$(snap)" = "$B" ] && [ "$(procs)" = "$P0" ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: would make the template $RUN/src/think-dry " \
  && printf '%s\n' "$OUT" | grep -q '^aos9-hire: would add to .*slots.jsonl' && printf '%s\n' "$OUT" | grep -q '^aos9-hire: would start: aos req ' \
  && ok "2.1 --dry-run new --go -> 0: says what it would do; the root unchanged, nothing started" || no "2.1 dry-run" "rc=$rc: $OUT"
r=; for args in "--dept think --name a.b" "--dept th/x --name a" "--dept think --name" "--dept think --name a --kind gpt" "--dept eca --name claude" "--dept think --name a --under $W/nope" "--dept think --name a --under rel/k" "--dept think --name a --under $X"; do
  OUT=$(hire new --kernel main --under "$K" --job "$W/job.txt" $args 2>&1); r="$r $?"
  printf '%s\n' "$OUT" | grep -q '^error: aos9-hire: ' || r="$r(no error line: $OUT)"
done
OUT=$(hire new --kernel main --under "$X" --dept think --name a --job "$W/job.txt" 2>&1)
[ "$r" = " 2 2 2 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] && printf '%s\n' "$OUT" | grep -qF "aos req $X ext add kernel" \
  && ok "2.2 refused with 2, one error line, nothing written: a.b, th/x, no name, kind gpt, eca-claude taken, --under missing, relative, an agent (says ext add kernel)" || no "2.2 refusals" "$r | $OUT"

echo; echo "# 3. again with the same names: its memory kept"
echo "my own line: keep me" >> "$F/notes.md"; echo "a matter" > "$F/cabinet/m.md"; N0=$(md5sum < "$F/notes.md")
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(md5sum < "$F/notes.md")" = "$N0" ] && [ -f "$F/cabinet/m.md" ] && printf '%s\n' "$OUT" | grep -q 'notes.md kept' \
  && printf '%s\n' "$OUT" | grep -q "template $T made again" && [ "$(wc -l < "$A/persist/main/slots.jsonl")" = 1 ] \
  && ok "3.1 new again -> 0: notes.md and cabinet/ untouched, the template made again, no second ledger line" || no "3.1 again" "rc=$rc: $OUT"

echo; echo "# 4. --go: an eca and an fsm; mail; park; down and up; fire and hire back"
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1)" = think-rec ] && waitfor '[ "$("$AOS" req "$R" state 2>/dev/null)" = running ]' 100 \
  && "$AOS" req "$K" kernel ls | grep -qx think-rec && printf '%s\n' "$OUT" | grep -qxF "aos9-hire: started think-rec: $R (cwd $F)" \
  && ok "4.1 new --go (eca) -> 0: prints think-rec and its root; running, in kernel ls" || no "4.1 go eca" "rc=$rc: $OUT"
[ "$("$AOS" req "$R" cwd 2>&1)" = "$F" ] && [ "$("$AOS" req "$R" src 2>&1)" = "$T" ] && ok "4.2 ... its cwd is the folder, its src the template" || no "4.2 cwd" "$("$AOS" req "$R" cwd 2>&1)"
OUT=$("$AOS" req "$R" agent system 2>&1)
printf '%s\n' "$OUT" > "$W/sys.txt"; five "$W/sys.txt" && grep -q JOBMARK "$W/sys.txt" && "$AOS" req "$R" agent llm | grep -q -- '--model haiku$' \
  && ok "4.3 ... agent system: the five parts and the job; agent llm ends with --model haiku" || no "4.3 system" "$OUT"
"$AOS" req "$R" agent llm set "$A/home/lib/agent-1207/fake-llm" >/dev/null 2>&1      # the fake model from here on: no CLI
OUT=$(hire new --kind fsm --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?
F2=$A/persist/main/ops/help; T2=$RUN/src/ops-help; R2=$K/kernel/procs/ops-help
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$R2" state 2>/dev/null)" = running ]' 100 && printf '%s\n' "$OUT" | grep -q '^aos9-hire: warning: ops-help has the fake model' \
  && [ "$("$AOS" req "$R2" cwd)" = "$F2" ] && [ "$("$AOS" req "$R2" agent tools ls | cut -f1 | sort | tr '\n' ' ')" = "index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file " ] \
  && [ "$(cat "$T2/meta.json")" = '{"ext": ["agent"]}' ] && [ ! -e "$T2/eca" ] && [ ! -e "$T2/agent/hooks/before_tool" ] \
  && ok "4.4 new --kind fsm --go -> 0: warns of the fake model; running, cwd its folder, the ten base tools, no kernel, no eca part" || no "4.4 go fsm" "rc=$rc: $OUT"
"$AOS" req "$R2" agent system > "$W/sys2.txt" 2>&1; five "$W/sys2.txt" && ok "4.5 ... its agent system: the five parts" || no "4.5 fsm system" "$(cat "$W/sys2.txt")"
echo "please look" | "$AOS" req "$X" agent mail send --to "$R" --status REQUEST letter-one >/dev/null 2>&1
echo "please look" | "$AOS" req "$X" agent mail send --to "$R2" --status REQUEST letter-two >/dev/null 2>&1
waitfor '"$AOS" req "$R" agent history ls 2>/dev/null | grep -q letter-one && "$AOS" req "$R2" agent history ls 2>/dev/null | grep -q letter-two' 200 \
  && ok "4.6 a letter to each came in (their new_mail hook told them; in the history)" || no "4.6 mail" "$("$AOS" req "$R" agent history ls 2>&1 | tail -2)"
waitfor '[ "$("$AOS" req "$R2" agent status | head -1)" = idle ] && [ "$("$AOS" req "$R" agent status | head -1)" = idle ]' 200
OUT=$(hire park "$R2" --timeout 60 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: $R2 answered the wrap-up: echo: Wrap up" && printf '%s\n' "$OUT" | grep -q '^aos9-hire: compacted: ' \
  && [ "$("$AOS" req "$R2" state)" = running ] && "$AOS" req "$R2" agent history ls | grep -q 'Wrap up (from your boss)' \
  && ok "4.7 park <fsm> -> 0: the wrap-up asked and answered (the fake model echoes it), agent compact run, the proc still running" || no "4.7 park fsm" "rc=$rc: $OUT"
OUT=$(hire park "$R" --timeout 60 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-hire: compact it yourself: open its screen' && [ "$("$AOS" req "$R" state)" = running ] \
  && ok "4.8 park <eca> -> 0: the wrap-up answered; says how to compact it yourself (no /compact put in); still running" || no "4.8 park eca" "rc=$rc: $OUT"
[ "$(grep -c '"state": "parked"' "$A/persist/main/slots.jsonl")" = 2 ] && ok "4.9 ... two lines state parked in the ledger" || no "4.9 parked lines" "$(cat "$A/persist/main/slots.jsonl")"
OUT=$(down 2>&1); rc=$?; OUT2=$(up 2>&1); rc2=$?
[ $rc = 0 ] && [ $rc2 = 0 ] && waitfor '[ "$("$AOS" req "$R" state 2>/dev/null)" = running ] && [ "$("$AOS" req "$R2" state 2>/dev/null)" = running ]' 200 \
  && [ "$("$AOS" req "$R" cwd)" = "$F" ] && [ "$("$AOS" req "$R2" cwd)" = "$F2" ] && grep -q 'my own line: keep me' "$F/notes.md" \
  && ok "4.10 aos9-down then aos9-up: both back by themselves, their cwd the folders, notes.md there" || no "4.10 down/up" "$rc/$rc2: $OUT | $OUT2"
echo "ops line" >> "$F2/notes.md"; N2=$(md5sum < "$F2/notes.md")
OUT=$(hire fire "$R2" --timeout 60 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: $R2 answered the wrap-up" && printf '%s\n' "$OUT" | grep -q "^aos9-hire: stopped ops-help under $K" \
  && [ "$("$AOS" req "$K" kernel ls -l | grep '^ops-help' | cut -f2)" = stopped ] && [ -d "$F2/cabinet" ] && [ -d "$T2" ] \
  && [ "$(tail -1 "$A/persist/main/slots.jsonl" | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["state"], d["root"])')" = "closed $R2" ] \
  && ok "4.11 fire <fsm> -> 0: wrap-up, kernel kill (ls -l: stopped), the folder and the template kept, a line closed" || no "4.11 fire" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$R2" state 2>/dev/null)" = running ]' 100 && [ "$(md5sum < "$F2/notes.md")" = "$N2" ] \
  && "$AOS" req "$R2" agent history ls | grep -q letter-two && [ "$(tail -1 "$A/persist/main/slots.jsonl" | python3 -c 'import json, sys; print(json.load(sys.stdin)["state"])')" = hired ] \
  && ok "4.12 new --go with the same names after fire: the same proc started again (kernel start; its history there), notes.md the same, a line hired" || no "4.12 hire back" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --go 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q 'is running under' && ok "4.13 new --go while it runs -> 2 (fire it first)" || no "4.13 running" "rc=$rc: $OUT"

echo; echo "# 5. the ledger: slots, --limit, fire of one not started"
o1=$(hire new --kernel k2 --under "$K" --dept s --name a --job "$W/job.txt" 2>&1); c1=$(hire slots --kernel k2 | head -1)
o2=$(hire new --kernel k2 --under "$K" --dept s --name b --job "$W/job.txt" --limit 1 2>&1); r2=$?; c2=$(hire slots --kernel k2 | head -1)
o3=$(hire fire "$K/kernel/procs/s-a" 2>&1); r3=$?; c3=$(hire slots --kernel k2 | head -1)
[ "$c1" = "1 open (kernel k2)" ] && [ "$c2" = "2 open (kernel k2)" ] && [ "$c3" = "1 open (kernel k2)" ] && [ $r2 = 0 ] && [ $r3 = 0 ] \
  && printf '%s\n' "$o2" | grep -q '^aos9-hire: warning: kernel k2 would have 2 open slots, over --limit 1' \
  && ok "5.1 two hired -> slots 2; the second with --limit 1 warns and is made all the same; fire one -> 1" || no "5.1 slots" "$c1 | $c2 | $c3 | $o2 | $o3"
OUT=$(hire slots); [ "$(printf '%s\n' "$OUT" | head -1)" = "3 open" ] && [ "$(printf '%s\n' "$OUT" | grep -c "	$K/kernel/procs/")" = 3 ] \
  && ok "5.2 slots with no kernel: every ledger (main 2, k2 1), one line each" || no "5.2 slots all" "$OUT"
OUT=$(hire fire "$K/kernel/procs/s-a" 2>&1); [ $? = 1 ] && ok "5.3 fire of one closed already -> 1" || no "5.3 fire twice" "$OUT"

echo; echo "# 6. aos9-switch templates copies the hired templates again (their .from); the running ones keep theirs; new remakes"
OUT=$(AOS9_ROOT=$A "$HERE/aos9-switch" templates 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: copied $T again from " && [ -n "$(ls -d "$T".old-* 2>/dev/null)" ] && ! five "$T/agent/system.md" \
  && [ "$(cat "$RUN/src/ops-help.from")" = "from alice" ] && ok "6.1 aos9-switch templates -> 0: each hired template is marked (.from) and copied again from home (generic now)" || no "6.1 switch" "rc=$rc: $OUT"
"$AOS" req "$R" agent system > "$W/sys3.txt" 2>&1; five "$W/sys3.txt" && grep -q JOBMARK "$W/sys3.txt" \
  && ok "6.2 ... the running employee keeps its own system (saved in its root)" || no "6.2 kept" "$(head -3 "$W/sys3.txt")"
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" 2>&1); rc=$?
[ $rc = 0 ] && five "$T/agent/system.md" && grep -q -- '--model haiku$' "$T/agent/llm" && printf '%s\n' "$OUT" | grep -q 'is running: only its template and folder were made again' \
  && [ "$("$AOS" req "$R" state)" = running ] && ok "6.3 new again (no --go) while it runs -> 0: the template made again (five parts, --model), nothing started or stopped" || no "6.3 remake" "rc=$rc: $OUT"

echo; echo "# 8. the repo, names, --dry-run's list, real roots, the mail lines, --peer and the job's {{...}}"
B=$(snap)
dnew() { "$@" --root "$A" --dry-run new --kernel main --under "$K" --dept think --name dry --job "$W/job.txt" 2>&1; }
G=$W/g; mkdir -p "$G/proto9/install" "$W/h2/repo/aos" "$W/h3" && cp -a "$HI" "$HERE/hire" "$G/proto9/install/" && git init -q "$G" 2>/dev/null || mkdir -p "$G/.git"
o1=$(dnew env -u AOS9_REPO HOME="$W/h3" "$G/proto9/install/aos9-hire"); r1=$?
o2=$(dnew env -u AOS9_REPO HOME="$W/h2" "$A/home/bin/aos9-hire"); r2=$?
o3=$(dnew env -u AOS9_REPO HOME="$W/h3" "$A/home/bin/aos9-hire"); r3=$?
o4=$(dnew env HOME="$W/h3" "$A/home/bin/aos9-hire" --repo "$W/given"); r4=$?
o5=$(dnew "$HI"); r5=$?
[ $r1 = 0 ] && printf '%s\n' "$o1" | grep -qxF "aos9-hire: repo: $G (the git work tree this script is in)" && ! printf '%s\n' "$o1" | grep -q '^note:' \
  && ok "8.1 no --repo, no AOS9_REPO, the script in a git work tree: that tree (one line says so, no note)" || no "8.1 repo git" "rc=$r1: $o1"
[ $r2 = 0 ] && printf '%s\n' "$o2" | grep -qxF "note: aos9-hire: repo not given, using $W/h2/repo/aos" && printf '%s\n' "$o2" | grep -qxF "aos9-hire: repo: $W/h2/repo/aos (~/repo/aos)" \
  && ok "8.2 ... from the installed home (bin/aos9-hire, no git tree) with ~/repo/aos there: it, and a note line" || no "8.2 repo home" "rc=$r2: $o2"
[ $r3 = 2 ] && printf '%s\n' "$o3" | grep -q '^error: aos9-hire: repo not given and not found .*give --repo DIR' \
  && ok "8.3 ... and no ~/repo/aos either: error, exit 2 (give --repo)" || no "8.3 no repo" "rc=$r3: $o3"
[ $r4 = 0 ] && printf '%s\n' "$o4" | grep -qxF "aos9-hire: repo: $W/given (--repo)" && [ $r5 = 0 ] && printf '%s\n' "$o5" | grep -qxF "aos9-hire: repo: $W/repo (AOS9_REPO)" \
  && ok "8.4 --repo, AOS9_REPO: used as given, the line says which" || no "8.4 repo given" "$r4: $o4 | $r5: $o5"
r=; for args in "--kernel main --dept think --name -x" "--kernel main --dept _a --name x" "--kernel -k --dept think --name x" "--kernel main --dept think --name _x" "--kernel main --dept think --name --go"; do
  OUT=$(hire new --under "$K" --job "$W/job.txt" $args 2>&1); r="$r $?"
  printf '%s\n' "$OUT" | grep -q '^error: aos9-hire: .*starting with a letter or digit' || r="$r(no error line: $OUT)"
done
OUT=$(hire park "$R" --kernel -x 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2 2" ] && ok "8.5 names starting with - or _ (--name -x, --dept _a, --kernel -k, --name _x, --name --go, park --kernel -x) -> 2, one error line" || no "8.5 names" "$r"
T3=$RUN/src/think-dry; F3=$A/persist/main/think/dry
OUT=$(hire --dry-run new --kernel main --under "$K" --dept think --name dry --job "$W/job.txt" --model haiku 2>&1); rc=$?
miss=; for l in "would make $F3/notes.md" "would make $F3/cabinet/" "would make $F3/status" "would make the template $T3 from $A/home/src/eca-claude" \
  "would write $T3/agent/system.md (" "would write $T3/notes_path: $F3/notes.md" "would write $T3/agent/llm: $A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --model haiku" \
  "would write $T3.from: from eca-claude | notes $F3/notes.md" "would write $T3.hire: {" "would add to $A/persist/main/slots.jsonl: {"; do
  printf '%s\n' "$OUT" | grep -qF "aos9-hire: $l" || miss="$miss [$l]"
done
[ $rc = 0 ] && [ -z "$miss" ] && [ "$(snap)" = "$B" ] && ok "8.6 --dry-run lists each thing it would write: notes.md, cabinet/, status, the template, system.md, notes_path, llm, .from, .hire, the ledger line; nothing written" || no "8.6 dry list" "rc=$rc missing:$miss"
grep -qxF "who I am: think/rec, a simple eca employee under kernel main; my root is $R (also in \$AOS_AGENT_SELF)" "$F/notes.md" && grep -qxF "who I report to: $X" "$F/notes.md" \
  && grep -qxF "My folder: $F" "$F/notes.md" && grep -qF "root $R), reports to $X:" "$F/status" && grep -qxF "Your root is $R (also in \$AOS_AGENT_SELF)." "$T/agent/system.md" \
  && ! grep -qE 'root is \$AOS_AGENT_SELF *$|root is \$AOS_AGENT_SELF\.' "$F/notes.md" "$F/status" "$T/agent/system.md" \
  && ok "8.7 notes.md, status, system.md: the root written as a real path ($R; \$AOS_AGENT_SELF only as 'also'), the boss and the folder too" || no "8.7 real roots" "$(head -5 "$F/notes.md"; cat "$F/status"; grep -i 'root is' "$T/agent/system.md")"
OUT=$(hire new --kind fsm --kernel k3 --under "$K" --dept m --name f --job "$W/job.txt" 2>&1); T4=$RUN/src-k3/m-f
grep -qxF 'mcp__aos__mail_show {"n": 3, "keep": true}' "$T/agent/system.md" && grep -qxF 'mcp__aos__mail_send {"re": 3, "status": "DONE", "title": "one line: what you did"}' "$T/agent/system.md" \
  && grep -qF 'mcp__aos__mail_send {"re": 3, "status": "BLOCKED"' "$T/agent/system.md" && grep -qxF 'mail_show {"n": 3, "keep": true}' "$T4/agent/system.md" \
  && grep -qxF 'mail_send {"re": 3, "status": "DONE", "title": "one line: what you did"}' "$T4/agent/system.md" && grep -qF 'mail_send {"re": 3, "status": "BLOCKED"' "$T4/agent/system.md" \
  && ! grep -q 'mcp__' "$T4/agent/system.md" && ! grep -q '^mail_s' "$T/agent/system.md" \
  && ok "8.8 the mail lines (read, DONE, BLOCKED): eca's name the tools mcp__aos__mail_..., fsm's mail_...; each text only one kind" || no "8.8 mail lines" "$OUT | $(grep mail_ "$T/agent/system.md" "$T4/agent/system.md")"
J=$HERE/hire/job-recorder.md
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec2 --job "$J" --boss "$X" --peer main/main=/p/m/main --peer alt/main=/p/a/main 2>&1); rc=$?
T5=$RUN/src-k3/think-rec2; F5=$A/persist/k3/think/rec2
[ $rc = 0 ] && grep -qxF 'main/main: /p/m/main' "$T5/agent/system.md" && grep -qxF 'alt/main: /p/a/main' "$T5/agent/system.md" \
  && grep -qxF "$W/repo/proto9/tool/quotes/quotes append < $F5/quote.json" "$T5/agent/system.md" && grep -qF "mcp__aos__mail_send {\"to\": \"$X\", \"status\": \"DONE\"" "$T5/agent/system.md" \
  && ! grep -q '{{' "$T5/agent/system.md" && ! printf '%s\n' "$OUT" | grep -q 'warning' \
  && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["peers"] == ["main/main=/p/m/main", "alt/main=/p/a/main"] and d["root"] == sys.argv[2] else 1)' "$T5.hire" "$K/kernel/procs/think-rec2" \
  && ok "8.9 job-recorder.md with two --peer: {{PEERS}} one line each, {{REPO}} {{FOLDER}} {{BOSS}} {{MAIL_SEND}} put in, no {{ left, no warning; .hire has peers and root" || no "8.9 peers" "rc=$rc: $OUT"
QS=$W/qs; mkdir -p "$QS" && cp -a "$HERE/../spec/aos-原話.md" "$HERE/../spec/aos-原話" "$QS/" 2>/dev/null
L=$(grep '^{"when"' "$T5/agent/system.md"); n0=$(find "$QS" -type f -exec md5sum {} + | sort)
OUT=$(printf '%s\n' "$L" | python3 -c 'import json, sys; d = json.loads(sys.stdin.read()); d.pop("expect"); print(json.dumps(d, ensure_ascii=False))' \
  | "$HERE/../tool/quotes/quotes" append --root "$QS" --dry-run 2>&1); rc=$?
[ -n "$L" ] && [ $rc = 0 ] && [ "$(find "$QS" -type f -exec md5sum {} + | sort)" = "$n0" ] && ok "8.10 the job's JSON example line (its expect left out) is taken by quotes append (--dry-run on a copy)" || no "8.10 json example" "rc=$rc: $L | $OUT"
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec3 --job "$J" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-hire: warning: the job file uses {{PEERS}} but no --peer was given' && grep -qxF '(none given)' "$RUN/src-k3/think-rec3/agent/system.md" \
  && ok "8.11 job uses {{PEERS}}, no --peer: a warning, it reads (none given)" || no "8.11 no peer" "rc=$rc: $OUT"
printf 'JOB2 {{FOO}} in {{REPO}}; {{ bar }}\n' > "$W/job2.txt"
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec4 --job "$W/job2.txt" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qF 'aos9-hire: warning: left as they are in the system text (unknown): {{ bar }} {{FOO}}' \
  && grep -qxF "JOB2 {{FOO}} in $W/repo; {{ bar }}" "$RUN/src-k3/think-rec4/agent/system.md" && ok "8.12 unknown {{...}} in the job: left as they are, a warning; the known ones put in" || no "8.12 unknown" "rc=$rc: $OUT"
B=$(snap); r=; for p in "x" "a=rel/p" "a b=/x" "=/x"; do OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec5 --job "$W/job.txt" --peer "$p" 2>&1); r="$r $?"; done
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec5 --job "$W/job.txt" --peer a=/x --peer a=/y 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] && ok "8.13 bad --peer (no =, a relative root, white space, no name, a name twice) -> 2, nothing written" || no "8.13 bad peer" "$r"

echo; echo "# 9. --block normal: system-normal.md, --sub-max, the block recorded; simple stays the default"
JD=$HERE/hire/job-dev-lead.md
OUT=$(hire new --kernel k4 --under "$K" --dept dev --name lead --block normal --sub-max 2 --model opus --job "$JD" --boss "$X" 2>&1); rc=$?
T6=$RUN/src-k4/dev-lead; F6=$A/persist/k4/dev/lead; R6=$K/kernel/procs/dev-lead
[ $rc = 0 ] && five "$T6/agent/system.md" && grep -qF 'a "normal" employee of the dev department under kernel k4' "$T6/agent/system.md" \
  && grep -qF 'claude -p' "$T6/agent/system.md" && ! grep -qF 'Ask your boss before you start a Claude subagent' "$T6/agent/system.md" \
  && grep -qxF 'goal: what is to be true when done' "$T6/agent/system.md" && grep -qxF "Your root is $R6 (also in \$AOS_AGENT_SELF)." "$T6/agent/system.md" \
  && grep -qF "never touch $A;" "$T6/agent/system.md" && grep -qF 'mcp__aos__mail_send {"to": "'"$X"'", "status": "REQUEST"' "$T6/agent/system.md" \
  && ! grep -q '{{' "$T6/agent/system.md" && ! printf '%s\n' "$OUT" | grep -q warning \
  && ok "9.1 new --block normal -> 0: system.md from system-normal.md (five parts, its own text, the job, the roots), every {{...}} put in, no warning" || no "9.1 normal" "rc=$rc: $OUT"
[ "$(grep -c 'at most 2 at once' "$T6/agent/system.md")" = 2 ] && ! grep -q 'at most 3' "$T6/agent/system.md" \
  && ok "9.2 --sub-max 2 put in ({{SUBMAX}}: the system part and the job, at most 2 at once)" || no "9.2 sub-max" "$(grep -n 'at most' "$T6/agent/system.md")"
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); L = [json.loads(l) for l in open(sys.argv[2])]; sys.exit(0 if d["block"] == "normal" and d["sub_max"] == 2 and L[-1]["block"] == "normal" and L[-1]["root"] == sys.argv[3] else 1)' "$T6.hire" "$A/persist/k4/slots.jsonl" "$R6" \
  && grep -qxF "who I am: dev/lead, a normal eca employee under kernel k4; my root is $R6 (also in \$AOS_AGENT_SELF)" "$F6/notes.md" \
  && ok "9.3 .hire has block normal and sub_max 2; the ledger line block normal; notes.md: a normal eca employee" || no "9.3 recorded" "$(cat "$T6.hire" "$A/persist/k4/slots.jsonl" "$F6/notes.md" 2>&1)"
OUT=$(hire new --kernel k4 --under "$K" --dept dev --name lead2 --block normal --job "$JD" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(grep -c 'at most 3 at once' "$RUN/src-k4/dev-lead2/agent/system.md")" = 2 ] \
  && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); L = [json.loads(l) for l in open(sys.argv[2])]; sys.exit(0 if d["block"] == "simple" and d["sub_max"] == 3 and L[0]["block"] == "simple" else 1)' "$T.hire" "$A/persist/main/slots.jsonl" \
  && grep -qF 'Ask your boss before you start a Claude subagent.' "$T/agent/system.md" && ! grep -qF 'claude -p' "$T/agent/system.md" \
  && ok "9.4 no --sub-max: 3; no --block: simple (system-simple.md, .hire and the ledger say simple)" || no "9.4 defaults" "rc=$rc: $OUT | $(cat "$T.hire")"
B=$(snap); r=; for args in "--block x" "--block" "--block normal --kind fsm" "--block normal --sub-max 0" "--block normal --sub-max two" "--sub-max -1" "--block normal --sub-max 6"; do
  OUT=$(hire new --kernel k4 --under "$K" --dept dev --name lead3 --job "$JD" $args 2>&1); r="$r $?"
  printf '%s\n' "$OUT" | grep -q '^error: aos9-hire: ' || r="$r(no error line: $OUT)"
done
OUT=$(hire --dry-run new --kernel k4 --under "$K" --dept dev --name lead3 --job "$JD" --block normal 2>&1); rc=$?
[ "$r" = " 2 2 2 2 2 2 2" ] && [ $rc = 0 ] && [ "$(snap)" = "$B" ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: would make the employee dev-lead3 (normal eca) " \
  && ok "9.5 --block x, --block with no value, normal with --kind fsm, --sub-max 0, two, -1, 6 -> 2, one error line, nothing written; --dry-run says normal" || no "9.5 bad block" "$r | rc=$rc: $OUT"
OUT=$(hire --dry-run new --kernel k4 --under "$K" --dept dev --name lead3 --job "$JD" --sub-max 5 2>&1); rc=$?
O2=$(hire --dry-run new --kernel k4 --under "$K" --dept dev --name lead3 --job "$JD" --block normal --sub-max 5 2>&1); rc2=$?
[ $rc = 0 ] && [ $rc2 = 0 ] && [ "$(snap)" = "$B" ] && [ "$(printf '%s\n' "$OUT" | grep -c '^note: aos9-hire: --sub-max 5 is not used by --block simple')" = 1 ] && ! printf '%s\n' "$O2" | grep -q 'not used by' \
  && ok "9.6 --sub-max 5 is the top; with --block simple one note line that it is not used, with normal none" || no "9.6 sub-max note" "rc=$rc: $OUT | rc=$rc2: $O2"
m=; for w in 'timeout parameter (at most 600000 ms)' 'without run_in_background' 'unless your boss opens your screen' 'uncommitted in the working tree' 'busy with letter' 'AOS9_*' 'each done-when check' 'After each step, write into notes.md' 'end the round with nothing running'; do
  grep -qF -- "$w" "$T6/agent/system.md" || m="$m [$w]"; done
[ -z "$m" ] && ok "9.7 the normal system and dev-lead job carry the QA's rules (Bash timeout, Agent tool, resend, busy, AOS9_*, done-when, ...)" || no "9.7 rules missing" "$m"

echo; echo "# 7. the end"
! grep -q Traceback "$R/log" "$R2/log" "$K/log" && ok "7.1 no Traceback in the logs" || no "7.1 Traceback"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "7.2 aos9-down -> 0, nothing left with the scratch folder in its command line" || no "7.2 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
