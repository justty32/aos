# tests/37-webchat-hook.sh: run-webchat.sh section 37 (line p9-wca-1210 step 3; sessions since line p9-wca-1214 step 1: the hooks of the webchat proc, webchat interface 0.2.0 draft rule 12, hook.md, against tests/fake-page): add, ls, rm, hook ls -a; before_send with -b passing, blocking (5, nothing reaches the page, no max_sends used), the event's four keys ("session" only for --session, else null), notify hooks, a hook that cannot be started, another event, a stop and start again, and maigpt-1209/only-from-hook. Sourced by run-webchat.sh. Not a script of its own.
echo; echo "# 37. the webchat proc's hooks (webchat interface rule 12)"
H=$W/h37; mkdir -p "$H"
printf '#!/bin/sh\n# ok-b: blockable hook that lets it through and prints something (not looked at)\ncat >/dev/null; echo "ignored: not looked at"; exit 0\n' > "$H/ok-b"
printf '#!/bin/sh\n# no-b: blockable hook that always blocks\ncat >/dev/null; echo "no-b: not now"; exit 1\n' > "$H/no-b"
printf '#!/bin/sh\n# rec: hook that appends the event JSON to %s/ev (one write a line) and lets it through\ncat >> "%s/ev"; echo >> "%s/ev"; exit 0\n' "$H" "$H" "$H" > "$H/rec"
printf '#!/bin/sh\n# rec-no: notify hook that records the event in %s/ev-n and exits 1 (a notify hook cannot block)\ncat >> "%s/ev-n"; echo >> "%s/ev-n"; echo "rec-no: ignored"; exit 1\n' "$H" "$H" "$H" > "$H/rec-no"
printf '#!/bin/sh\n# gone-soon: blockable hook that blocks (it is taken away before the call)\ncat >/dev/null; exit 1\n' > "$H/gone-soon"
cp "$ME/../maigpt-1209/only-from-hook" "$H/only-from-hook"; printf 'good\n' > "$H/only-from-hook.allow"
chmod +x "$H"/*
njobs() { python3 -c 'import json,sys; print(sum(1 for l in open(sys.argv[1]) if l.strip().endswith("}") and json.loads(l).get("ev") == "job"))' "$W/fp37.log"; }
S37=$W/s37; wcsrc "$S37" '{"port": 0, "running": 1, "gap": 0, "timeout": 30, "features": ["hook"], "gone": 3}'
wcup "$S37"; ID37=$(basename "$WC"); fpup fp37
waitfor '[ "$(st1)" = idle ]' 100
CB=$(newses); CE=$(newses)      # two sessions for later, opened before any hook is on

# ----- 1: add, ls, rm, hook ls -a -----
xt "37.1 hook ls: nothing on yet -> 0, empty" 0 '' "$C" "$WC" webchat hook ls
c "37.1 ... (empty)" [ -z "$OUT" ]
xt "37.1 add -b: the name is the file's name, printed" 0 '^ok-b$' "$C" "$WC" webchat hook before_send add -b "$H/ok-b"
xt "37.1 add (notify) with --name" 0 '^n1$' "$C" "$WC" webchat hook before_send add --name n1 "$H/rec-no"
xt "37.1 hook ls: event TAB count" 0 "^before_send${TAB}2\$" "$C" "$WC" webchat hook ls
xt "37.1 hook ls -a: event, name, kind, target a line" 0 '' "$C" "$WC" webchat hook ls -a
c "37.1 ... both lines" bash -c 'printf "%s\n" "$0" | grep -qxF "before_send${1}ok-b${1}blockable${1}$2/ok-b" && printf "%s\n" "$0" | grep -qxF "before_send${1}n1${1}notify${1}$2/rec-no"' "$OUT" "$TAB" "$H"
xt "37.1 hook before_send ls: name, kind, target" 0 "^ok-b${TAB}blockable${TAB}$H/ok-b" "$C" "$WC" webchat hook before_send ls
xt "37.1 the same name again -> 1" 1 'already on before_send' "$C" "$WC" webchat hook before_send add -b "$H/ok-b"
xt "37.1 a relative target -> 2" 2 'absolute' "$C" "$WC" webchat hook before_send add -b rec
c "37.1 the file W/webchat/hooks.json is there" [ -s "$WC/webchat/hooks.json" ]
xt "37.1 rm n1 -> 0" 0 '' "$C" "$WC" webchat hook before_send rm n1
xt "37.1 rm n1 again -> 1" 1 'no hook "n1"' "$C" "$WC" webchat hook before_send rm n1
xt "37.1 hook ls: one left" 0 "^before_send${TAB}1\$" "$C" "$WC" webchat hook ls

# ----- 2: -b returning 0 -> sent as before -----
J0=$(njobs)
IN='first, SECRET37' xt "37.2 -b returns 0 (and prints): the send goes -> 0" 0 '^turn 1 on ' "$C" "$WC" webchat send --new
c "37.2 ... the page got it" [ "$(njobs)" = "$((J0 + 1))" ]
"$C" "$WC" webchat hook before_send rm ok-b > /dev/null

# ----- 3: -b returning 1 -> 5 -----
xt "37.3 add no-b" 0 '^no-b$' "$C" "$WC" webchat hook before_send add -b "$H/no-b"
J0=$(njobs); N37=$(nconv)
IN='blocked SECRET37' xt "37.3 -b returns 1: send -> 5, the hook's name and its reason" 5 "^webchat $WC: blocked by before_send hook no-b: no-b: not now" "$C" "$WC" webchat send --session "$CB"
c "37.3 ... the page got nothing" [ "$(njobs)" = "$J0" ]
c "37.3 ... not in the queue (queue line 1 is running 0/1 waiting 0)" [ "$("$C" "$WC" webchat queue | head -1)" = "running 0/1 waiting 0" ]
IN='blocked too' xt "37.3 ... --new: 5 too, and no session made" 5 'blocked by before_send hook no-b' "$C" "$WC" webchat send --new
c "37.3 ... (ls has as many as before: no id lost to it)" [ "$(nconv)" = "$N37" ]
"$C" "$WC" webchat hook before_send rm no-b > /dev/null

# ----- 4: the event JSON: four keys, no words -----
rm -f "$H/ev"
"$C" "$WC" webchat hook before_send add "$H/rec" > /dev/null
IN='the words SECRET37' x "$C" "$WC" webchat send --session "$CE" --from alice
IN='你好' x "$C" "$WC" webchat send
IN='new one' x "$C" "$WC" webchat send --new --from bob
IN='gone after' x "$C" "$WC" webchat send --throwaway
c "37.4 four events seen" waitfor '[ "$(grep -c . "$H/ev")" = 4 ]' 100
c "37.4 ... exactly the keys webchat, from, session, chars; webchat is W's root, from as given, chars is the count; session is the id given with --session, else null (rule 12)" python3 -c '
import json,sys
a,b,c,d=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]
assert sorted(a)==sorted(b)==sorted(c)==sorted(d)==["chars","from","session","webchat"], (a,b)
assert a["webchat"]==sys.argv[2] and a["from"]=="alice" and a["session"]==sys.argv[3] and a["chars"]==len("the words SECRET37"), a
assert b["from"]=="-" and b["session"] is None and b["chars"]==2, b
assert c["from"]=="bob" and c["session"] is None and d["session"] is None, (c,d)' "$H/ev" "$WC" "$CE"
c "37.4 ... no word of the message in it" bash -c '! grep -q -e SECRET37 -e 你好 "$0"' "$H/ev"
"$C" "$WC" webchat hook before_send rm rec > /dev/null

# ----- 5: not -b: called, never blocks -----
rm -f "$H/ev-n"
"$C" "$WC" webchat hook before_send add "$H/rec-no" > /dev/null
IN='notify' xt "37.5 a hook without -b that exits 1: the send goes -> 0" 0 '^turn ' "$C" "$WC" webchat send --session "$CE"
c "37.5 ... and it was called" waitfor '[ "$(grep -c . "$H/ev-n" 2>/dev/null)" = 1 ]' 100
"$C" "$WC" webchat hook before_send rm rec-no > /dev/null

# ----- 6: a hook that cannot be started: let it through, one warning line -----
"$C" "$WC" webchat hook before_send add -b "$H/gone-soon" > /dev/null; rm -f "$H/gone-soon"
IN='hook gone' xt "37.6 a blockable hook whose file is gone: the send goes -> 0" 0 '^turn ' "$C" "$WC" webchat send --session "$CE"
c "37.6 ... W/log has one warning line about it" bash -c '[ "$(grep -c "before_send hook gone-soon could not be started" "$0/log")" = 1 ]' "$WC"
c "37.6 ... in the proc'"'"'s log form (time, webchat:)" bash -c 'grep "gone-soon could not" "$0/log" | grep -qE "^$1 webchat: "' "$WC" "$TS"
"$C" "$WC" webchat hook before_send rm gone-soon > /dev/null

# ----- 7: another event -----
xt "37.7 an event that is not there -> non-0, before_send listed" 1 'before_send' "$C" "$WC" webchat hook before_call add -b "$H/no-b"
xt "37.7 ... ls on it too" 1 'before_send' "$C" "$WC" webchat hook before_call ls
xt "37.7 ... a bad event id -> 2" 2 'bad event id' "$C" "$WC" webchat hook 'a b' ls
xt "37.7 ... hook ls still empty" 0 '' "$C" "$WC" webchat hook ls
c "37.7 ... (empty)" [ -z "$OUT" ]

# ----- 8: stop and start again -----
"$C" "$WC" webchat hook before_send add -b "$H/no-b" > /dev/null
"$C" "$WC" webchat hook before_send add --name keep "$H/rec" > /dev/null
wcstop; wcstart "$ID37"
c "37.8 started again: the hooks are still on" waitfor '[ "$("$C" "$WC" webchat hook ls 2>/dev/null)" = "before_send${TAB}2" ]' 100
waitfor '[ "$(st1)" = idle ]' 200
J0=$(njobs)
IN='after restart' xt "37.8 ... and no-b still blocks -> 5" 5 'blocked by before_send hook no-b' "$C" "$WC" webchat send --session "$CE"
c "37.8 ... the page got nothing" [ "$(njobs)" = "$J0" ]
"$C" "$WC" webchat hook before_send rm no-b > /dev/null; "$C" "$WC" webchat hook before_send rm keep > /dev/null

# ----- 9: maigpt-1209/only-from-hook -----
xt "37.9 add only-from-hook -b" 0 '^only-from-hook$' "$C" "$WC" webchat hook before_send add -b "$H/only-from-hook"
IN='as good' xt "37.9 --from good (a line of the .allow file) -> 0" 0 '^turn ' "$C" "$WC" webchat send --session "$CE" --from good
IN='as bad' xt "37.9 --from bad -> 5, the hook's own words" 5 'blocked by before_send hook only-from-hook: only-from-hook: "bad" may not use MaiGPT' "$C" "$WC" webchat send --session "$CE" --from bad
IN='no from' xt "37.9 no --from (-) -> 5" 5 'blocked by before_send hook only-from-hook' "$C" "$WC" webchat send --session "$CE"
"$C" "$WC" webchat hook before_send rm only-from-hook > /dev/null

# ----- 3b: a blocked send is not counted in max_sends; 12.hook: features without hook -> 2 -----
S37B=$W/s37b; wcsrc "$S37B" '{"port": 0, "running": 1, "gap": 0, "timeout": 30, "max_sends": 1, "features": ["hook"], "gone": 3}'
wcstop; kill "$FP" 2>/dev/null; wcup "$S37B"; fpup fp37b
waitfor '[ "$(st1)" = idle ]' 100
"$C" "$WC" webchat hook before_send add -b "$H/no-b" > /dev/null
IN='a' xt "37.3 max_sends 1, a blocked send first -> 5" 5 'blocked by before_send hook no-b' "$C" "$WC" webchat send
IN='b' xt "37.3 ... again -> 5, not 1 (it used none of the budget)" 5 'blocked by before_send' "$C" "$WC" webchat send
"$C" "$WC" webchat hook before_send rm no-b > /dev/null
IN='c' xt "37.3 ... the hook off: the one send of the budget goes -> 0" 0 '^turn ' "$C" "$WC" webchat send
IN='d' xt "37.3 ... the next -> 1, the budget is used up" 1 'send budget used up' "$C" "$WC" webchat send
wcstop; kill "$FP" 2>/dev/null
S37C=$W/s37c; wcsrc "$S37C" '{"port": 0, "running": 1, "gap": 0, "timeout": 30, "features": ["rm"], "gone": 3}'
wcup "$S37C"
xt "37.10 features without hook: hook ls -> 2, says there is none" 2 "^webchat $WC: this webchat proc has no hook" "$C" "$WC" webchat hook ls
xt "37.10 ... hook before_send add -> 2" 2 'has no hook' "$C" "$WC" webchat hook before_send add -b "$H/no-b"
c "37.10 ... nothing written (no W/webchat/hooks.json)" [ ! -e "$WC/webchat/hooks.json" ]
wcstop
c "37.11 W/log of the section 37 ones: no word of a message" bash -c '! grep -q SECRET37 "$0/log" "$1/log"' "$K/kernel/procs/$ID37" "$WC"
