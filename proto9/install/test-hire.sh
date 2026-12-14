#!/bin/bash
# test-hire.sh: checks aos9-hire on a scratch aos9 root (never ~/aos9) -- new without --go (the folder, the template, the system text, the ledger, nothing started), --dry-run, the refusals, the memory kept, --go for an eca and an fsm, park, down/up, fire and hiring back, the ledger counts, aos9-switch templates on them (the running ones keep their own), the repo it names, the name rule, --dry-run's list, the real roots in notes.md/status/system, the mail lines per kind, --peer and the job's {{...}}, --block normal (system-normal.md, --sub-max, the block recorded), desks under RUN/<kernel>/desks with occupant.json and shared/, the old place refused and move-desk, reseat, --from/--take, --tools and --strict-mcp-config on both paths, --fresh-each, the shared and /tmp sentences, the guard of the scratch folder (--check-scratch, never ~/aos9), names (whole match, 64 at most, shared reserved) in every step, one error line for a file that cannot be written or moved, reseat whose wrap-up gets no answer and of a fired desk, a taken notes.md without the source's own lines and over 2 KB, --tools names not known, the texts read as haiku would (QA 12-12), all without a model CLI.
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
# scratch_ok DIR: the scratch folder may be anywhere but in the live aos9 (~/aos9 itself, its run, home, home-*, persist,
# mnt or any other part of it), except inside ~/aos9/scratch/ -- checked on DIR as given and with its links resolved
scratch_ok() {
  local l9 r p
  [ -n "$1" ] && l9=$(realpath -m "$HOME/aos9") && r=$(realpath -m -- "$1") || return 1
  for p in "$1" "$r"; do
    case $p in "$HOME"/aos9/scratch/?*|"$l9"/scratch/?*) case /$p/ in */../*|*/./*) ;; *) continue;; esac;; esac
    case $p in "$HOME"/aos9|"$HOME"/aos9/*|"$l9"|"$l9"/*) return 1;; esac
  done
  return 0
}
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}
if [ "${1:-}" = --check-scratch ]; then scratch_ok "${2:-}" && { echo ok; exit 0; }; echo refused; exit 2; fi   # the guard alone (makes nothing)
scratch_ok "$SCR" || { echo "refused: the scratch folder $SCR is in the live ~/aos9 (there only ~/aos9/scratch/<a folder> is fine)"; exit 2; }
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/h-$(date +%m%d-%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-hire.sh "$RUN" || exit 2
echo "scratch: $W"
mkdir -p "$RUN" "$W/tmux" || exit 2
export TMUX_TMPDIR=$W/tmux AOS9_REPO=$W/repo
HI=$HERE/aos9-hire
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
up() { mkdir -p "$A/conf" && { [ -e "$A/conf/main.env" ] || : > "$A/conf/main.env"; } && AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$W "$A/home/bin/aos9-up"; }   # main only with its env (12-14)
down() { AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
  for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null
}
trap cleanup EXIT
snap() { { find "$A" -path "$RUN/main" -prune -o -printf '%P %y %m %s %T@ %l\n'; find "$RUN/main/desks" -printf 'desks/%P %y %m %s %T@ %l\n' 2>/dev/null; } | sort; }   # RUN/main: its desks only (the running kernel's own files change)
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
[ "$(wc -c < "$S")" -le 2816 ] && [ "$(wc -c < "$HERE/hire/job-recorder.md")" -le 3072 ] && ok "0.2 hire/system-simple.md <= 2.75 KB (12-13: + the must-carry sentence and a [[usermail]] mark), job-recorder.md <= 3 KB" || no "0.2 sizes" "$(wc -c "$S" "$HERE/hire/job-recorder.md")"
[ "$(wc -c < "$HERE/hire/job-chore.md")" -lt "$(wc -c < "$HERE/hire/job-recorder.md")" ] && ok "0.2b hire/job-chore.md (the fsm chore worker, for a weak model) is shorter than job-recorder.md" || no "0.2b job-chore size" "$(wc -c "$HERE/hire/job-chore.md")"
[ "$(wc -c < "$HERE/hire/system-normal.md")" -le 3840 ] && [ "$(wc -c < "$HERE/hire/job-dev-lead.md")" -le 3072 ] && ok "0.3 hire/system-normal.md <= 3.75 KB (12-13: + the must-carry sentence and five [[key]] marks), job-dev-lead.md <= 3 KB" || no "0.3 sizes" "$(wc -c "$HERE/hire/system-normal.md" "$HERE/hire/job-dev-lead.md")"
[ "$(wc -c < "$HERE/hire/system-fsm.md")" -le 2048 ] && [ "$(wc -c < "$HERE/hire/system-fsm.md")" -lt "$(wc -c < "$S")" ] && [ "$(wc -c < "$HERE/hire/must-carry.md")" -le 1536 ] \
  && ok "0.4 hire/system-fsm.md <= 2 KB and shorter than system-simple.md; must-carry.md <= 1.5 KB" || no "0.4 sizes" "$(wc -c "$HERE/hire/system-fsm.md" "$HERE/hire/must-carry.md")"

echo; echo "# 0g. the guard of the scratch folder (--check-scratch DIR: the guard alone; on a stand-in home, never ~/aos9)"
GH=$W/fh; mkdir -p "$GH/aos9/home-x" "$GH/aos9/scratch" && ln -s home-x "$GH/aos9/home" && ln -s "$GH/aos9/run" "$W/to-run"
gs() { HOME=$GH "$HERE/test-hire.sh" --check-scratch "$1"; }
G0=$(find "$GH" "$W/to-run" | sort)
r=; for p in "$GH/aos9" "$GH/aos9/" "$GH/aos9/home" "$GH/aos9/home/t" "$GH/aos9/home-x/t" "$GH/aos9/run/t" "$GH/aos9/persist/t" "$GH/aos9/mnt" "$GH/aos9/scratch" "$GH/aos9/scratch/../run/t" "$W/to-run/t" ""; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = "$(for _ in $(seq 12); do printf ' 2refused'; done)" ] && ok "0g.1 refused (2): ~/aos9 itself (with and without /), home (a link) and in it, home-x, run, persist, mnt, scratch itself, scratch/../run, a link elsewhere into run, empty" || no "0g.1 refused" "$r"
r=; for p in "$GH/aos9/scratch/t" "$W/elsewhere" "$GH/.aos/scratch/install"; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = " 0ok 0ok 0ok" ] && ok "0g.2 ok (0): inside ~/aos9/scratch/, elsewhere, the default ~/.aos/scratch/install" || no "0g.2 ok" "$r"
OUT=$(HOME=$GH INSTALL_TEST_SCRATCH=$GH/aos9/run/x "$HERE/test-hire.sh" 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^refused: the scratch folder ' && ok "0g.3 a whole run with INSTALL_TEST_SCRATCH in run -> 2, refused before anything is made" || no "0g.3 refused run" "rc=$rc: $OUT"
[ "$(find "$GH" "$W/to-run" | sort)" = "$G0" ] && [ ! -e "$W/elsewhere" ] && ok "0g.4 ... nothing made by any of them (no run/, no scratch/t, no elsewhere)" || no "0g.4 made" "$(find "$GH" "$W/elsewhere" 2>&1)"

echo; echo "# 1. new without --go: the folder, the template, the ledger; nothing started"
P0=$(procs)
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" 2>&1); rc=$?
F=$RUN/main/desks/think/rec; T=$A/conf/main/think-rec; R=$K/kernel/procs/think-rec
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qxF "aos9-hire: to start it: aos req $K kernel exec --cwd $F $T" \
  && ok "1.1 new -> 0; prints the line that starts it (kernel exec --cwd <folder> <template>)" || no "1.1 new" "rc=$rc: $OUT"
[ "$(sed -n 1p "$F/notes.md" | cut -c1-10)" = "who I am: " ] && [ "$(sed -n 2p "$F/notes.md" | cut -c1-17)" = "who I report to: " ] \
  && [ "$(sed -n 3p "$F/notes.md" | cut -c1-21)" = "what I am doing now: " ] && grep -q "^More: $F/cabinet/" "$F/notes.md" && grep -q '2 KB' "$F/notes.md" \
  && [ -d "$F/cabinet" ] && [ "$(wc -l < "$F/status")" = 1 ] && grep -q "think/rec .*reports to $X" "$F/status" \
  && ok "1.2 the desk RUN/main/desks/think/rec: notes.md (the three lines, cabinet, 2 KB), cabinet/, status (one line)" || no "1.2 folder" "$(cat "$F/notes.md" "$F/status" 2>&1)"
bad=; n=0
while IFS= read -r -d '' l; do n=$((n+1)); case "$(readlink "$l")" in "$A/home/"*) [ -e "$l" ] || bad="$bad $l";; *) bad="$bad $l";; esac; done < <(find "$T" -type l -print0)
[ -f "$T/.aosm" ] && [ -f "$T/meta.json" ] && [ -f "$T/agent/meta.json" ] && [ -f "$T/eca/meta.json" ] && [ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] \
  && [ "$(ls "$T/agent/tools" | wc -l)" = 10 ] && [ -L "$T/agent/hooks/new_mail/notify/mail_notify" ] && [ $n = 12 ] && [ -z "$bad" ] \
  && ok "1.3 the template ROOT/conf/main/think-rec: .exec, .aosm, meta.json, agent/, eca/ as in home/src/eca-claude; its 12 links absolute through ROOT/home" || no "1.3 template" "$n:$bad"
five "$T/agent/system.md" && grep -qxF 'JOBMARK: answer every letter with its title.' "$T/agent/system.md" && grep -qxF "The repo is $W/repo." "$T/agent/system.md" \
  && grep -qF "You report to $X." "$T/agent/system.md" && grep -qF "$RUN/user/" "$T/agent/system.md" && grep -qF 'Message from @aos-notify' "$T/agent/system.md" \
  && ! grep -q '{{' "$T/agent/system.md" && ok "1.4 agent/system.md: the five parts, the job's text, the boss's root, the user's mailboxes, no {{...}} left" || no "1.4 system" "$(cat "$T/agent/system.md")"
[ "$(cat "$T/notes_path")" = "$F/notes.md" ] && grep -qF "L1: $F/notes.md" "$T/agent/system.md" && ok "1.5 notes_path: the absolute path of the folder's notes.md" || no "1.5 notes_path" "$(cat "$T/notes_path")"
[ "$(cat "$T/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write,Edit --model haiku" ] \
  && ok "1.6 agent/llm: eca-llm through ROOT/home, + --strict-mcp-config --tools Bash,Read,Write,Edit (the default) --model haiku" || no "1.6 llm" "$(cat "$T/agent/llm")"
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
[ $rc = 0 ] && [ "$(snap)" = "$B" ] && [ "$(procs)" = "$P0" ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: would make the template $A/conf/main/think-dry " \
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
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?
F2=$RUN/main/desks/ops/help; T2=$A/conf/main/ops-help; R2=$K/kernel/procs/ops-help
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$R2" state 2>/dev/null)" = running ]' 100 && printf '%s\n' "$OUT" | grep -q '^aos9-hire: warning: ops-help has the fake model' \
  && [ "$("$AOS" req "$R2" cwd)" = "$F2" ] && [ "$("$AOS" req "$R2" agent tools ls | cut -f1 | sort | tr '\n' ' ')" = "index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file " ] \
  && [ "$(cat "$T2/meta.json")" = '{"ext": ["agent"]}' ] && [ ! -e "$T2/eca" ] && [ ! -e "$T2/agent/hooks/before_tool" ] \
  && ok "4.4 new --kind fsm --llm fake --go -> 0: warns of the fake model; running, cwd its folder, the ten base tools, no kernel, no eca part" || no "4.4 go fsm" "rc=$rc: $OUT"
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
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$R2" state 2>/dev/null)" = running ]' 100 && [ "$(md5sum < "$F2/notes.md")" = "$N2" ] \
  && "$AOS" req "$R2" agent history ls | grep -q letter-two && [ "$(tail -1 "$A/persist/main/slots.jsonl" | python3 -c 'import json, sys; print(json.load(sys.stdin)["state"])')" = hired ] \
  && ok "4.12 new --go with the same names after fire: the same proc started again (kernel start; its history there), notes.md the same, a line hired" || no "4.12 hire back" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --go 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q 'is running under' && ok "4.13 new --go while it runs -> 2 (fire it first)" || no "4.13 running" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -F 'is running: ' | grep -qF "no screen and works one round at a time: aos req $R2 agent system set ... takes effect from its next round" && ! printf '%s\n' "$OUT" | grep -qF 'does NOT change' \
  && ok "4.14 new (no --go) while an fsm runs: the line says system set takes effect from its next round (no screen)" || no "4.14 running fsm line" "rc=$rc: $OUT"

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

echo; echo "# 6. aos9-switch templates makes the hired templates again (aos9-hire remake from .hire); the running ones keep theirs; new remakes"
OUT=$(AOS9_ROOT=$A "$HERE/aos9-switch" templates 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $T again from $T.hire .*: the same as before$" && [ ! -e "$T.old-last" ] && five "$T/agent/system.md" \
  && grep -q JOBMARK "$T/agent/system.md" && grep -q -- '--tools Bash,Read,Write,Edit --model haiku$' "$T/agent/llm" && ! printf '%s\n' "$OUT" | grep -q "copied $T again" \
  && [ "$(cat "$A/conf/main/ops-help.from")" = "from alice" ] && five "$A/conf/main/ops-help/agent/system.md" \
  && ok "6.1 aos9-switch templates -> 0: each hired template (.hire) made again by aos9-hire remake: the five parts, the job, --model kept (not generic); the same as before, so no old copy" || no "6.1 switch" "rc=$rc: $OUT"
"$AOS" req "$R" agent system > "$W/sys3.txt" 2>&1; five "$W/sys3.txt" && grep -q JOBMARK "$W/sys3.txt" \
  && ok "6.2 ... the running employee keeps its own system (saved in its root)" || no "6.2 kept" "$(head -3 "$W/sys3.txt")"
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" 2>&1); rc=$?
[ $rc = 0 ] && five "$T/agent/system.md" && grep -q -- '--model haiku$' "$T/agent/llm" && printf '%s\n' "$OUT" | grep -q 'is running: only its template and desk were made again' \
  && [ "$("$AOS" req "$R" state)" = running ] && ok "6.3 new again (no --go) while it runs -> 0: the template made again (five parts, --model), nothing started or stopped" || no "6.3 remake" "rc=$rc: $OUT"
# an eca with a screen resumes the same conversation: system set does not reach it, reseat does (12-13 measured)
printf '%s\n' "$OUT" | grep -F 'is running: ' | grep -qF 'does NOT change it' && printf '%s\n' "$OUT" | grep -F 'is running: ' | grep -qF 'aos9-hire reseat main think/rec' \
  && ! printf '%s\n' "$OUT" | grep -F 'is running: ' | grep -qF 'change them with aos req' \
  && ok "6.3b the running eca with a screen: the line says agent system set does NOT change it and names aos9-hire reseat main think/rec (a new conversation; desk and notes stay)" || no "6.3b running line" "$OUT"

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
T3=$A/conf/main/think-dry; F3=$RUN/main/desks/think/dry
OUT=$(hire --dry-run new --kernel main --under "$K" --dept think --name dry --job "$W/job.txt" --model haiku 2>&1); rc=$?
miss=; for l in "would make $F3/notes.md" "would make $F3/cabinet/" "would make $F3/status" "would make the template $T3 from $A/home/src/eca-claude" \
  "would write $T3/agent/system.md (" "would write $T3/notes_path: $F3/notes.md" "would write $T3/agent/llm: $A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write,Edit --model haiku" \
  "would write $T3.from: from eca-claude | notes $F3/notes.md" "would write $T3.hire: {" "would add to $A/persist/main/slots.jsonl: {"; do
  printf '%s\n' "$OUT" | grep -qF "aos9-hire: $l" || miss="$miss [$l]"
done
[ $rc = 0 ] && [ -z "$miss" ] && [ "$(snap)" = "$B" ] && ok "8.6 --dry-run lists each thing it would write: notes.md, cabinet/, status, the template, system.md, notes_path, llm, .from, .hire, the ledger line; nothing written" || no "8.6 dry list" "rc=$rc missing:$miss"
grep -qxF "who I am: think/rec, a simple eca employee under kernel main; my root is $R (also in \$AOS_AGENT_SELF)" "$F/notes.md" && grep -qxF "who I report to: $X" "$F/notes.md" \
  && grep -qxF "My desk: $F" "$F/notes.md" && grep -qF "root $R), reports to $X:" "$F/status" && grep -qxF "Your root is $R (also in \$AOS_AGENT_SELF)." "$T/agent/system.md" \
  && ! grep -qE 'root is \$AOS_AGENT_SELF *$|root is \$AOS_AGENT_SELF\.' "$F/notes.md" "$F/status" "$T/agent/system.md" \
  && ok "8.7 notes.md, status, system.md: the root written as a real path ($R; \$AOS_AGENT_SELF only as 'also'), the boss and the folder too" || no "8.7 real roots" "$(head -5 "$F/notes.md"; cat "$F/status"; grep -i 'root is' "$T/agent/system.md")"
OUT=$(hire new --kind fsm --llm fake --kernel k3 --under "$K" --dept m --name f --job "$W/job.txt" 2>&1); T4=$A/conf/k3/m-f
grep -qxF 'mcp__aos__mail_show {"n": 3, "keep": true}' "$T/agent/system.md" && grep -qxF 'mcp__aos__mail_send {"re": 3, "status": "DONE", "title": "one line: what you did"}' "$T/agent/system.md" \
  && grep -qF 'mcp__aos__mail_send {"re": 3, "status": "BLOCKED"' "$T/agent/system.md" && grep -qxF 'mail_show {"n": 3, "keep": true}' "$T4/agent/system.md" \
  && grep -qxF 'mail_send {"re": 3, "status": "DONE", "title": "one line: what you did"}' "$T4/agent/system.md" && grep -qF 'mail_send {"re": 3, "status": "BLOCKED"' "$T4/agent/system.md" \
  && ! grep -q 'mcp__' "$T4/agent/system.md" && ! grep -q '^mail_s' "$T/agent/system.md" \
  && ok "8.8 the mail lines (read, DONE, BLOCKED): eca's name the tools mcp__aos__mail_..., fsm's mail_...; each text only one kind" || no "8.8 mail lines" "$OUT | $(grep mail_ "$T/agent/system.md" "$T4/agent/system.md")"
J=$HERE/hire/job-recorder.md
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec2 --job "$J" --boss "$X" --peer main/main=/p/m/main --peer alt/main=/p/a/main 2>&1); rc=$?
T5=$A/conf/k3/think-rec2; F5=$RUN/k3/desks/think/rec2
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
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-hire: warning: the job file uses {{PEERS}} but no --peer was given' && grep -qxF '(none given)' "$A/conf/k3/think-rec3/agent/system.md" \
  && ok "8.11 job uses {{PEERS}}, no --peer: a warning, it reads (none given)" || no "8.11 no peer" "rc=$rc: $OUT"
printf 'JOB2 {{FOO}} in {{REPO}}; {{ bar }}\n' > "$W/job2.txt"
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec4 --job "$W/job2.txt" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qF 'aos9-hire: warning: left as they are in the system text (unknown): {{ bar }} {{FOO}}' \
  && grep -qxF "JOB2 {{FOO}} in $W/repo; {{ bar }}" "$A/conf/k3/think-rec4/agent/system.md" && ok "8.12 unknown {{...}} in the job: left as they are, a warning; the known ones put in" || no "8.12 unknown" "rc=$rc: $OUT"
B=$(snap); r=; for p in "x" "a=rel/p" "a b=/x" "=/x"; do OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec5 --job "$W/job.txt" --peer "$p" 2>&1); r="$r $?"; done
OUT=$(hire new --kernel k3 --under "$K" --dept think --name rec5 --job "$W/job.txt" --peer a=/x --peer a=/y 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] && ok "8.13 bad --peer (no =, a relative root, white space, no name, a name twice) -> 2, nothing written" || no "8.13 bad peer" "$r"

echo; echo "# 9. --block normal: system-normal.md, --sub-max, the block recorded; simple stays the default"
JD=$HERE/hire/job-dev-lead.md
OUT=$(hire new --kernel k4 --under "$K" --dept dev --name lead --block normal --sub-max 2 --model opus --job "$JD" --boss "$X" 2>&1); rc=$?
T6=$A/conf/k4/dev-lead; F6=$RUN/k4/desks/dev/lead; R6=$K/kernel/procs/dev-lead
[ $rc = 0 ] && five "$T6/agent/system.md" && grep -qF 'a "normal" employee of the dev department under kernel k4' "$T6/agent/system.md" \
  && grep -qF 'claude -p' "$T6/agent/system.md" && ! grep -qF 'Ask your boss before you start a Claude subagent' "$T6/agent/system.md" \
  && grep -qxF 'goal: what is to be true when done' "$T6/agent/system.md" && grep -qxF "Your root is $R6 (also in \$AOS_AGENT_SELF)." "$T6/agent/system.md" \
  && grep -qF "tests only under $A/scratch/, nothing else in $A;" "$T6/agent/system.md" && grep -qF 'mcp__aos__mail_send {"to": "'"$X"'", "status": "REQUEST"' "$T6/agent/system.md" \
  && ! grep -q '{{' "$T6/agent/system.md" && ! printf '%s\n' "$OUT" | grep -q warning \
  && ok "9.1 new --block normal -> 0: system.md from system-normal.md (five parts, its own text, the job, the roots), every {{...}} put in, no warning" || no "9.1 normal" "rc=$rc: $OUT"
[ "$(grep -c 'at most 2 at once' "$T6/agent/system.md")" = 2 ] && ! grep -q 'at most 3' "$T6/agent/system.md" \
  && ok "9.2 --sub-max 2 put in ({{SUBMAX}}: the system part and the job, at most 2 at once)" || no "9.2 sub-max" "$(grep -n 'at most' "$T6/agent/system.md")"
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); L = [json.loads(l) for l in open(sys.argv[2])]; sys.exit(0 if d["block"] == "normal" and d["sub_max"] == 2 and L[-1]["block"] == "normal" and L[-1]["root"] == sys.argv[3] else 1)' "$T6.hire" "$A/persist/k4/slots.jsonl" "$R6" \
  && grep -qxF "who I am: dev/lead, a normal eca employee under kernel k4; my root is $R6 (also in \$AOS_AGENT_SELF)" "$F6/notes.md" \
  && ok "9.3 .hire has block normal and sub_max 2; the ledger line block normal; notes.md: a normal eca employee" || no "9.3 recorded" "$(cat "$T6.hire" "$A/persist/k4/slots.jsonl" "$F6/notes.md" 2>&1)"
OUT=$(hire new --kernel k4 --under "$K" --dept dev --name lead2 --block normal --job "$JD" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(grep -c 'at most 3 at once' "$A/conf/k4/dev-lead2/agent/system.md")" = 2 ] \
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

echo; echo "# 10. desks (RUN/<kernel>/desks), occupant.json, move-desk, reseat, --from/--take, --tools, --fresh-each, the texts"
OC() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1] + "/occupant.json")); sys.exit(0 if eval(sys.argv[2]) else print(d) or 1)' "$@"; }
[ -d "$RUN/main/desks/think/shared" ] && [ -d "$RUN/main/desks/ops/shared" ] && [ ! -e "$A/persist/main/think" ] \
  && OC "$F" 'd["root"] == sys.argv[3] and d["kind"] == "eca" and d["model"] == "haiku" and d["state"] == "seated" and d["since"].endswith("Z")' "$R" \
  && OC "$F2" 'd["root"] == sys.argv[3] and d["state"] == "seated"' "$R2" \
  && ok "10.1 A: desks under RUN/main/desks/<dept>/<name>, shared/ beside them, nothing in persist; occupant.json {root, kind, model, since, state seated} after --go (ops-help seated again after fire and hire back)" || no "10.1 desks" "$(cat "$F/occupant.json" "$F2/occupant.json" 2>&1)"
# the old place: a desk at ROOT/persist/main/old/one, its proc started with that cwd (as before this change)
OUT=$(hire new --kernel main --under "$K" --dept old --name one --model haiku --job "$W/job.txt" --boss "$X" 2>&1)
FO=$A/persist/main/old/one; FN=$RUN/main/desks/old/one; TO=$A/conf/main/old-one; RO=$K/kernel/procs/old-one
mkdir -p "$A/persist/main/old" && mv "$FN" "$FO" && "$AOS" req "$K" kernel exec --cwd "$FO" "$TO" > /dev/null 2>&1
waitfor '[ "$("$AOS" req "$RO" state 2>/dev/null)" = running ]' 100; "$AOS" req "$RO" agent llm set "$A/home/lib/agent-1207/fake-llm" > /dev/null 2>&1
B=$(snap); r=
OUT=$(hire new --kernel main --under "$K" --dept old --name one --job "$W/job.txt" 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -qF "move it first: aos9-hire move-desk main old/one" || r="$r(new: $OUT)"
OUT=$(hire fire "$RO" 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -qF "still at the old place $FO" || r="$r(fire: $OUT)"
OUT=$(hire reseat main old/one 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -qF "move-desk main old/one" || r="$r(reseat: $OUT)"
[ "$r" = " 2 2 2" ] && [ "$(snap)" = "$B" ] && [ "$("$AOS" req "$RO" state)" = running ] \
  && ok "10.2 A: a desk at the old place (persist) and none at the new: new, fire, reseat -> 2, each says aos9-hire move-desk main old/one; nothing written, it still runs" || no "10.2 old place" "$r"
OUT=$(hire move-desk main old/one 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -qF "aos9-hire park $RO" && printf '%s\n' "$OUT" | grep -qF "kernel kill old-one" && [ -d "$FO" ] && [ ! -L "$FO" ] \
  && ok "10.3 A: move-desk while it runs -> 2 (park it, then kernel kill: fire refuses for an old desk); not moved" || no "10.3 move running" "rc=$rc: $OUT"
echo "old one's own line" >> "$FO/notes.md"; "$AOS" req "$K" kernel kill old-one > /dev/null 2>&1
OUT=$(hire move-desk main old/one 2>&1); rc=$?
[ $rc = 0 ] && [ -L "$FO" ] && [ "$(readlink "$FO")" = "$FN" ] && grep -q "old one's own line" "$FN/notes.md" && [ -d "$RUN/main/desks/old/shared" ] \
  && OC "$FN" 'd["root"] == sys.argv[3] and d["state"] == "seated" and d["model"] == "haiku"' "$RO" && [ "$(cat "$TO/notes_path")" = "$FN/notes.md" ] \
  && printf '%s\n' "$OUT" | grep -qF "the kernel's list still has old-one's cwd as $FO" && printf '%s\n' "$OUT" | grep -qF "aos9-hire reseat main old/one" \
  && ok "10.4 A: move-desk when stopped -> 0: moved, a link at the old place, occupant.json, shared/, the template made again (notes_path new); says the kernel's cwd is the old path and reseat is next" || no "10.4 move" "rc=$rc: $OUT"
OUT=$(hire move-desk main old/one 2>&1); [ $? = 2 ] && ok "10.4b move-desk again -> 2 (a link: moved already)" || no "10.4b again" "$OUT"
"$AOS" req "$K" kernel start old-one > /dev/null 2>&1; waitfor '[ "$("$AOS" req "$RO" state 2>/dev/null)" = running ]' 100
[ "$("$AOS" req "$RO" cwd)" = "$FN" ] && ok "10.5 A: kernel start after the move works (the old cwd is a link) and its cwd is the new desk" || no "10.5 start" "$("$AOS" req "$RO" cwd 2>&1)"
mkdir -p "$RO/eca" && echo '{"cli": "claude", "session": "old-conv"}' > "$RO/eca/session.json"
echo hello | "$AOS" req "$X" agent mail send --to "$RO" --status REQUEST letter-old >/dev/null 2>&1
waitfor '"$AOS" req "$RO" agent history ls 2>/dev/null | grep -q letter-old' 200; waitfor '[ "$("$AOS" req "$RO" agent status | head -1)" = idle ]' 200
OUT=$(hire reseat main old/one --timeout 60 2>&1); rc=$?
H=$("$AOS" req "$RO" agent history ls 2>&1)
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: 1 $RO answered the wrap-up" && printf '%s\n' "$OUT" | grep -q '^aos9-hire: 2 stopped old-one' \
  && [ ! -e "$RO/eca/session.json" ] && ! printf '%s\n' "$H" | grep -q 'Wrap up' && [ "$(printf '%s\n' "$H" | grep -c '	user	You are the new occupant of this desk: read notes.md and cabinet/ first.$')" = 1 ] \
  && "$AOS" req "$RO" agent mail ls 2>/dev/null | grep -q letter-old && [ "$("$AOS" req "$RO" cwd)" = "$FN" ] && "$AOS" req "$RO" agent system | grep -qF "Your cwd is your desk, $FN;" \
  && [ "$(tail -1 "$A/persist/main/slots.jsonl" | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["state"], d["root"])')" = "reseated $RO" ] && OC "$FN" 'd["state"] == "seated"' \
  && printf '%s\n' "$OUT" | grep -qF "aos9-hire: 6 said (queued): You are the new occupant of this desk: read notes.md and cabinet/ first. -- letters it had not read before the stop came in at its start, so its first round may be on those; this sentence comes after them" \
  && ok "10.6 B: reseat -> 0: wrap-up, stopped, session.json gone, started, history empty but the first sentence (the mailbox kept), cwd the desk, system from the template, a ledger line reseated; step 6 says unread letters come before the first sentence" || no "10.6 reseat" "rc=$rc: $OUT | $H"
OUT=$(hire reseat main old/one --model sonnet --no-notes 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'wrap-up' && "$AOS" req "$RO" agent llm | grep -q 'fake-llm --model sonnet$' && grep -q -- '--model sonnet$' "$TO/agent/llm" \
  && python3 -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1]))["model"] == "sonnet" else 1)' "$TO.hire" && OC "$FN" 'd["model"] == "sonnet"' \
  && ok "10.7 B: reseat --model sonnet --no-notes: no wrap-up; agent llm set on it (--model sonnet), the template's agent/llm and .hire too, occupant.json model sonnet" || no "10.7 reseat model" "rc=$rc: $OUT"
"$AOS" req "$RO" agent llm set "$A/home/lib/agent-1207/fake-llm" --fail > /dev/null 2>&1; B=$(snap)
OUT=$(hire reseat main old/one --timeout 20 2>&1); rc=$?
[ $rc = 1 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^error: aos9-hire: reseat stopped at step 1: ')" = 1 ] \
  && printf '%s\n' "$OUT" | grep -qE "the wrap-up is in its history \(message m[0-9]+\) and it may still answer it\).*Done: nothing\. To finish: it was not stopped and keeps its conversation; reseat again later, or with --no-notes" \
  && ! printf '%s\n' "$OUT" | grep -qE 'nothing changed|\(m[0-9]+\)' && [ "$("$AOS" req "$RO" state)" = running ] && [ "$(snap)" = "$B" ] \
  && ok "10.7b B: reseat whose wrap-up gets no answer (the model fails) -> 1: says the wrap-up is in its history (message mN) and it may answer it, not 'nothing changed'; it still runs, nothing written" || no "10.7b wrap-up unanswered" "rc=$rc: $OUT"
"$AOS" req "$RO" agent llm set "$A/home/lib/agent-1207/fake-llm" --model sonnet > /dev/null 2>&1
OUT=$(hire fire "$RO" --no-notes 2>&1); rc=$?
[ $rc = 0 ] && OC "$FN" 'd["state"] == "left" and d["left"].endswith("Z") and d["model"] == "sonnet"' && [ -f "$FN/notes.md" ] \
  && ok "10.8 A: fire -> occupant.json state left (the desk kept)" || no "10.8 fire left" "rc=$rc: $OUT"
B=$(snap); OUT=$(hire reseat main old/one --no-notes 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -qF "error: aos9-hire: old/one was fired (occupant.json: left, ledger: closed): reseat does not bring it back. Hire it back first: aos9-hire new --kernel main --dept old --name one ... --go" \
  && [ "$(snap)" = "$B" ] && [ "$("$AOS" req "$RO" state 2>/dev/null)" != running ] \
  && ok "10.8b B: reseat of a fired desk -> 2 (hire it back with new ... --go first); not started, nothing written" || no "10.8b reseat fired" "rc=$rc: $OUT"
OUT=$(hire new --kernel main --under "$K" --dept old --name two --job "$W/job.txt" 2>&1); OUT=$(hire reseat main old/two 2>&1); rc=$?; O2=$(hire reseat main nope/x 2>&1); rc2=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q 'is not there: nobody to reseat' && [ $rc2 = 2 ] && printf '%s\n' "$O2" | grep -q 'no desk ' \
  && ok "10.9 B: reseat of a desk never started, of no desk -> 2, said why" || no "10.9 reseat refused" "$OUT"
# C: --from --take
md5d() { find "$1" -type f -exec md5sum {} + | sort; }
echo "second matter" > "$F/cabinet/two.md"; S0=$(md5d "$F")
OUT=$(hire new --kernel main --under "$K" --dept think --name heir --job "$W/job.txt" --from think/rec --take cabinet/m.md,cabinet/two.md 2>&1); rc=$?
FH=$RUN/main/desks/think/heir
[ $rc = 0 ] && cmp -s "$F/cabinet/m.md" "$FH/cabinet/m.md" && cmp -s "$F/cabinet/two.md" "$FH/cabinet/two.md" && grep -qxF 'inherited from think/rec: cabinet/m.md, cabinet/two.md' "$FH/notes.md" \
  && grep -q '^who I am: think/heir' "$FH/notes.md" && [ "$(md5d "$F")" = "$S0" ] \
  && ok "10.10 C: --from think/rec --take two cabinet files: copied, notes.md says inherited from ..., the source desk unchanged" || no "10.10 take" "rc=$rc: $OUT"
ln -s /etc/hostname "$F/cabinet/link.md"; B=$(snap); r=
for tk in "../rec/notes.md" "/etc/passwd" "cabinet/../status" "status" "cabinet/link.md" "cabinet/none.md"; do
  OUT=$(hire new --kernel main --under "$K" --dept think --name heir2 --job "$W/job.txt" --from think/rec --take "$tk" 2>&1); r="$r $?"
done
OUT=$(hire new --kernel main --under "$K" --dept think --name heir2 --job "$W/job.txt" --from think/nobody --take all 2>&1); r="$r $?"
OUT=$(hire new --kernel main --under "$K" --dept think --name heir2 --job "$W/job.txt" --take all 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] && ok "10.11 C: --take with .., absolute, a path that leaves cabinet, status, a link, no such file; --from no desk; --take without --from -> 2, nothing written" || no "10.11 take refused" "$r"
rm "$F/cabinet/link.md"
echo "heir's own" > "$FH/cabinet/own.md"; H0=$(md5d "$FH")
OUT=$(hire new --kernel main --under "$K" --dept think --name heir --job "$W/job.txt" --from think/rec --take cabinet/m.md 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -qF "already in $FH: cabinet/m.md; nothing copied" && [ "$(md5d "$FH")" = "$H0" ] \
  && ok "10.12 C: a file there already -> 2, nothing copied" || no "10.12 conflict" "rc=$rc: $OUT"
OUT=$(hire new --kernel main --under "$K" --dept think --name heir3 --job "$W/job.txt" --from think/rec --take all 2>&1); rc=$?
F7=$RUN/main/desks/think/heir3
[ $rc = 0 ] && grep -qxF 'inherited from think/rec: notes.md, cabinet/m.md, cabinet/two.md' "$F7/notes.md" && grep -q '^who I am: think/heir3' "$F7/notes.md" \
  && grep -q '^--- notes.md of think/rec, as it was when inherited ---$' "$F7/notes.md" && grep -q 'my own line: keep me' "$F7/notes.md" && [ -f "$F7/cabinet/two.md" ] \
  && [ "$(grep -c '^who I am: ' "$F7/notes.md")" = 1 ] && [ "$(grep -c '^My desk: ' "$F7/notes.md")" = 1 ] && grep -qxF "My desk: $F7" "$F7/notes.md" && grep -q '^who I report to: ' "$F/notes.md" \
  && ! printf '%s\n' "$OUT" | grep -q 'over 2 KB' \
  && ok "10.13 C: --take all: notes.md (below the new desk's own lines, without the source's who I am and My desk lines) and every cabinet file; no 2 KB note" || no "10.13 all" "rc=$rc: $OUT"
OUT=$(hire new --kernel main --under "$K" --dept think --name big --job "$W/job.txt" 2>&1); head -c 2100 /dev/zero | tr '\0' 'b' >> "$RUN/main/desks/think/big/notes.md"
OUT=$(hire new --kernel main --under "$K" --dept think --name heir4 --job "$W/job.txt" --from think/big --take notes.md 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qE "^note: aos9-hire: $RUN/main/desks/think/heir4/notes.md is [0-9]+ bytes now, over 2 KB: " \
  && ok "10.13b C: a taken notes.md that makes it over 2 KB -> 0 and one note line" || no "10.13b 2 KB note" "rc=$rc: $OUT"
# D: --tools, --strict-mcp-config; both paths (no screen, the screen) take them
OUT=$(hire new --kernel k5 --under "$K" --dept think --name rec5 --model haiku --tools Bash,Read,Write --job "$HERE/hire/job-recorder.md" 2>&1); rc=$?
T8=$A/conf/k5/think-rec5
[ $rc = 0 ] && [ "$(cat "$T8/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write --model haiku" ] \
  && grep -q -- '--strict-mcp-config --tools Bash,Read,Write,Edit,Glob,Grep,Agent --model opus$' "$T6/agent/llm" \
  && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["tools"] == "Bash,Read,Write" and d["fresh_each"] is False and d["llm_given"] is False else 1)' "$T8.hire" \
  && ok "10.14 D: --tools Bash,Read,Write -> --strict-mcp-config --tools Bash,Read,Write before --model; --block normal's default has Agent; .hire has tools" || no "10.14 tools" "rc=$rc: $(cat "$T8/agent/llm")"
PR=$W/procroot; mkdir -p "$PR"
OUT=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecalib as E
llm = open(sys.argv[2]).read().split()
cli, flags = E.split_llm(llm)
t = E.turn_argv(cli, flags, sys.argv[3], "", "sys")[0]; s = E.screen_argv(cli, flags, sys.argv[3], "", "sys")[0]
for a in (t, s):
    i = a.index("--tools"); assert a[i + 1] == "Bash,Read,Write" and "--strict-mcp-config" in a and "--mcp-config" in a, a
print("ok")' "$A/home/lib/agent-1207" "$T8/agent/llm" "$PR" 2>&1)
[ "$OUT" = ok ] && ok "10.15 D: the llm path (claude -p) and the screen's command line both carry --strict-mcp-config, --tools Bash,Read,Write and aos's --mcp-config" || no "10.15 both paths" "$OUT"
B=$(snap); r=
for args in "--kind fsm --llm fake --tools Bash" "--tools Bash --llm /bin/true" "--tools 'Bash Read'" "--tools ,x" "--kind fsm --llm fake --fresh-each" "--fresh-each --llm /bin/true"; do
  OUT=$(eval hire new --kernel k5 --under "$K" --dept think --name bad --job "$W/job.txt" $args 2>&1); r="$r $?"
done
[ "$r" = " 2 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] && ok "10.16 D/E: --tools with fsm, --tools or --fresh-each with --llm or --llm fake, a bad list -> 2, nothing written" || no "10.16 refused" "$r"
# 12-13 (line main-fsm-1213): an fsm needs its model; --model M -> llm/litellm --model M; --fresh-each -> litellm --fresh
B=$(snap); OUT=$(hire new --kind fsm --kernel k8 --under "$K" --dept ff --name nomodel --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 2 ] && [ "$(snap)" = "$B" ] && [ "$(printf '%s\n' "$OUT" | grep -c .)" = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-hire: --kind fsm needs its model: --model M (e.g. --model chatgpt-gpt-luna: .*llm/litellm --model M.*--llm LINE.*--llm fake' \
  && ok "10.16m --kind fsm with no --model and no --llm -> 2, one error line saying how to give one (--model, --llm, --llm fake), nothing written" || no "10.16m no model" "rc=$rc: $OUT"
r=; for args in "--llm fake" "--kind fsm --llm fake --model gpt-x"; do OUT=$(eval hire new --kernel k8 --under "$K" --dept ff --name bad --job "$W/job.txt" $args 2>&1); r="$r $?"; done
[ "$r" = " 2 2" ] && [ "$(snap)" = "$B" ] && ok "10.16m --llm fake for an eca, --llm fake with --model -> 2, nothing written" || no "10.16m fake refused" "$r"
OUT=$(hire --dry-run new --kind fsm --kernel k8 --under "$K" --dept ff --name luna --model chatgpt-gpt-luna --fresh-each --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(snap)" = "$B" ] && printf '%s\n' "$OUT" | grep -qxF "aos9-hire: would write $A/conf/k8/ff-luna/agent/llm: $A/home/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna --fresh" \
  && ok "10.16n --dry-run fsm --model chatgpt-gpt-luna --fresh-each: would write agent/llm litellm --model ... --fresh; nothing written" || no "10.16n dry fsm" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --kernel k8 --under "$K" --dept ff --name luna --model chatgpt-gpt-luna --fresh-each --job "$W/job.txt" 2>&1); rc=$?; T9=$A/conf/k8/ff-luna
OUT2=$(hire new --kind fsm --kernel k8 --under "$K" --dept ff --name luna2 --model chatgpt-gpt-luna --job "$W/job.txt" 2>&1); rc2=$?; T10=$A/conf/k8/ff-luna2
[ $rc = 0 ] && [ $rc2 = 0 ] && [ "$(cat "$T9/agent/llm")" = "$A/home/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna --fresh" ] \
  && [ "$(cat "$T10/agent/llm")" = "$A/home/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna" ] && [ -x "$(cut -d' ' -f1 "$T9/agent/llm")" ] \
  && grep -qxF 'You do not remember earlier letters: notes.md is your only memory. Read it first, write it last.' "$T9/agent/system.md" && ! grep -q 'You do not remember' "$T10/agent/system.md" \
  && ! printf '%s\n' "$OUT$OUT2" | grep -q 'fake model' \
  && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["kind"] == "fsm" and d["model"] == "chatgpt-gpt-luna" and d["fresh_each"] is True and d["llm_given"] is False and d["llm"].endswith("--fresh") else 1)' "$T9.hire" \
  && ok "10.16p fsm --model chatgpt-gpt-luna [--fresh-each] -> 0: agent/llm ROOT/home/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna [--fresh] (there and runnable), the fresh sentence only with it, no fake-model warning, .hire says so" || no "10.16p fsm model" "rc=$rc/$rc2: $OUT | $(cat "$T9/agent/llm" "$T10/agent/llm" 2>&1)"
OUT=$(hire remake "$T9" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(cat "$T9/agent/llm")" = "$A/home/lib/agent-1207/llm/litellm --model chatgpt-gpt-luna --fresh" ] && grep -q 'You do not remember' "$T9/agent/system.md" \
  && ok "10.16q remake of that fsm template: the same litellm line and the fresh sentence" || no "10.16q remake fsm" "rc=$rc: $OUT"
OUT=$(hire new --kind fsm --kernel k8 --under "$K" --dept ff --name chore --model chatgpt-gpt-luna --fresh-each --job "$HERE/hire/job-chore.md" 2>&1); rc=$?; T11=$A/conf/k8/ff-chore
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'warning' && grep -qxF '1. Read the letter: mail_show {"n": <its number>, "keep": true}.' "$T11/agent/system.md" \
  && grep -qF "write_file writes only inside your desk ($RUN/k8/desks/ff/chore)" "$T11/agent/system.md" && grep -qxF '7. Answer: mail_send {"re": <its number>, "status": "DONE", "title": "done: <output>"}' "$T11/agent/system.md" \
  && ! grep -q '{{\|mcp__' "$T11/agent/system.md" && five "$T11/agent/system.md" \
  && ok "10.16r --job hire/job-chore.md for an fsm: no warning; the fsm mail tool names, the desk's real path, nothing left in {{...}}, the five parts" || no "10.16r job-chore" "rc=$rc: $OUT"
OUT=$(hire --dry-run new --kernel k5 --under "$K" --dept think --name tl --job "$W/job.txt" --tools Bash,Foo,Read,WebFetch 2>&1); rc=$?
O2=$(hire --dry-run new --kernel k5 --under "$K" --dept think --name tl --job "$W/job.txt" --tools Bash,Read,Write,Edit,Glob,Grep,Agent,WebFetch,WebSearch,NotebookEdit,TodoWrite 2>&1); rc2=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^aos9-hire: warning: --tools: Foo: not a built-in tool aos9-hire knows (Bash, Read, Write, Edit, Glob, Grep, Agent, WebFetch, WebSearch, NotebookEdit, TodoWrite); taken all the same')" = 1 ] \
  && printf '%s\n' "$OUT" | grep -qF -- '--tools Bash,Foo,Read,WebFetch' && [ $rc2 = 0 ] && ! printf '%s\n' "$O2" | grep -q warning \
  && ok "10.16b D: --tools with a name not known (Foo) -> 0, one warning line, taken as given; the eleven known ones -> no warning" || no "10.16b tools names" "rc=$rc: $OUT | $O2"
# H: a file that cannot be written or moved: one error line, no Traceback (A3)
mkdir -p "$A/persist/main/perm/one" && echo "perm's notes" > "$A/persist/main/perm/one/notes.md"
chmod 555 "$RUN/main/desks"; B=$(snap)
OUT=$(hire move-desk main perm/one 2>&1); rc=$?; O2=$(hire new --kernel main --under "$K" --dept rodept --name x --job "$W/job.txt" 2>&1); rc2=$?; S2=$(snap)
chmod 755 "$RUN/main/desks"
[ $rc = 1 ] && [ "$(printf '%s\n' "$OUT" | grep -c .)" = 1 ] && printf '%s\n' "$OUT" | grep -qxF "error: aos9-hire: cannot make $RUN/main/desks/perm: Permission denied; nothing moved" \
  && [ $rc2 = 1 ] && printf '%s\n' "$O2" | grep -q "^error: aos9-hire: cannot make the desk $RUN/main/desks/rodept/x: .*Permission denied.*; done: nothing; nothing started, the template and the ledger not written\$" \
  && ! printf '%s\n' "$OUT$O2" | grep -q Traceback && [ "$S2" = "$B" ] && [ -d "$A/persist/main/perm/one" ] && [ ! -L "$A/persist/main/perm/one" ] \
  && ok "10.16c H: move-desk and new where RUN/K/desks cannot be written -> 1, one error line (the path, nothing moved / nothing made), no Traceback" || no "10.16c perm desks" "rc=$rc: $OUT | rc=$rc2: $O2"
chmod 555 "$A/persist/main/perm"; B=$(snap)
OUT=$(hire move-desk main perm/one 2>&1); rc=$?
chmod 755 "$A/persist/main/perm"
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -qxF "error: aos9-hire: cannot move $A/persist/main/perm/one to $RUN/main/desks/perm/one: Permission denied; nothing moved" \
  && ! printf '%s\n' "$OUT" | grep -q Traceback && [ -d "$A/persist/main/perm/one" ] && [ ! -e "$RUN/main/desks/perm/one" ] \
  && ok "10.16d H: move-desk whose old place cannot be changed -> 1, one error line, nothing moved" || no "10.16d perm old" "rc=$rc: $OUT"
rm -rf "$A/persist/main/perm" "$RUN/main/desks/perm"
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); [d.pop(k) for k in ("tools", "fresh_each", "llm_given")]; d["llm"] = "old line"; json.dump(d, open(sys.argv[1], "w"))' "$T8.hire"
OUT=$("$HI" --root "$A" remake "$T8" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^note: aos9-hire: $T8.hire is from before --tools: the default Bash,Read,Write,Edit put in" \
  && [ "$(cat "$T8/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write,Edit --model haiku" ] && five "$T8/agent/system.md" \
  && ok "10.17 D: an old .hire (no tools, fresh_each, llm_given) is read: remake -> 0, the default tools, a note" || no "10.17 old hire" "rc=$rc: $OUT"
# E: --fresh-each
OUT=$(hire new --kernel k5 --under "$K" --dept think --name fresh --model haiku --fresh-each --job "$W/job.txt" 2>&1); rc=$?
T9=$A/conf/k5/think-fresh
[ $rc = 0 ] && [ "$(cat "$T9/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --fresh --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write,Edit --model haiku" ] \
  && grep -qxF 'You do not remember earlier letters: notes.md is your only memory. Read it first, write it last.' "$T9/agent/system.md" && ! grep -q 'remember earlier letters' "$T8/agent/system.md" "$T6/agent/system.md" \
  && ! grep -q '{{FRESH}}' "$T8/agent/system.md" "$T6/agent/system.md" && grep -q '"fresh_each": true' "$T9.hire" \
  && [ "$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecalib as E; w = open(sys.argv[2]).read().split(); print(E.a2a_of(w)["fresh"], E.split_llm(w)[1][0])' "$A/home/lib/agent-1207" "$T9/agent/llm")" = "True --dangerously-skip-permissions" ] \
  && ok "10.18 E: --fresh-each -> eca-llm claude --fresh (its own flag, not handed to claude) and the sentence in the system text (only with it)" || no "10.18 fresh" "rc=$rc: $(cat "$T9/agent/llm"; grep -n remember "$T9/agent/system.md")"
# F: the texts
m=; for t in "$T8/agent/system.md" "$T6/agent/system.md"; do
  for w in "Do not touch other desks." "Temporary files go in /tmp/aos9-k" "(make it); nowhere else in /tmp." "Your cwd is your desk, $RUN/k" "; you are its occupant." "Do not stop or restart anything"; do grep -qF -- "$w" "$t" || m="$m [$t: $w]"; done
done
grep -qxF "$RUN/k5/desks/think/shared/ is your department's shared cabinet: read and write it. Do not touch other desks." "$T8/agent/system.md" || m="$m [simple shared: absolute]"
grep -qF "except your desk, $RUN/k4/desks/dev/shared/, your mail tools" "$T6/agent/system.md" && grep -qF "$RUN/k4/desks/dev/shared/ is your department's shared cabinet" "$T6/agent/system.md" || m="$m [normal shared: absolute]"
grep -qF "copy what is still needed from /tmp/aos9-k5-think-rec5/ to $A/scratch/aos9-k5-think-rec5/ (besides your desk, $RUN/k5/desks/think/shared/ and /tmp/aos9-k5-think-rec5/, the only place you may write) and note in notes.md what you copied" "$T8/agent/system.md" || m="$m [simple wrap-up]"
grep -qF "copy what is still needed from /tmp/aos9-k4-dev-lead/ to $A/scratch/aos9-k4-dev-lead/ and note in notes.md what you copied" "$T6/agent/system.md" || m="$m [normal wrap-up]"
grep -qxF "Read, write or send commands to another agent's desk or root under $A (reach others by mail only)." "$T8/agent/system.md" || m="$m [simple Never]"
grep -qxF "The repo is $W/repo: read only. For a change to it, describe it in a letter to your boss." "$T8/agent/system.md" || m="$m [simple repo]"
grep -qF "scratch: your scratch folder, under $A/scratch/" "$T6/agent/system.md" || m="$m [dev-lead scratch]"
grep -q '\.aos/scratch\|your folder' "$HERE"/hire/*.md && m="$m [old words left: $(grep -l '\.aos/scratch\|your folder' "$HERE"/hire/*.md)]"
grep -qiE '\.\./shared|read-only for you|In /tmp use only|you stop nothing|move what is still|Write into another' "$HERE"/hire/system-*.md && m="$m [old sentences left: $(grep -niE '\.\./shared|read-only for you|In /tmp use only|you stop nothing|move what is still|Write into another' "$HERE"/hire/system-*.md)]"
[ -z "$m" ] && ok "10.19 F: both texts: the shared cabinet by its absolute path ({{SHARED}}), other desks not touched, temporary files in /tmp/aos9-<k>-<d>-<n>/ only, wrap-up copies into ROOT/scratch/<same>/ (the only other place to write), nothing stopped; simple: Never read, write or command another agent's desk or root, a repo change described in a letter; no old sentence left in hire/" || no "10.19 texts" "$m"
grep -qxF 'It prints "appended N <file>" (maybe after a "note:" line): N is the paragraph number. This one script is the only way you change the repo.' "$T8/agent/system.md" \
  && grep -qF '9. notes.md keeps one line "last appended: N <file>" (add it, or change it to the new N) and only the few lines you need: no log, no line per letter.' "$T8/agent/system.md" \
  && ok "10.20 F: job-recorder: quotes append is the one way it changes the repo; notes.md keeps last appended and a few lines, no log" || no "10.20 recorder" "$(grep -n 'appended' "$T8/agent/system.md")"
# G: names (fullmatch, at most 64, shared reserved) in every step that takes one; errors as one line
L64=$(printf 'n%.0s' $(seq 64)); L65=${L64}x
B=$(snap); r=
bad() { OUT=$("$@" 2>&1); r="$r $?"; [ "$(printf '%s\n' "$OUT" | grep -c '^error: aos9-hire: ')" = 1 ] && ! printf '%s\n' "$OUT" | grep -q Traceback || r="$r($OUT)"; }
NL=$(printf 'x\n_'); NL=${NL%_}      # x and a newline at the end
bad hire new --kernel main --under "$K" --dept think --name "$NL" --job "$W/job.txt"
bad hire new --kernel main --under "$K" --dept think --name "$(printf 'a\nb')" --job "$W/job.txt"
bad hire new --kernel main --under "$K" --dept think --name shared --job "$W/job.txt"
bad hire new --kernel main --under "$K" --dept think --name "$L65" --job "$W/job.txt"
bad hire new --kernel main --under "$K" --dept "$L65" --name ok1 --job "$W/job.txt"
bad hire new --kernel "$L65" --under "$K" --dept think --name ok1 --job "$W/job.txt"
OUT=$(hire new --kernel main --under "$K" --dept think --name nl --job "$W/job.txt" --from think/shared --take all 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -q "the name 'shared' is reserved" || r="$r(from: $OUT)"
OUT=$(hire reseat main think/shared 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -q "reserved" || r="$r(reseat: $OUT)"
bad hire move-desk main "think/$L65"
bad hire fire "$R" --kernel "$(printf 'k\nx')"
bad hire slots --kernel ../x
OUT=$(hire --dry-run new --kernel main --under "$K" --dept think --name "$L64" --job "$W/job.txt" 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2 2 2 2 2 2 2 0" ] && [ "$(snap)" = "$B" ] \
  && ok "10.21 G: --name with a newline inside or at the end, shared, 65 characters, --dept and --kernel of 65; --from think/shared, reseat think/shared, move-desk with 65, fire --kernel with a newline, slots --kernel ../x -> 2, one error line, no Traceback, nothing written; 64 characters -> fine" || no "10.21 names" "$r"

echo; echo "# 11. the post's knobs (--sub-model, --commit, --user-mail, --userbox, --block product-lead), system-fsm.md, must-carry (12-13)"
EH='# How this post differs from the general rules (aos9-hire wrote this from its hire record; the text below already says it)'
hj() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if eval(sys.argv[2]) else print(d) or 1)' "$@"; }
lr() { python3 -c 'import json, sys; d = [json.loads(l) for l in open(sys.argv[1])][-1]; sys.exit(0 if eval(sys.argv[2]) else print(d) or 1)' "$A/persist/$1/slots.jsonl" "$2" "${3:-}"; }
nh() { sed -n '2,/^$/p' "$1" | grep -c '^- '; }      # the header's lines
first() { [ "$(sed -n 1p "$1")" = "$EH" ]; }
m=
for t in "$T/agent/system.md" "$T6/agent/system.md" "$T4/agent/system.md"; do
  grep -qF "Never send mail to a mailbox under $RUN/user/ (the person himself" "$t" || m="$m [$t: no mail ban]"
  grep -qF '# How this post differs' "$t" && m="$m [$t: a header]"
done
grep -qxF 'git commit, git add, git push, or delete files.' "$T6/agent/system.md" || m="$m [normal: no commit ban]"
grep -qxF 'Leave changes uncommitted in the working tree: your boss reads the diff and hands them in.' "$T6/agent/system.md" || m="$m [normal: uncommitted]"
grep -qF 'call the Agent tool with model "sonnet" and without run_in_background' "$T6/agent/system.md" || m="$m [normal: sonnet]"
grep -qF 'only the two windows write there' "$T/agent/system.md" || m="$m [simple: two windows]"
grep -q '\[\[' "$A"/src/*/*/agent/system.md && m="$m [a [[mark]] left: $(grep -l '\[\[' "$A"/src/*/*/agent/system.md)]"
hj "$T6.hire" 'd["sub_model"] == "sonnet" and d["commit"] is None and d["user_mail"] is None and d["userbox"] is None' > /dev/null || m="$m [normal .hire]"
lr k4 '"exceptions" not in d' > /dev/null || m="$m [ledger exceptions]"
OUT=$(hire --dry-run new --kernel k10 --under "$K" --dept kn --name dry --job "$W/job.txt" 2>&1); printf '%s\n' "$OUT" | grep -qxF 'aos9-hire: exceptions to the general rules: none' || m="$m [says none]"
[ -z "$m" ] && ok "11.1 no knob: the general rules as they were (simple, normal, fsm: never mail the person's box; normal: never commit, leave changes uncommitted, subagents sonnet), no header, no [[mark]] left in any template; .hire sub_model sonnet, commit/user_mail/userbox null; no exceptions in the ledger; new says none" || no "11.1 defaults" "$m"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name opus --block normal --sub-model opus --job "$W/job.txt" 2>&1); rc=$?; TK=$A/conf/k10/kn-opus
[ $rc = 0 ] && grep -qxF 'Subagents: at most 3 at once; call the Agent tool with model "opus" and without run_in_background; several calls in one message run in parallel.' "$TK/agent/system.md" \
  && ! grep -qF 'model "sonnet"' "$TK/agent/system.md" && first "$TK/agent/system.md" && grep -qxF -- '- Subagents: model "opus".' "$TK/agent/system.md" && [ "$(nh "$TK/agent/system.md")" = 1 ] \
  && five "$TK/agent/system.md" && hj "$TK.hire" 'd["sub_model"] == "opus"' && lr k10 'd["exceptions"] == ["sub-model opus"]' && printf '%s\n' "$OUT" | grep -qxF 'aos9-hire: exceptions to the general rules: sub-model opus' \
  && ok "11.2 --sub-model opus: the subagent line says opus in place of sonnet (no sonnet left); the header first, one line; .hire sub_model opus; the ledger line exceptions [sub-model opus]" || no "11.2 sub-model" "rc=$rc: $OUT | $(head -5 "$TK/agent/system.md")"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name subjob --block normal --sub-model job --job "$W/job.txt" 2>&1); rc=$?; TJ=$A/conf/k10/kn-subjob
[ $rc = 0 ] && grep -qF 'call the Agent tool with the model your job or work order names for that kind of work ("sonnet" where it names none) and without run_in_background' "$TJ/agent/system.md" \
  && ! grep -qF 'model "sonnet"' "$TJ/agent/system.md" && grep -qxF -- '- Subagents: the model your job names for each kind of work.' "$TJ/agent/system.md" \
  && ok "11.3 --sub-model job: the subagent line says the model the job names (sonnet where it names none); the header says so" || no "11.3 sub-model job" "rc=$rc: $OUT"
CR=$W/prodrepo; mkdir -p "$CR/.git"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name com --block normal --commit "$CR" --job "$W/job.txt" 2>&1); rc=$?; TC=$A/conf/k10/kn-com
[ $rc = 0 ] && grep -qxF "You may commit in $CR only: name each file (git add <file>..., never -A or .), read git diff --cached, then commit; never push. Leave any other change uncommitted: your boss reads the diff and hands it in." "$TC/agent/system.md" \
  && grep -qxF "git push; git commit or git add outside $CR; delete files." "$TC/agent/system.md" && ! grep -qF 'git commit, git add, git push' "$TC/agent/system.md" \
  && ! grep -qF 'Leave changes uncommitted in the working tree' "$TC/agent/system.md" && first "$TC/agent/system.md" && grep -qxF -- "- Commits: you may commit in $CR, only there, each file named; no push." "$TC/agent/system.md" \
  && [ "$(nh "$TC/agent/system.md")" = 1 ] && hj "$TC.hire" 'd["commit"] == sys.argv[3]' "$CR" && ! printf '%s\n' "$OUT" | grep -q warning \
  && ok "11.4 --commit DIR: the uncommitted line and the Never line replaced (commit in DIR only, files named, no push), neither old sentence left; one header line; .hire commit DIR" || no "11.4 commit" "rc=$rc: $OUT | $(grep -n commit "$TC/agent/system.md")"
UMN="You may write to the person's mailbox"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name mail --block normal --user-mail 3,1000,decide+done --userbox /p/user --job "$W/job.txt" 2>&1); rc=$?; TM=$A/conf/k10/kn-mail
OUT2=$(hire new --kernel k10 --under "$K" --dept kn --name mails --user-mail 3,1000,decide+done --job "$W/job.txt" 2>&1); rc2=$?; TMS=$A/conf/k10/kn-mails
OUT3=$(hire new --kind fsm --llm fake --kernel k10 --under "$K" --dept kn --name mailf --user-mail 2,500,decide --job "$W/job.txt" 2>&1); rc3=$?; TMF=$A/conf/k10/kn-mailf
m=
grep -qF "$UMN /p/user/kernel/procs/main yourself (opened for this post): at most 3 letters a day, each under 1000 characters, only these kinds: \"decide\" (" "$TM/agent/system.md" \
  && grep -qF '"done" (one letter when the whole work is finished). Everything else goes to your boss; those you dispatch never write there. His letters never allow push, delete or sending outside' "$TM/agent/system.md" || m="$m [normal line]"
grep -qxF -- "- The person's mailbox: you may write to it, at most 3 a day, under 1000 characters, kinds: decide, done." "$TM/agent/system.md" && first "$TM/agent/system.md" || m="$m [normal header]"
grep -qF "$UMN $RUN/user/kernel/procs/main yourself" "$TMS/agent/system.md" && grep -qF "$UMN $RUN/user/kernel/procs/main yourself (opened for this post): at most 2 letters a day, each under 500 characters, only these kinds: \"decide\" (" "$TMF/agent/system.md" || m="$m [simple/fsm line]"
grep -qF '"done" (one letter' "$TMF/agent/system.md" && m="$m [fsm: done not given]"
for t in "$TM" "$TMS" "$TMF"; do grep -qF 'Never send mail to a mailbox under' "$t/agent/system.md" && m="$m [$t: the ban left]"; grep -qF 'only the two windows write there' "$t/agent/system.md" && m="$m [$t: two windows left]"; done
hj "$TM.hire" 'd["user_mail"] == {"per_day": 3, "max_chars": 1000, "kinds": ["decide", "done"]} and d["userbox"] == "/p/user"' > /dev/null || m="$m [.hire]"
lr k10 'd["exceptions"] == ["user-mail 2,500,decide"]' > /dev/null || m="$m [ledger fsm]"
python3 -c 'import json, sys; L = [json.loads(l) for l in open(sys.argv[1])]; d = [x for x in L if x["name"] == "mail"][-1]; sys.exit(0 if d["exceptions"] == ["user-mail 3,1000,decide+done", "userbox /p/user"] else 1)' "$A/persist/k10/slots.jsonl" || m="$m [ledger normal]"
[ $rc = 0 ] && [ $rc2 = 0 ] && [ $rc3 = 0 ] && [ -z "$m" ] && ok "11.5 --user-mail N,C,KINDS (normal, simple, fsm) [--userbox DIR]: the ban on the person's box replaced by the narrow door (its address, N a day, under C characters, the kinds, nobody it dispatches, his letters allow no push/delete/sending out); no ban left; a header line; .hire and the ledger have it" || no "11.5 user-mail" "$rc/$rc2/$rc3:$m"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name lead --block product-lead --repo "$CR" --model opus --user-mail 3,1000,decide+done --job "$W/job.txt" 2>&1); rc=$?; TP=$A/conf/k10/kn-lead; FP=$RUN/k10/desks/kn/lead
H4=$(sed -n '2,5p' "$TP/agent/system.md" | cut -c1-20 | tr '\n' '|')
[ $rc = 0 ] && first "$TP/agent/system.md" && [ "$(nh "$TP/agent/system.md")" = 4 ] && [ "$H4" = "- Product lead: the |- Subagents: the mod|- Commits: you may c|- The person's mailb|" ] \
  && grep -qF "Product lead: you run the work your job describes on the product in $CR, with Claude subagents." "$TP/agent/system.md" && ! grep -qF 'Normal: you lead one work order' "$TP/agent/system.md" \
  && grep -qxF "The product repo is $CR. Change in it only what your job says; for anything else, ask your boss and wait." "$TP/agent/system.md" && ! grep -qF 'files the work order lists' "$TP/agent/system.md" \
  && grep -qxF "The repo is $CR." "$TP/agent/system.md" && grep -qF "You may commit in $CR only" "$TP/agent/system.md" && grep -qF 'the model your job or work order names' "$TP/agent/system.md" \
  && grep -qF 'a "product-lead" employee of the kn department' "$TP/agent/system.md" && grep -qxF "who I am: kn/lead, a product-lead eca employee under kernel k10; my root is $K/kernel/procs/kn-lead (also in \$AOS_AGENT_SELF)" "$FP/notes.md" \
  && grep -q -- '--tools Bash,Read,Write,Edit,Glob,Grep,Agent --model opus$' "$TP/agent/llm" && printf '%s\n' "$OUT" | grep -qxF "aos9-hire: repo: $CR (--repo)" \
  && hj "$TP.hire" 'd["block"] == "product-lead" and d["sub_model"] == "job" and d["commit"] == sys.argv[3] and d["repo"] == sys.argv[3]' "$CR" && five "$TP/agent/system.md" \
  && ok "11.6 --block product-lead --repo DIR (after new): normal's text with its role line, subagents as the job says and commits in the repo preset, + --user-mail; four header lines in order; notes.md a product-lead; Agent in its tools; .hire block product-lead" || no "11.6 product-lead" "rc=$rc: $OUT | $(head -6 "$TP/agent/system.md")"
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name lead2 --block product-lead --repo "$CR" --commit no --sub-model sonnet --job "$W/job.txt" 2>&1); rc=$?; TP2=$A/conf/k10/kn-lead2
[ $rc = 0 ] && [ "$(nh "$TP2/agent/system.md")" = 1 ] && grep -qxF -- "- Product lead: the product is $CR; your job is the whole work, not one work order." "$TP2/agent/system.md" \
  && grep -qxF 'git commit, git add, git push, or delete files.' "$TP2/agent/system.md" && grep -qF 'with model "sonnet"' "$TP2/agent/system.md" && hj "$TP2.hire" 'd["commit"] is None and d["sub_model"] == "sonnet"' \
  && ok "11.6b product-lead with --commit no --sub-model sonnet: each preset knob can be set back alone (no commit, sonnet; the header only the role line)" || no "11.6b product-lead off" "rc=$rc: $OUT"
B=$(snap); r=
for args in "--block normal --sub-model 'a b'" "--kind fsm --llm fake --sub-model opus" "--block normal --commit rel/x" "--commit /x" "--kind fsm --llm fake --commit /x" "--user-mail 3,1000,foo" "--user-mail 0,1000,done" "--user-mail 3,50,done" "--user-mail x" "--userbox rel" "--block product-lead --kind fsm --llm fake" "--block normal --commit"; do
  OUT=$(eval hire new --kernel k10 --under "$K" --dept kn --name bad --job "$W/job.txt" $args 2>&1); r="$r $?"
  [ "$(printf '%s\n' "$OUT" | grep -c '^error: aos9-hire: ')" = 1 ] || r="$r($OUT)"
done
OUT=$(env -u AOS9_REPO "$HI" --root "$A" new --kernel k10 --under "$K" --dept kn --name bad --block product-lead --job "$W/job.txt" 2>&1); r="$r $?"
printf '%s\n' "$OUT" | grep -qF "error: aos9-hire: --block product-lead needs the product's repo given: --repo DIR (or AOS9_REPO), not guessed" || r="$r($OUT)"
OUT=$(env -u AOS9_REPO "$HI" --root "$A" new --kernel k10 --under "$K" --dept kn --name bad --block normal --commit repo --job "$W/job.txt" 2>&1); r="$r $?"
[ "$r" = " 2 2 2 2 2 2 2 2 2 2 2 2 2 2" ] && [ "$(snap)" = "$B" ] \
  && ok "11.7 refused (2, one error line, nothing written): --sub-model with a blank, --sub-model for an fsm, --commit relative, --commit with simple or fsm, --user-mail with a kind not known / 0 a day / under 100 characters / not N,C,KINDS, --userbox relative, product-lead for an fsm, --commit with no value; product-lead or --commit repo with the repo not given (guessed)" || no "11.7 refused" "$r"
OUT=$(hire --dry-run new --kernel k10 --under "$K" --dept kn --name dry --sub-model opus --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^note: aos9-hire: --sub-model opus is not used by --block simple')" = 1 ] && ok "11.7b --sub-model with simple: taken, one note line (it asks its boss first; kept in .hire)" || no "11.7b simple sub-model" "rc=$rc: $OUT"
B=$(snap)
OUT=$(hire new --kernel k10 --under "$K" --dept kn --name nocom --block normal --commit "$W/no-such-dir" --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 2 ] && [ "$(printf '%s\n' "$OUT" | grep -c '^error: aos9-hire: ')" = 1 ] && printf '%s\n' "$OUT" | grep -qF "no such folder" && ! printf '%s\n' "$OUT" | grep -q warning && [ "$(snap)" = "$B" ] \
  && ok "11.7c --commit DIR with DIR missing: 2, one error line, nothing written (it used to warn and go on; an existing DIR is 11.4)" || no "11.7c commit missing" "rc=$rc: $OUT"
S0=$(md5sum < "$TP/agent/system.md"); OUT=$(hire remake "$TP" 2>&1); rc=$?
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); [d.pop(k) for k in ("sub_model", "commit", "user_mail", "userbox")]; json.dump(d, open(sys.argv[1], "w"))' "$TP2.hire"
OUT2=$(hire remake "$TP2" 2>&1); rc2=$?
[ $rc = 0 ] && [ "$(md5sum < "$TP/agent/system.md")" = "$S0" ] && hj "$TP.hire" 'd["sub_model"] == "job" and d["commit"] == sys.argv[3] and d["user_mail"]["per_day"] == 3' "$CR" \
  && [ $rc2 = 0 ] && grep -qF "You may commit in $CR only" "$TP2/agent/system.md" && grep -qF 'the model your job or work order names' "$TP2/agent/system.md" \
  && ok "11.8 remake (as aos9-switch templates does): the knobs come from .hire, the system text the same; a product-lead .hire with no knobs: the block's presets" || no "11.8 remake" "rc=$rc: $OUT | rc=$rc2: $OUT2"
OUT=$(hire new --kernel main --under "$K" --dept kn --name seat --block normal --commit "$CR" --sub-model opus --job "$W/job.txt" --boss "$X" --go 2>&1); rc=$?; RS=$K/kernel/procs/kn-seat; TS=$A/conf/main/kn-seat
waitfor '[ "$("$AOS" req "$RS" state 2>/dev/null)" = running ]' 100; "$AOS" req "$RS" agent llm set "$A/home/lib/agent-1207/fake-llm" > /dev/null 2>&1
OUT2=$(hire reseat main kn/seat --model sonnet --no-notes 2>&1); rc2=$?
"$AOS" req "$RS" agent system > "$W/sys-seat.txt" 2>&1
[ $rc = 0 ] && [ $rc2 = 0 ] && first "$W/sys-seat.txt" && grep -qF "You may commit in $CR only" "$W/sys-seat.txt" && grep -qF 'with model "opus"' "$W/sys-seat.txt" \
  && ! grep -qF 'git commit, git add, git push' "$W/sys-seat.txt" && hj "$TS.hire" 'd["commit"] == sys.argv[3] and d["sub_model"] == "opus" and d["model"] == "sonnet"' "$CR" \
  && lr main 'd["state"] == "reseated" and d["exceptions"] == ["sub-model opus", "commit " + sys.argv[3]]' "$CR" \
  && ok "11.9 reseat --model (a new occupant): its system set from the template made again from .hire, the knobs still in (header, commit, opus); .hire keeps them; the ledger line reseated keeps exceptions" || no "11.9 reseat" "rc=$rc/$rc2: $OUT2 | $(head -4 "$W/sys-seat.txt")"
"$AOS" req "$K" kernel kill kn-seat > /dev/null 2>&1
m=
for t in "$T4/agent/system.md" "$T11/agent/system.md"; do
  for w in /tmp/aos9- /scratch/aos9- 'scratch folder' 'shared cabinet' ubagent screen Claude Bash AOS_AGENT_SELF 'Temporary files'; do grep -qF -- "$w" "$t" && m="$m [$t: $w]"; done
  grep -qF 'You have no shell and run no commands' "$t" && grep -qF 'write_file writes there only' "$t" && five "$t" || m="$m [$t: its own lines]"
done
grep -qxF "Your desk is $RUN/k3/desks/m/f. write_file writes there only: give it a path relative to the desk." "$T4/agent/system.md" || m="$m [desk line]"
[ -z "$m" ] && ok "11.10 fsm: its own text (system-fsm.md): no /tmp, scratch, shared cabinet, subagent, screen, Claude, Bash, \$AOS_AGENT_SELF; says it has no shell and writes only in its desk; the five parts" || no "11.10 fsm text" "$m"
OUT=$("$HI" --root "$W/none" must-carry); rc=$?; O2=$("$HI" must-carry --zh); rc2=$?; O3=$("$HI" must-carry --en 2>&1); rc3=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | head -1)" = '# Rules this brief carries (word for word; from aos9-hire must-carry)' ] && [ "$(printf '%s\n' "$OUT" | grep -c '^[1-5]\. ')" = 5 ] \
  && [ "$OUT" = "$(tail -n +2 "$HERE/hire/must-carry.md")" ] && printf '%s\n' "$OUT" | grep -qF 'here-doc' && printf '%s\n' "$OUT" | grep -qF 'unset CLAUDE_CODE_MESSAGING_SOCKET' \
  && [ $rc2 = 0 ] && [ "$(printf '%s\n' "$O2" | grep -c '^[1-5]\. ')" = 5 ] && [ "$O2" = "$(tail -n +2 "$HERE/hire/must-carry.zh.md")" ] && [ $rc3 = 2 ] \
  && ok "11.11 must-carry (no root needed): the five rules, word for word from hire/must-carry.md without its first line; --zh the Chinese one; another option -> 2" || no "11.11 must-carry" "$rc/$rc2/$rc3: $OUT"
OUT=$("$A/home/bin/aos9-hire" --root "$A" new --kernel k10 --under "$K" --dept kn --name inst --block normal --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 0 ] && grep -qF "Each subagent's brief starts with the text of $A/home/lib/aos9/hire/must-carry.md, word for word, then says:" "$A/conf/k10/kn-inst/agent/system.md" && [ -f "$A/home/lib/aos9/hire/must-carry.md" ] \
  && grep -qF "Each subagent's brief starts with the text of $A/home/lib/aos9/hire/must-carry.md, word for word" "$T6/agent/system.md" \
  && grep -qxF "Ask your boss before you start a Claude subagent. Its brief starts with the text of $A/home/lib/aos9/hire/must-carry.md, word for word." "$T/agent/system.md" \
  && ok "11.12 normal and simple say each brief starts with must-carry.md word for word: the install's, through ROOT/home, whichever aos9-hire (the repo's, the installed one) made it" || no "11.12 must-carry line" "rc=$rc: $OUT"

echo; echo "# 6b. a root not moved yet: a template still at a place before (RUN/src-<kernel>/, ROOT/src/<kernel>/) is used there"
mkdir -p "$RUN/src-k6/leg-acy"; echo '{"root": "/x/kernel/procs/leg-acy"}' > "$RUN/src-k6/leg-acy.hire"
OUT=$(hire --dry-run new --kernel k6 --under "$K" --dept leg --name acy --job "$W/job.txt" 2>&1); rc=$?
OUT2=$(hire --dry-run new --kernel k6 --under "$K" --dept leg --name new --job "$W/job.txt" 2>&1); rc2=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: would make again the template $RUN/src-k6/leg-acy " && [ $rc2 = 0 ] \
  && printf '%s\n' "$OUT2" | grep -q "^aos9-hire: would make the template $A/conf/k6/leg-new " \
  && ok "6b.1 new (dry run) for one whose template is still at RUN/src-k6/ (the layout before 12-13): made there; a new one: ROOT/conf/k6/" || no "6b.1 old place" "$rc $rc2: $OUT | $OUT2"
rm -rf "$RUN/src-k6"
mkdir -p "$A/src/k6/leg-acy"; echo '{"root": "/x/kernel/procs/leg-acy"}' > "$A/src/k6/leg-acy.hire"
OUT=$(hire --dry-run new --kernel k6 --under "$K" --dept leg --name acy --job "$W/job.txt" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-hire: would make again the template $A/src/k6/leg-acy " \
  && ok "6b.2 ... one whose template is still at ROOT/src/k6/ (the layout of 12-13): made there" || no "6b.2 12-13 place" "$rc: $OUT"
rm -rf "$A/src"

echo; echo "# 7. the end"
! grep -q Traceback "$R/log" "$R2/log" "$K/log" && ok "7.1 no Traceback in the logs" || no "7.1 Traceback"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "7.2 aos9-down -> 0, nothing left with the scratch folder in its command line" || no "7.2 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
