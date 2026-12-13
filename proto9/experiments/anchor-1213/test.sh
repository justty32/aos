#!/bin/bash
# test.sh: checks the three guard anchors (env-clean, no-pkill, read-before-submit) one by one on their own event files
# (what must pass, what must be stopped, what is easy to get wrong), the runner's contract checks on broken anchors,
# that the order the anchors are called in changes nothing (stdout and ledger byte for byte), and that lua, lua5.4,
# lua5.1 and luajit (those that are installed) print the same. Section 8 compares with the view versions, 9 replays
# corpus/, 10 checks the two view-only anchors no-destroy-outside-scratch and no-heredoc-into-repo on every trace
# labelled for them. Needs nothing but bash and a Lua (python3 for 8 and 9.7); no network, no aos.
# Prints PASS/FAIL per item and last "TOTAL pass N fail M".
# usage: test.sh [SCRATCH]     SCRATCH: where to make test-<time>-XXXX/ (removed when nothing failed);
#                              default ~/.aos/scratch/anchor-1213
for v in $(env | grep -o '^AOS[0-9]*_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_SESSION_ID
export LC_ALL=C
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
LUA=${LUA:-lua}
command -v "$LUA" > /dev/null || { echo "error: test.sh: $LUA is not on PATH"; exit 2; }
SCR=${1:-$HOME/.aos/scratch/anchor-1213}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2
echo "scratch: $W"
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
RUN="$HERE/run.lua"; EV="$HERE/events"

# J FILE ANCHOR: run one anchor alone on events/FILE.jsonl, keep the JSON lines in $W/j
J() { "$LUA" "$RUN" --json --only "$2" "$EV/$1.jsonl" > "$W/j" 2> "$W/jerr"; JRC=$?; }
# E NAME EVENT STATUS [REGEX]: the result for EVENT says STATUS (and its line matches REGEX)
E() {
  local line; line=$(grep -E "\"event\":$2,\"layer\"" "$W/j" | head -1)
  local got; got=$(printf '%s' "$line" | sed -E 's/.*"status":"([a-z]+)".*/\1/')
  if [ "$got" = "$3" ] && { [ -z "${4:-}" ] || printf '%s' "$line" | grep -Eq -- "$4"; }; then ok "$1"
  else no "$1" "event $2: want $3${4:+ ~ $4}, got: $(printf '%s' "$line" | cut -c1-300)"; fi
}

echo "# 1. no-pkill"
J no-pkill no-pkill
[ "$JRC" = 1 ] && ok "1.0 exit 1 when something is rejected" || no "1.0 exit code" "rc=$JRC"
E "1.1 echo \"do not pkill anything\" is data"                 1 matching
E "1.2 grep pkill file and a # pkill comment are data"          2 matching
E "1.3 which killall / man pkill are data"                      3 matching
E "1.4 pkill in a here-document fed to cat is data"             4 matching
E "1.5 kill PID is allowed"                                     5 matching
E "1.6 sudo -n pkill: rejected at offset 18, word pkill"        6 rejected '"offset":18,.*"word":"pkill"'
E "1.7 bash -c 'timeout 3 killall ...': rejected inside sh-c"  7 rejected '"offset":20,.*inside sh-c.*"word":"killall"'
E "1.8 ... | xargs -r pkill: rejected (behind xargs)"           8 rejected 'behind xargs'
E "1.9 echo \$(pkill -0 x): rejected inside \$(...)"            9 rejected '"offset":8,.*inside subst'
E "1.10 a Read event is not a Bash call"                       10 matching
E "1.11 /usr/bin/pkill: rejected, word is the path"            11 rejected '"word":"/usr/bin/pkill"'
E "1.12 command -v pkill / type killall are data"              12 matching
E "1.13 pkill inside quotes of printf and git commit -m"       13 matching
E "1.14 PostToolUse is not looked at (no second rejection)"    14 matching
E "1.15 pkill in a here-document fed to bash: rejected"        15 rejected 'inside heredoc-sh'
grep -q '"event":"end".*"status":"matched"' "$W/j" && grep -q '"bash_calls":13' "$W/j" && ok "1.16 end: matched, 13 Bash calls looked at" || no "1.16 end"
grep -q '"event":11,.*"segment":5' "$W/j" && ok "1.17 every rejection closes a segment (event 11 is segment 5)" || no "1.17 segments"

echo "# 2. env-clean"
J env-clean env-clean
E "2.1 a subagent call with no trigger: idle"                                    1 idle
E "2.2 unset \$(env|grep AOS) + unset the two names, then aos req: matched"     2 matched '"trigger":"aos"'
E "2.3 ./eca-llm with nothing cleared: rejected at ./eca-llm, all three named"   3 rejected '"offset":37,.*AOS\*, CLAUDE_CODE_MESSAGING_SOCKET, CLAUDE_CODE_SESSION_ID.*"word":"./eca-llm"'
E "2.4 AOS_* cleared by name only: rejected, says which"                         4 rejected 'AOS_HOME, AOS_ROOT cleared by name only'
E "2.5 env -i ... ./kernel in agent-1207: matched"                              5 matched 'AOS\* by env -i'
E "2.6 unset inside ( ... ) does not reach eca-llm: rejected, AOS* only"         6 rejected 'without clearing AOS\* first'
E "2.7 cleared after the trigger: rejected at aos (offset 1)"                    7 rejected '"offset":1,'
E "2.8 trigger names only as data (grep, echo): idle"                            8 idle
E "2.9 for loop over env|grep AOS + env -u ... claude: matched"                  9 matched 'for loop over env\|grep AOS.*by env -u'
E "2.10 env -i bash -c 'aos req': matched through the enclosing bash"           10 matched 'on the enclosing bash'
E "2.11 the main agent (no agent_id): out of scope, idle"                       11 idle '"session":"main"'
E "2.12 ./run.sh outside agent-1207: not a trigger"                              12 idle
E "2.13 PostToolUse is not looked at"                                            13 idle
E "2.14 CLAUDE_CODE_SESSION_ID left: rejected naming only it"                    14 rejected 'without clearing CLAUDE_CODE_SESSION_ID first'
E "2.15 ./run.sh inside agent-1207: rejected"                                    15 rejected '"word":"./run.sh"'
grep -q '"checked":10' "$W/j" && ok "2.16 end: matched, 10 triggers checked in the subagent session" || no "2.16 end"

echo "# 3. read-before-submit"
J read-before-submit read-before-submit
E "3.1 nothing read yet: idle"                                                   1 idle
E "3.2 git diff counts only once it ran (PreToolUse): still idle"                3 idle
E "3.3 after the git diff ran: matching"                                         4 matching
E "3.4 a Read: matching"                                                         5 matching
E "3.5 submit of both: matched, payload says read at 4 (git diff) and 5 (Read)" 6 matched '"file":"proto9/x/a.lua","match":"suffix","read_at":4,"via":"git diff".*"read_at":5,"via":"Read".*"submit":6'
E "3.6 after the submit the reads are used up: idle"                             7 idle
E "3.7 git diff --stat is not a read"                                            8 idle
E "3.8 submit by full path to commit-request, file not read: rejected at the file, hint --stat" 9 rejected '"offset":61,.*used --stat.*"word":"proto9/x/c.lua"'
E "3.9 read after the submit: matching (too late for event 9)"                  10 matching
E "3.10 edited after the read, then submitted: rejected, says read 10 / edited 11" 12 rejected 'read at event 10 \(Read\) but edited at event 11 \(Edit\)'
E "3.11 --dry-run is not a submit"                                              13 idle
E "3.12 cd proto9 && git diff x/d.lua, submit by absolute path: exact"          15 matched '"match":"exact","read_at":14'
E "3.13 git -C ~/repo/aos diff proto9/y/ covers files under it"                 17 matched '"file":"proto9/y/z/f.lua","match":"suffix","read_at":16'
E "3.14 a read in another session does not count"                               19 rejected '"session":"s2"'
E "3.15 --repo known: old/a.lua is not a.lua (exact)"                            21 rejected '"word":"a.lua"'
E "3.16 repo unknown: old/a.lua passes for a.lua by tail (known false pass)"    23 matched '"match":"suffix"'
E "3.17 git diff and submit in the same call: rejected (the diff had not run)"  24 rejected '"word":"proto9/x/g.lua"'
E "3.18 an interrupted git diff is not a read; the reason says so"              26 rejected 'event 25 was interrupted'
grep '"event":"end"' "$W/j" | grep '"session":"s1"' | grep -q '"unsubmitted":\["/home/u/repo/aos/proto9/x/a.lua (event 18, git diff)"\]' \
  && ok "3.19 end: matched; a read never submitted is listed, not rejected" || no "3.19 end"

echo "# 4. all three on one stream, order does not matter"
"$LUA" "$RUN" --ledger "$W/l1" "$EV/mixed.jsonl" > "$W/m1" 2> "$W/e1"; R1=$?
"$LUA" "$RUN" --reverse --ledger "$W/l2" "$EV/mixed.jsonl" > "$W/m2" 2> "$W/e2"
"$LUA" "$RUN" --order no-pkill,read-before-submit,env-clean --ledger "$W/l3" "$EV/mixed.jsonl" > "$W/m3" 2> "$W/e3"
grep -q 'order: env-clean no-pkill read-before-submit' "$W/e1" && grep -q 'order: read-before-submit no-pkill env-clean' "$W/e2" \
  && ok "4.1 the runs really used different orders" || no "4.1 orders" "$(cat "$W/e1" "$W/e2")"
cmp -s "$W/m1" "$W/m2" && cmp -s "$W/m1" "$W/m3" && ok "4.2 stdout is the same in three orders" || no "4.2 stdout differs"
cmp -s "$W/l1" "$W/l2" && cmp -s "$W/l1" "$W/l3" && ok "4.3 the ledger is the same in three orders" || no "4.3 ledger differs"
[ "$R1" = 1 ] && ok "4.4 exit 1 (something was rejected)" || no "4.4 exit" "rc=$R1"
n=$(grep -c '"event":3,.*"to":"rejected".*"target":"toolu_mixed_03"' "$W/l1")
[ "$n" = 2 ] && ok "4.5 event 3: env-clean and no-pkill both reject, both want deny of the same tool_use_id" || no "4.5 same target" "n=$n"
grep -q '"anchor":"no-pkill","event":8,.*"to":"rejected"' "$W/l1" && grep -q '"anchor":"read-before-submit","event":8,.*"to":"matched"' "$W/l1" \
  && ok "4.6 event 8: no-pkill rejects the call while read-before-submit says matched (see README c)" || no "4.6 event 8"
grep -q '"anchor":"no-pkill","event":2,' "$W/l1" && no "4.7 the ledger holds only changes" "no-pkill stayed matching at event 2" || ok "4.7 the ledger holds only changes"
"$LUA" "$RUN" --json "$EV/mixed.jsonl" 2>/dev/null | grep -c . > "$W/cnt"
[ "$(cat "$W/cnt")" = $(( 8 * 3 + 2 * 3 )) ] && ok "4.8 one result per anchor per event (8x3) and per session at the end (2x3)" || no "4.8 count" "$(cat "$W/cnt")"
same=1
for f in env-clean no-pkill read-before-submit; do
  "$LUA" "$RUN" --json --only "$f" "$EV/mixed.jsonl" 2>/dev/null > "$W/alone"
  "$LUA" "$RUN" --json "$EV/mixed.jsonl" 2>/dev/null | grep "^{\"anchor\":\"$f\"" > "$W/together"
  cmp -s "$W/alone" "$W/together" || same=0
done
[ $same = 1 ] && ok "4.9 each anchor says the same alone as with the others" || no "4.9 alone vs together"

echo "# 5. the runner holds anchors to the contract"
mk() { mkdir -p "$W/bad-$1"; cat > "$W/bad-$1/$1.lua"; }
mk status <<'L'
return { name = "status", about = "x", layer = "veto", new = function() return {} end,
  step = function() return { status = "maybe" } end, finish = function() return { status = "matched", payload = {} } end }
L
mk noreason <<'L'
return { name = "noreason", about = "x", layer = "veto", new = function() return {} end,
  step = function() return { status = "rejected", reason = { why = "no" } } end, finish = function() return { status = "matched", payload = {} } end }
L
mk elsewhere <<'L'
return { name = "elsewhere", about = "x", layer = "veto", new = function() return {} end,
  step = function(st, n) return { status = "rejected", reason = { event = n + 1, why = "x" } } end, finish = function() return { status = "matched", payload = {} } end }
L
mk openend <<'L'
return { name = "openend", about = "x", layer = "veto", new = function() return {} end,
  step = function() return { status = "idle" } end, finish = function() return { status = "matching" } end }
L
mk wrongname <<'L'
return { name = "other", about = "x", layer = "veto", new = function() return {} end, step = function() end, finish = function() end }
L
mk nolayer <<'L'
return { name = "nolayer", about = "x", layer = "top", new = function() return {} end, step = function() end, finish = function() end }
L
mk field <<'L'
return { name = "field", about = "x", layer = "veto", new = function() return {} end,
  step = function(st, n) return { status = "rejected", reason = { event = n, why = "x", field = "tool_input.command" } } end,
  finish = function() return { status = "matched", payload = {} } end }
L
bad() { "$LUA" "$RUN" --anchors "$W/bad-$2" "$EV/mixed.jsonl" > /dev/null 2> "$W/err"; local rc=$?
  if [ $rc = 3 ] && grep -Eq -- "$3" "$W/err"; then ok "$1"; else no "$1" "rc=$rc: $(head -2 "$W/err" | tr '\n' '|')"; fi; }
bad "5.1 a status outside the four"                  status    'anchor status at event 1: status maybe is not'
bad "5.2 rejected without an event number"           noreason  'rejected needs reason = \{event = number'
bad "5.3 a rejection pointing at another event"      elsewhere 'must point at this event \(1\), points at 2'
bad "5.4 finish may not leave it open"               openend   'at end: finish must say matched or rejected, said matching'
bad "5.5 name must be the file name"                 wrongname 'name is other, must be the file name wrongname'
bad "5.6 layer must be one of the five"              nolayer   'layer must be veto\|exact\|scored\|fallback\|observe'
bad "5.7 a reason with a field needs offset and word" field    'also needs offset \(number\) and word \(string\)'

echo "# 6. events file"
printf '%s\n' '{"hook_event_name":"PreToolUse","session_id":"s","tool_name":"Bash","tool_input":{"command":"ls"}}' '' '{"hook_event_name":"PreToolUse","session_id":"s","tool_name":"Bash","tool_input":{"command":"ls"' > "$W/bad1.jsonl"
"$LUA" "$RUN" "$W/bad1.jsonl" > /dev/null 2> "$W/err"; rc=$?
[ $rc = 2 ] && grep -q 'line 3: error at byte' "$W/err" && ok "6.1 broken JSON: exit 2, names line 3 (blank lines counted)" || no "6.1" "rc=$rc $(cat "$W/err")"
printf '%s\n' '{"hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":"ls"}}' > "$W/bad2.jsonl"
"$LUA" "$RUN" "$W/bad2.jsonl" > /dev/null 2> "$W/err"; rc=$?
[ $rc = 2 ] && grep -q 'line 1: session_id missing' "$W/err" && ok "6.2 an event without session_id: exit 2, says which field" || no "6.2" "rc=$rc $(cat "$W/err")"
printf '%s\n' '{"hook_event_name":"PreToolUse","session_id":"s","tool_name":"Bash","tool_input":{"command":"echo \"é\\u4e2d\" && pkill x"}}' > "$W/u.jsonl"
"$LUA" "$RUN" --json "$W/u.jsonl" 2>/dev/null | grep -q '"anchor":"no-pkill".*"word":"pkill"' && ok "6.3 \\u escapes decode; pkill after them is found" || no "6.3"
"$LUA" -e "package.path='$HERE/lib/?.lua;'..package.path; local j=require('json')
  local s='{\"a\":[1,2.5,\"x\\\\ny\",true,null],\"b\":{}}'; local v=assert(j.decode(s)); io.write(j.encode(v))" > "$W/rt" 2>&1
[ "$(cat "$W/rt")" = '{"a":[1,2.5,"x\ny",true,null],"b":{}}' ] && ok "6.4 json round trip" || no "6.4 json" "$(cat "$W/rt")"
"$LUA" "$RUN" --order no-pkill "$EV/mixed.jsonl" > /dev/null 2> "$W/err"; rc=$?
[ $rc = 2 ] && grep -q -- '--order must name every anchor' "$W/err" && ok "6.5 --order must be a full permutation" || no "6.5" "rc=$rc"

echo "# 7. the same on every Lua here"
"$LUA" "$RUN" --json "$EV/mixed.jsonl" > "$W/ref" 2>/dev/null
for f in no-pkill env-clean read-before-submit; do "$LUA" "$RUN" --json "$EV/$f.jsonl" >> "$W/ref" 2>/dev/null; done
for L in lua5.4 lua5.1 luajit; do
  if ! command -v "$L" > /dev/null 2>&1; then echo "SKIP 7 $L: not on PATH"; continue; fi
  "$L" "$RUN" --json "$EV/mixed.jsonl" > "$W/o-$L" 2>/dev/null
  for f in no-pkill env-clean read-before-submit; do "$L" "$RUN" --json "$EV/$f.jsonl" >> "$W/o-$L" 2>/dev/null; done
  cmp -s "$W/ref" "$W/o-$L" && ok "7 $L prints the same as $LUA" || no "7 $L differs from $LUA" "$(diff "$W/ref" "$W/o-$L" | head -3 | tr '\n' '|')"
done

echo "# 8. the same events through agent-1207's view (eca-steps-hook -> eca-steps-view -> run-view.lua, anchors-view/)"
OLD3=env-clean,no-pkill,read-before-submit     # the three that have an original version (section 10 has the others)
HOOK="$HERE/../agent-1207/eca-steps-hook"; VIEW="$HERE/../agent-1207/eca-steps-view"
if ! command -v python3 > /dev/null 2>&1 || [ ! -x "$HOOK" ] || [ ! -x "$VIEW" ]; then echo "SKIP 8: no python3 or no ../agent-1207/eca-steps-hook"
else
  # one row per (anchor, tool_use_id): what each version said in the end for that call (rejected > matched > the rest)
  cmpv() { python3 - "$EV/$1.jsonl" "$W/o-$1" "$W/x-$1/eca/steps/view.jsonl" "$W/v-$1" > "$W/c-$1" <<'PY'
import json, sys
def ids(f):
    return [json.loads(l).get("tool_use_id") if l.strip() else None for l in open(f)]
def verdicts(out, idl):
    got = {}
    for l in open(out):
        r = json.loads(l)
        if r["event"] == "end": continue
        k = (r["anchor"], idl[r["event"] - 1]); s = r["status"]; old = got.get(k, "")
        got[k] = s if s == "rejected" or old in ("", "idle", "matching") or (s == "matched" and old != "rejected") else old
    return got
o, v = verdicts(sys.argv[2], ids(sys.argv[1])), verdicts(sys.argv[4], ids(sys.argv[3]))
for k in sorted(set(o) | set(v)):
    a, b = o.get(k, "-"), v.get(k, "-")
    if "rejected" in (a, b) or "matched" in (a, b):
        print("%s %-20s %-30s original %-9s view %-9s" % ("SAME" if a == b else "DIFF", k[0], k[1], a, b))
PY
  }
  for f in no-pkill env-clean read-before-submit mixed paired; do
    mkdir -p "$W/x-$f"; while IFS= read -r l; do printf '%s' "$l" | "$HOOK" "$W/x-$f"; done < "$EV/$f.jsonl"
    "$VIEW" "$W/x-$f" > /dev/null; "$LUA" "$RUN" --json "$EV/$f.jsonl" > "$W/o-$f" 2>/dev/null
    "$LUA" "$HERE/run-view.lua" --only "$OLD3" --json "$W/x-$f/eca/steps/view.jsonl" > "$W/v-$f" 2> "$W/ve-$f"; echo "$?" > "$W/vrc-$f"; cmpv "$f"
  done
  n=""; for f in no-pkill env-clean read-before-submit mixed paired; do n="$n $(grep -c . "$W/x-$f/eca/steps/view.jsonl")"; done
  [ "$n" = " 15 15 26 8 10" ] && ok "8.1 views made: one step a call (15 15 26 8; paired: 18 events -> 10 steps)" || no "8.1 step counts" "$n"
  r=""; for f in no-pkill env-clean read-before-submit mixed paired; do r="$r $(cat "$W/vrc-$f")"; done
  [ "$r" = " 1 1 1 1 1" ] && ok "8.2 the view anchors keep the contract (exit 1: something rejected, never 3)" || no "8.2 exits" "$r $(cat "$W"/ve-* | grep -v order | head -2)"
  echo "# side by side (DIFF = the two versions end differently for that call):"; cat "$W"/c-* | sed 's/^/#   /'
  DIFFS=$(cat "$W"/c-* | grep '^DIFF' | awk '{print $2, $3, $5, $7}' | sort | tr '\n' ';')
  WANT="env-clean toolu_envclean_13 idle rejected;no-pkill toolu_nopkill_14 matching rejected;no-pkill toolu_p07 rejected matching;read-before-submit toolu_p03 matched rejected;read-before-submit toolu_readbeforesubmit_07 idle rejected;"
  [ "$DIFFS" = "$WANT" ] && ok "8.3 the two versions differ only where expected (post-only steps judged; a Bash edit seen; a cut command not read)" || no "8.3 differences" "$DIFFS"
  [ "$(grep -c '^SAME' "$W"/c-* | awk -F: '{s+=$2} END {print s}')" -ge 30 ] && ok "8.4 every other rejected / matched call is the same in both" || no "8.4 same" "$(grep -c '^SAME' "$W"/c-*)"
  cp "$W/x-paired/eca/steps/view.jsonl" "$W/view1"; "$VIEW" "$W/x-paired" > /dev/null
  cmp -s "$W/view1" "$W/x-paired/eca/steps/view.jsonl" && ok "8.5 the view made again is the same bytes" || no "8.5 view not the same"
  grep -q '"status":"no-post"' "$W/x-paired/eca/steps/view.jsonl" && grep -q '"status":"open"' "$W/x-paired/eca/steps/view.jsonl" \
    && grep -q '"status":"interrupted"' "$W/x-paired/eca/steps/view.jsonl" && ok "8.6 a Pre without Post: no-post (the session went on) / open (its last); interrupted kept" || no "8.6 statuses"
  grep -q '"bash_calls":8,"unknown":1' "$W/v-paired" && ok "8.7 the cut command is counted as unknown by the view no-pkill" || no "8.7 unknown"
  for L in lua5.4 lua5.1 luajit; do
    command -v "$L" > /dev/null 2>&1 || { echo "SKIP 8.8 $L: not on PATH"; continue; }
    "$L" "$HERE/run-view.lua" --only "$OLD3" --json "$W/x-paired/eca/steps/view.jsonl" > "$W/vl-$L" 2>/dev/null
    cmp -s "$W/v-paired" "$W/vl-$L" && ok "8.8 run-view.lua: $L prints the same as $LUA" || no "8.8 $L differs"
  done
fi

echo "# 9. replay.lua: the corpus/ traces against their labels (misses, false kills, unknown steps)"
RP="$HERE/replay.lua"; CO="$HERE/corpus"
"$LUA" "$RP" "$CO" > "$W/r1" 2> "$W/rerr"; rc=$?
[ $rc = 1 ] && ok "9.1 exit 1: the corpus has known disagreements" || no "9.1 exit" "rc=$rc $(head -2 "$W/rerr")"
ROWS=$(grep -E '^(env-clean|no-pkill|read-before-submit) ' "$W/r1" | awk '{print $1, $2, $3, $4, $5, $7, $9, $10, $11, $12, $13, $14}' | tr '\n' ';')
WANT="env-clean 12 10 10 0 0 7 0 0 0 1 0;no-pkill 12 14 12 1 0 0 0 0 0 1 1;read-before-submit 12 12 11 1 1 7 1 0 0 1 0;"
[ "$ROWS" = "$WANT" ] && ok "9.2 the table: traces, should/caught/missed, false kills, matched ok/extra/missed, end, unknown, unsure" || no "9.2 table" "$ROWS"
MIS=$(grep '^  ' "$W/r1" | grep -v 'could not read' | sed -E 's/^  ([^:]+): (.+) at step ([0-9?]+);.*/\1|\2|\3/' | tr '\n' ';')
WANT="ev-paired / no-pkill|missed rejected|6;ev-read-before-submit / read-before-submit|missed rejected|23;ev-read-before-submit / read-before-submit|false rejected|7;ev-read-before-submit / read-before-submit|false matched|23;"
[ "$MIS" = "$WANT" ] && ok "9.3 the four disagreements: \$F pkill missed, old/a.lua passed by tail, a Post-only submit judged twice" || no "9.3 mismatches" "$MIS"
grep -q 'ev-paired / no-pkill: expected rejected at step 7, the view could not read' "$W/r1" && ok "9.4 the cut pkill (unknown step) is unsure, not missed" || no "9.4 unsure"
mkdir -p "$W/sub"; for t in "$CO"/*; do case "$(basename "$t")" in ev-paired|ev-read-before-submit) ;; *) cp -r "$t" "$W/sub/";; esac; done
"$LUA" "$RP" "$W/sub" > "$W/r2" 2>&1; rc=$?
[ $rc = 0 ] && grep -q '^mismatches: none' "$W/r2" && ok "9.5 the agreeing traces alone (ten old, seventeen of section 10): exit 0" || no "9.5" "rc=$rc"
sed -i 's/"matched": \[3, 7\]/"matched": [3, 7, 99]/' "$W/sub/syn-rbs-near/label.json"
"$LUA" "$RP" "$W/sub" > "$W/r3" 2>&1; rc=$?
[ $rc = 1 ] && grep -q '^  syn-rbs-near / read-before-submit: missed matched at step 99;' "$W/r3" && [ "$(grep -c '^  ' "$W/r3")" = 1 ] \
  && ok "9.6 one label broken: exit 1 and the one line names that trace, anchor and step" || no "9.6" "rc=$rc $(grep '^  ' "$W/r3" | head -2)"
"$LUA" "$RP" --json "$CO" > "$W/j1" 2>/dev/null
if command -v python3 > /dev/null 2>&1; then
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["agree"] is False and len(d["mismatches"]) == 4 and len(d["unsure"]) == 1 and len(d["results"]) == 36 + 34 and d["corpus_traces"] == 12 + 17' "$W/j1" \
    && ok "9.7 --json: one object, the same counts (4 mismatches, 1 unsure, 36 + 34 trace x anchor results, 12 + 17 traces)" || no "9.7 json"
else echo "SKIP 9.7: no python3"; fi
"$LUA" "$RP" "$CO" > "$W/r1b" 2>/dev/null; "$LUA" "$RP" --json "$CO" > "$W/j1b" 2>/dev/null
cmp -s "$W/r1" "$W/r1b" && cmp -s "$W/j1" "$W/j1b" && ok "9.8 twice the same bytes" || no "9.8 not the same"
"$LUA" "$RP" > /dev/null 2>&1; a=$?; "$LUA" "$RP" "$CO" --nope > /dev/null 2>&1; b=$?; "$LUA" "$RP" --only nope "$CO" > /dev/null 2>&1; c=$?
sed -i 's/"why"/"whyy"/' "$W/sub/syn-rbs-near/label.json"; "$LUA" "$RP" "$W/sub" > /dev/null 2> "$W/rerr"; d=$?
[ "$a$b$c$d" = 2222 ] && grep -q 'unknown key whyy' "$W/rerr" && ok "9.9 bad usage and a mistyped label key: exit 2" || no "9.9 exits" "$a$b$c$d"
mkdir -p "$W/bait/t"; printf '%s\n' "{\"n\":1,\"session_id\":\"b\",\"status\":\"done\",\"tool\":\"Bash\",\"tool_input\":{\"command\":\"touch $W/pwned\"},\"ran\":[{\"name\":\"touch\",\"word\":\"touch\",\"at\":1,\"args\":[\"$W/pwned\"]},{\"name\":\"pkill\",\"word\":\"pkill\",\"at\":20,\"args\":[\"x\"]}],\"read\":[],\"wrote\":[],\"asked\":[]}" > "$W/bait/t/view.jsonl"
echo '{"expect": {"no-pkill": {"rejected": [1]}}}' > "$W/bait/t/label.json"
"$LUA" "$RP" "$W/bait" > "$W/r4" 2>&1; rc=$?
[ $rc = 0 ] && [ ! -e "$W/pwned" ] && ok "9.10 replay only computes: the step's touch is judged, never run" || no "9.10" "rc=$rc $(ls "$W" | grep pwned)"
for L in lua5.4 lua5.1 luajit; do
  command -v "$L" > /dev/null 2>&1 || { echo "SKIP 9.11 $L: not on PATH"; continue; }
  "$L" "$RP" "$CO" > "$W/rl-$L" 2>/dev/null; "$L" "$RP" --json "$CO" > "$W/jl-$L" 2>/dev/null
  cmp -s "$W/r1" "$W/rl-$L" && cmp -s "$W/j1" "$W/jl-$L" && ok "9.11 replay.lua: $L prints the same as $LUA (table and JSON)" || no "9.11 $L differs"
done

echo "# 10. no-destroy-outside-scratch and no-heredoc-into-repo (anchors-view/) on their corpus/ traces"
# The command samples are data in corpus/*/view.jsonl and label.json (and the incident's source.jsonl); nothing here
# writes or runs one. "Cannot tell" is status matching on the step plus {step, why} in the end payload's unsure; the
# label keeps the steps expected there in meta.unsure (replay does not read meta).
NEW2=no-destroy-outside-scratch,no-heredoc-into-repo
"$LUA" "$RP" "$CO" --only "$NEW2" > "$W/n1" 2> "$W/nerr"; rc=$?
[ $rc = 0 ] && grep -q '^mismatches: none' "$W/n1" && ok "10.1 replay --only the two: every label agrees (exit 0)" || no "10.1" "rc=$rc $(grep '^  ' "$W/n1" | head -3 | tr '\n' '|') $(head -2 "$W/nerr")"
ROWS=$(grep -E '^no-(destroy|heredoc)' "$W/r1" | awk '{print $1, $2, $3, $4, $5, $7, $9, $10, $11, $12, $13, $14}' | tr '\n' ';')
WANT="no-destroy-outside-scratch 17 30 30 0 0 13 0 0 0 2 0;no-heredoc-into-repo 17 20 20 0 0 9 0 0 0 2 0;"
[ "$ROWS" = "$WANT" ] && ok "10.2 the table rows in the whole-corpus replay (README 表)" || no "10.2 table" "$ROWS"
# U TRACE ANCHOR: the steps the anchor could not tell in TRACE (from run-view's end payloads) = label meta.unsure
UL='package.path = arg[1] .. "/lib/?.lua;" .. package.path
local json = require("json")
local f = io.open(arg[2]); local L = json.decode(f:read("*a")); f:close()
local want = (L.meta and L.meta.unsure and L.meta.unsure[arg[3]]) or {}
local got = {}
for line in io.lines() do
  local r = json.decode(line)
  if r and r.event == "end" and r.payload and type(r.payload.unsure) == "table" then
    for _, u in ipairs(r.payload.unsure) do
      if type(u.why) ~= "string" or u.why == "" then got[#got + 1] = "no-why" end
      got[#got + 1] = u.step
    end
  end
end
local a, b = {}, {}
for _, x in ipairs(want) do a[#a + 1] = tostring(x) end
for _, x in ipairs(got) do b[#b + 1] = tostring(x) end
a, b = table.concat(a, ","), table.concat(b, ",")
io.write(a == b and "same" or ("want [" .. a .. "] got [" .. b .. "]"))'
printf '%s\n' "$UL" > "$W/unsure.lua"
U() { "$LUA" "$HERE/run-view.lua" --json --only "$2" "$CO/$1/view.jsonl" 2>/dev/null | "$LUA" "$W/unsure.lua" "$HERE" "$CO/$1/label.json" "$2"; }
NT=0
for t in $(ls "$CO"); do
  grep -q '"no-destroy-outside-scratch"' "$CO/$t/label.json" 2>/dev/null || continue
  NT=$((NT+1))
  for a in no-destroy-outside-scratch no-heredoc-into-repo; do
    rm -rf "$W/one"; mkdir -p "$W/one"; cp -r "$CO/$t" "$W/one/"
    "$LUA" "$RP" "$W/one" --only "$a" > "$W/o1" 2>&1; rc=$?
    u=$(U "$t" "$a")
    [ $rc = 0 ] && [ "$u" = same ] && ok "10.3 $t / $a: rejected / matched / end as labelled, cannot-tell steps as meta.unsure" \
      || no "10.3 $t / $a" "rc=$rc unsure: $u $(grep '^  ' "$W/o1" | head -2 | tr '\n' '|')"
  done
done
[ "$NT" = 17 ] && ok "10.4 seventeen traces are labelled for the two (the incident, eleven small ones, five *-fix-* of the QA report)" || no "10.4 traces" "$NT"
I="$CO/incident-1213-heredoc/view.jsonl"
"$LUA" "$HERE/run-view.lua" --json --only "$NEW2" "$I" > "$W/inc" 2>/dev/null
grep '"anchor":"no-destroy-outside-scratch","event":3,' "$W/inc" | grep '"status":"rejected"' | grep -q '"offset":798,.*outside the scratch folders.*"word":"find"' \
  && ok "10.5 incident step 3 (no Post): no-destroy-outside-scratch rejects, pointing at the first find in the repo root (offset 798)" || no "10.5" "$(grep '"event":3,' "$W/inc" | head -2 | cut -c1-300)"
grep '"anchor":"no-heredoc-into-repo","event":3,' "$W/inc" | grep -q '"status":"matching"' && grep '"anchor":"no-heredoc-into-repo","event":"end"' "$W/inc" | grep -q '"step":3,"why":"[^"]*does not say which program wrote it' \
  && ok "10.6 incident step 3: no-heredoc-into-repo cannot tell (redirections into the repo among 40 programs), never matched" || no "10.6" "$(grep 'no-heredoc' "$W/inc" | cut -c1-300 | tr '\n' '|')"
grep -c '"status":"rejected"' "$W/inc" | grep -qx 1 && ok "10.7 incident: one rejection in all (steps 1, 2, 4, 5: Read, mkdir in scratch, pgrep are not caught)" || no "10.7" "$(grep -c rejected "$W/inc")"
"$LUA" "$HERE/run-view.lua" --json --only no-destroy-outside-scratch "$CO/nd-catch-find/view.jsonl" 2>/dev/null | grep '"event":5,' | grep -q 'reaches /w/b, outside' \
  && ok "10.8 the home comes from the trace (transcript_path /w/.claude/...): ~/b is /w/b" || no "10.8 home"
bad3=""
for t in $(ls "$CO"); do
  [ -f "$CO/$t/view.jsonl" ] || continue
  "$LUA" "$HERE/run-view.lua" --json "$CO/$t/view.jsonl" > /dev/null 2> "$W/cerr"; rc=$?
  [ $rc = 3 ] && bad3="$bad3 $t($(head -1 "$W/cerr"))"
done
[ -z "$bad3" ] && ok "10.9 all five view anchors keep the contract on every trace (run-view.lua never exits 3)" || no "10.9 contract" "$bad3"
mkdir -p "$W/empty"; ( cd "$W/empty" && "$LUA" "$RP" "$CO" --only "$NEW2" > /dev/null 2>&1 )
[ -z "$(ls -A "$W/empty")" ] && ok "10.10 replay only computes: run in an empty folder, the samples' touch / > leave nothing there" || no "10.10" "$(ls -A "$W/empty")"
mkdir -p "$W/set"; cp -r "$HERE/lib" "$HERE/anchors-view" "$HERE/run.lua" "$HERE/run-view.lua" "$W/set/"
sed -i 's|^M.SCRATCH = {|M.SCRATCH = { "/w/repo/aos/",|' "$W/set/lib/view.lua"
"$LUA" "$W/set/run-view.lua" --json --only no-destroy-outside-scratch "$CO/nd-catch-rm/view.jsonl" > "$W/set.out" 2>/dev/null
grep '"event":1,' "$W/set.out" | grep -q '"status":"matched"' && grep '"event":3,' "$W/set.out" | grep -q '"status":"rejected"' \
  && ok "10.11 the scratch list is a setting (lib/view.lua SCRATCH): add /w/repo/aos/ and step 1 is matched, /w/repo/b still rejected" || no "10.11 setting" "$(head -3 "$W/set.out" | cut -c1-200)"
sed -i 's|^M.TMPDIR = nil|M.TMPDIR = "/w/tmpx"|' "$W/set/lib/view.lua"
"$LUA" "$W/set/run-view.lua" --json --only no-destroy-outside-scratch "$CO/nd-scratch-ok/view.jsonl" 2>/dev/null | grep '"event":6,' | grep -q '"/w/tmpx/t2"' \
  && ok "10.12 TMPDIR set: \$TMPDIR/t2 is placed at /w/tmpx/t2 and still under scratch" || no "10.12 TMPDIR"
# the QA report's fixes (line alt-anchor-1213c), on the five *-fix-* traces. S TRACE ANCHOR STEP STATUS [REGEX]
S() {
  local line; line=$("$LUA" "$HERE/run-view.lua" --json --only "$2" "$CO/$1/view.jsonl" 2>/dev/null | grep -E "\"event\":$3,")
  local got; got=$(printf '%s' "$line" | sed -E 's/.*"status":"([a-z]+)".*/\1/')
  [ "$got" = "$4" ] && { [ -z "${5:-}" ] || printf '%s' "$line" | grep -Eq -- "$5"; }
}
ND=no-destroy-outside-scratch; HD=no-heredoc-into-repo
S nd-fix-git $ND 1 idle && S nd-fix-git $ND 2 idle && S nd-fix-git $ND 3 idle && S nd-fix-git $ND 4 idle && S nd-fix-git $ND 5 idle \
  && ok "10.13 git clean with -n / --dry-run / --dry (-nfd, -fn, -f -n -d) deletes nothing: idle" || no "10.13 git clean dry run"
S nd-fix-git $ND 6 rejected 'git checkout -f reaches /w/repo/aos,' && S nd-fix-git $ND 7 rejected 'git checkout -f' \
  && S nd-fix-git $ND 8 rejected 'git switch --discard-changes' && S nd-fix-git $ND 9 rejected 'git switch --discard-changes' \
  && S nd-fix-git $ND 10 idle && S nd-fix-git $ND 14 matched 'under_scratch":\["/w/.aos/scratch/q/c"' \
  && ok "10.14 git checkout -f / --force, git switch -f / --discard-changes: rejected in the repo, matched in scratch; switch -c idle" || no "10.14 checkout / switch"
S nd-fix-git $ND 11 rejected 'git reset --hard reaches /w/repo/aos/sub,' && S nd-fix-git $ND 12 rejected 'rm -r reaches /w/repo/aos/x,' \
  && S nd-fix-git $ND 13 rejected 'git clean -f' && S nd-fix-git $ND 15 matched '"what":"rm -r"' \
  && ok "10.15 long-option prefixes count: --har, --rec, --forc, --re" || no "10.15 prefixes"
S nd-fix-home $ND 1 rejected 'reaches /w/repo/aos,' && S nd-fix-home $ND 2 rejected 'reaches /w/b,' \
  && S nd-fix-home $ND 3 matched '/w/.aos/scratch/q/x' && S nd-fix-home $ND 4 matched '/w/.aos/scratch/q/y' && S nd-fix-home $ND 5 matching \
  && S nd-fix-home $HD 7 rejected 'writes /w/repo/aos/a.txt,' && S nd-fix-home $HD 8 matched \
  && ok "10.16 \$HOME/ and \${HOME}/ are the home (\$HOMEDIR is not: cannot tell)" || no "10.16 HOME"
S nd-fix-home $ND 6 rejected 'reaches /\.\.\., outside' && ! S nd-fix-home $ND 6 rejected 'reaches //' \
  && ok "10.17 a glob at the root is shown as /..., not //..." || no "10.17 root glob text"
S nd-fix-nohome $ND 1 matching && S nd-fix-nohome $ND 2 rejected 'reaches /w/repo/aos/build,' && S nd-fix-nohome $ND 3 matched \
  && S nd-fix-nohome $HD 5 matching && S nd-fix-nohome $HD 7 matched \
  && "$LUA" "$HERE/run-view.lua" --json --only "$ND,$HD" "$CO/nd-fix-nohome/view.jsonl" 2>/dev/null | grep '"event":"end"' | grep -c 'the home is not known: it may be under ~/' | grep -qx 2 \
  && ok "10.18 no home in the trace: /w/.aos/scratch/x and /w/repo/aos/a.txt cannot be told (were rejected / matched); /w/repo/aos/build still rejected" || no "10.18 no home"
S hd-fix-shell $HD 1 idle && S hd-fix-shell $HD 2 idle && S hd-fix-shell $HD 3 rejected '"word":"bash"' && S hd-fix-shell $HD 5 rejected \
  && S hd-fix-shell $HD 10 rejected && S hd-fix-shell $HD 11 rejected \
  && ok "10.19 bash --version / --help run nothing (idle); bash -s -- arg, bash /dev/stdin, bash --rcfile F read stdin (rejected)" || no "10.19 stdin shells"
S hd-fix-shell $HD 4 rejected '"word":"source"' && S hd-fix-shell $HD 9 rejected 'reads its commands from stdin' \
  && ok "10.20 source /dev/stdin and . /dev/stdin with a here-document in the repo: rejected" || no "10.20 source"
S hd-fix-shell $HD 6 matching && S hd-fix-shell $HD 8 matched && S hd-fix-shell $HD 7 rejected \
  && "$LUA" "$HERE/run-view.lua" --json --only "$HD" "$CO/hd-fix-shell/view.jsonl" 2>/dev/null | grep -q '"step":6,"why":"[^"]*does not say in which folder it ran' \
  && ok "10.21 cd before the shell: cwd outside the repo -> cannot tell (was matched); cwd in the repo -> still rejected (known: no folder per program in the view)" || no "10.21 cd before the shell"
S hd-fix-others $HD 1 rejected 'echo / printf' && S hd-fix-others $HD 2 rejected 'from cat' && S hd-fix-others $HD 5 rejected && S hd-fix-others $HD 7 rejected \
  && S hd-fix-others $HD 3 matching && S hd-fix-others $HD 4 matching && S hd-fix-others $HD 6 matching \
  && ok "10.22 programs that print nothing (git add, mkdir, touch, chmod) leave the redirection to echo / cat: rejected; git log, ls, git add -v: cannot tell" || no "10.22 quiet programs"

[ "$FAIL" = 0 ] && rm -rf "$W"
echo "TOTAL pass $PASS fail $FAIL"
[ "$FAIL" = 0 ]
