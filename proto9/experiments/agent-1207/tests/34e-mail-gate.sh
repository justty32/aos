# tests/34e-mail-gate.sh: run.sh section 34e (12-12, user paragraphs 472, 473, task 004 layer 1): builtin/mail_gate, a notify hook on new_mail and status in place of mail_notify -- with no rules file an idle agent hears mail_notify's very words; letters that come while it is busy are told in one summary when it turns idle (a letter read meanwhile is left out, nothing is said twice, nothing when there is nothing unread); drop never told (mail ls still has it), now told while busy; a rules file that is not right counts as none (logged once, nothing lost); the rules file in the source folder (S/agent/mail-gate.json) and the summary of "unread" at start. 34e.10-16 (line alt-door-1212): the mail door X/agent/mail/door/ -- what is in it, letters in through it, every other call refused (and logged, not too often), a letter too big, fields that are paths, the spool read as input nobody vouches for, the old spool still taken in, the sending side's order, a root over 107 bytes. Sourced by run.sh in order (the number is 34e because run-webchat.sh sources 35-49). Not a script of its own.
echo; echo "# 34e. mail_gate: the notify hook that holds mail while the agent is busy (task 004 layer 1)"
G34=$ME/builtin/mail_gate; : > "$W/mark34e.log"; : > "$W/rec34e.log"
cat > "$W/h/zmark34e" <<EOF
#!/bin/sh
# zmark34e: notify hook hung after mail_gate (the hooks of one agent run one at a time): "<AOS_HOOK_EVENT> <event JSON>" to $W/mark34e.log
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/mark34e.log"
EOF
cat > "$W/h/rec34e" <<EOF
#!/bin/sh
# rec34e: before_received -b that lets everything through and records {"status": line 1 of the agent's status then, "text", "from"} in $W/rec34e.log
exec python3 -c 'import json, sys
e = json.load(sys.stdin)
s = open(e["agent"] + "/agent/status").readline().strip()
open(sys.argv[1], "a").write(json.dumps({"agent": e["agent"], "status": s, "text": e.get("text"), "from": e.get("from")}) + "\n")' "$W/rec34e.log"
EOF
cat > "$W/h/gate34e" <<EOF
#!/bin/sh
# gate34e: mail_gate with its rules file named by AOS_MAIL_GATE_RULES
AOS_MAIL_GATE_RULES=$W/rules34e.json exec "$G34"
EOF
chmod +x "$W/h/zmark34e" "$W/h/rec34e" "$W/h/gate34e"
let34() { printf '{"id": 1, "from": "%s", "to": "/x", "at": "2026-12-12T00:00:00Z", "status": "%s", "title": "%s"%s}' "$1" "$2" "$3" "${4:+, \"topic\": \"$4\"}"; }
put34() { local r=$1; shift; IN=$(let34 "$@") x "$CX" "$r/agent/mail" put; }      # put34 ROOT FROM STATUS TITLE [TOPIC]
hj34() { "$C" "$1" agent history ls -a -j 2>/dev/null | python3 -c 'import json,sys; L=[json.loads(l) for l in sys.stdin]; M=[e for e in L if str(e.get("text", "")).startswith("[mail]")]; sys.exit(0 if eval(sys.argv[1]) else 1)' "$2"; }   # hj34 ROOT PY-EXPR over L = the history, M = its [mail] entries
m34() { "$C" "$1" agent history ls -a -j 2>/dev/null | python3 -c 'import json,sys; [print(e.get("from"), e["text"]) for e in map(json.loads, sys.stdin) if str(e.get("text", "")).startswith("[mail]")]'; }   # m34 ROOT: "<from> <text>" of each [mail] entry
rec34() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/rec34e.log" "$1"; }
nm34() { grep -c "^$2 {.*\"agent\": \"$1\"${3:+.*$3}" "$W/mark34e.log"; }    # nm34 ROOT EVENT [ERE]: how many times the marker hook ran
idle34() { waitfor "[ \"\$(nm34 '$1' status '\"to\": \"idle\"')\" -gt $2 ]" 200; }      # idle34 ROOT N: the status hooks ran on more than N turns to idle
gate34() { "$C" "$1" agent hook new_mail add "${2:-$G34}" >/dev/null; "$C" "$1" agent hook status add "${2:-$G34}" >/dev/null
  "$C" "$1" agent hook new_mail add "$W/h/zmark34e" >/dev/null; "$C" "$1" agent hook status add "$W/h/zmark34e" >/dev/null; }
RD34='Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.'

# --- no rules file: the same words as mail_notify ---
newagent; R34=$P; newagent; A34=$P
"$C" "$A34" agent hook new_mail rm mail_notify >/dev/null; gate34 "$A34"
xt "34e.1 mail_gate on new_mail and status (in place of mail_notify)" 0 "^mail_gate${TAB}notify${TAB}$G34\$" "$C" "$A34" agent hook new_mail ls
c "34e.1 ... on status too" bash -c '"$0" "$1" agent hook status ls | grep -qx "mail_gate${2}notify${2}$3"' "$C" "$A34" "$TAB" "$G34"
F34=/r/run/main/kernel/procs/repo-aos/kernel/procs/main
put34 "$R34" "$F34" REQUEST 'same words' dept-1212; put34 "$A34" "$F34" REQUEST 'same words' dept-1212
c "34e.1 no rules file, idle: told at once, mail_notify's very words and --from (the sender)" waitfor "hj34 '$A34' 'len(M) == 1 and M[0].get(\"from\") == \"$F34\" and M[0][\"text\"] == \"[mail] 1 new: #1 REQUEST from main/repo-aos/main ($F34) [dept-1212]: same words. $RD34\"'" 100
c "34e.1 ... the same entry as mail_notify gives the agent next to it" waitfor "[ -n \"\$(m34 '$A34')\" ] && [ \"\$(m34 '$A34')\" = \"\$(m34 '$R34')\" ]" 100
idle34 "$A34" 0
c "34e.1 ... its round over, idle: no summary (the one unread letter was told already)" hj34 "$A34" 'len(M) == 1'
"$C" "$A34" agent mail show 1 >/dev/null; N=$(nm34 "$A34" status '"to": "idle"')
"$C" "$A34" agent say just a round >/dev/null; idle34 "$A34" "$N"
c "34e.2 nothing unread, busy -> idle: nothing said" hj34 "$A34" 'len(M) == 1'

# --- busy: held, one summary at idle; one read meanwhile is left out ---
N=$(nm34 "$A34" status '"to": "idle"'); NM=$(nm34 "$A34" new_mail)
"$C" "$A34" agent say slow 5 busy now >/dev/null; waitfor '[ "$(ast "$A34")" = busy ]'
put34 "$A34" /a/alpha REQUEST 'first held'; put34 "$A34" /b/beta DONE 'read meanwhile'; put34 "$A34" /c/gamma PROGRESS 'second held' topic-x
waitfor "[ \"\$(nm34 '$A34' new_mail)\" -ge $((NM + 3)) ]" 100
c "34e.3 three letters while busy (the hooks ran while it was still busy)" [ "$(ast "$A34")" = busy ]
c "34e.3 ... none told while busy" hj34 "$A34" 'len(M) == 1'
xt "34e.3 ... one of them read while busy" 0 'read meanwhile' "$C" "$A34" agent mail show 3
c "34e.3 turned idle: one summary, the two still unread, the read one left out" waitfor "hj34 '$A34' 'len(M) == 2 and M[1][\"text\"] == \"[mail] 2 unread: #2 REQUEST from a/alpha (/a/alpha): first held; #4 PROGRESS from c/gamma (/c/gamma) [topic-x]: second held. Read: mail show <n>\"'" 200
c "34e.3 ... --from the agent itself (two senders)" hj34 "$A34" "M[1].get('from') == '$A34'"
idle34 "$A34" $((N + 1)); waitfor '[ "$(ast "$A34")" = idle ]' 100
c "34e.3 ... the summary's own round over, idle again: not said again" hj34 "$A34" 'len(M) == 2'
xt "34e.3 ... the two are still in the mailbox, new" 0 "^2${TAB}in${TAB}new${TAB}.*${TAB}4${TAB}in${TAB}new${TAB}" bash -c '"$0" "$1" agent mail ls --new | tr "\n" "\t"' "$C" "$A34"

# --- rules (AOS_MAIL_GATE_RULES): drop, now, hold ---
cat > "$W/rules34e.json" <<'EOF'
{"rules": [
  {"from": "*/thinking-recorder", "status": "DONE", "do": "drop"},
  {"status": ["BLOCKED", "NEEDS-USER", "FAILED"], "do": "now"},
  {"title": "urgent*", "do": "now"}
], "default": "hold"}
EOF
newagent; B34=$P
"$C" "$B34" agent hook new_mail rm mail_notify >/dev/null; gate34 "$B34" "$W/h/gate34e"
"$C" "$B34" agent hook before_received add -b "$W/h/rec34e" >/dev/null
TR=/r/kernel/procs/thinking-recorder
put34 "$B34" "$TR" DONE 'recorded'; waitfor "[ \"\$(nm34 '$B34' new_mail)\" -ge 1 ]" 100
c "34e.4 drop (from glob + status): not told" hj34 "$B34" 'len(M) == 0'
xt "34e.4 ... but mail ls has it" 0 "^1${TAB}in${TAB}new${TAB}DONE${TAB}$TR${TAB}" "$C" "$B34" agent mail ls --new
N=$(nm34 "$B34" status '"to": "idle"')
"$C" "$B34" agent say slow 5 busy now >/dev/null; waitfor '[ "$(ast "$B34")" = busy ]'
put34 "$B34" /a/alpha REQUEST 'plain one'; put34 "$B34" /b/beta BLOCKED 'stuck'; put34 "$B34" /c/gamma REQUEST 'urgent fix'; put34 "$B34" "$TR" DONE 'recorded again'
waitfor "[ \"\$(nm34 '$B34' new_mail)\" -ge 5 ]" 100
c "34e.5 now (status in a list): told at once though busy, mail_notify's words" rec34 "any(e['agent'] == '$B34' and e['status'] == 'busy' and e['from'] == '/b/beta' and e['text'] == '[mail] 1 new: #3 BLOCKED from b/beta (/b/beta): stuck. $RD34' for e in L)"
c "34e.5 now (title glob): told at once though busy" rec34 "any(e['agent'] == '$B34' and e['status'] == 'busy' and e['text'] == '[mail] 1 new: #4 REQUEST from c/gamma (/c/gamma): urgent fix. $RD34' for e in L)"
c "34e.5 ... (it was still busy then)" [ "$(ast "$B34")" = busy ]
c "34e.5 turned idle: the summary has only the held one (not the drops, not the ones told)" waitfor "hj34 '$B34' 'any(e[\"text\"] == \"[mail] 1 unread: #2 REQUEST from a/alpha (/a/alpha): plain one. Read: mail show <n>\" and e.get(\"from\") == \"/a/alpha\" for e in M)'" 200
idle34 "$B34" $((N + 1)); waitfor '[ "$(ast "$B34")" = idle ]' 100
c "34e.5 ... three [mail] entries in all; the drops (#1, #5) in none of them" hj34 "$B34" 'len(M) == 3 and not any("#1 " in e["text"] or "#5 " in e["text"] for e in M)'
c "34e.5 ... nor ever said (before_received saw no #1, #5)" rec34 "not any(e['agent'] == '$B34' and ('#1 ' in e['text'] or '#5 ' in e['text']) for e in L)"
xt "34e.5 ... mail ls --new still has the drops" 0 "^1${TAB}in${TAB}new${TAB}.*${TAB}5${TAB}in${TAB}new${TAB}DONE${TAB}$TR${TAB}" bash -c '"$0" "$1" agent mail ls --new | tr "\n" "\t"' "$C" "$B34"
"$C" "$B34" agent mail show 1 >/dev/null; "$C" "$B34" agent mail show 5 >/dev/null

# --- a rules file that is not right: as if there were none, said once in X/log, nothing lost ---
echo 'not json {' > "$W/rules34e.json"; N=$(nm34 "$B34" status '"to": "idle"')
put34 "$B34" "$TR" DONE 'with broken rules'
c "34e.6 rules file not JSON: told all the same (as hold; the drop rule is gone with it)" waitfor "hj34 '$B34' 'M[-1][\"text\"] == \"[mail] 1 new: #6 DONE from r/thinking-recorder ($TR): with broken rules. $RD34\"'" 100
c "34e.6 ... one English line in X/log" waitfor "[ \"\$(grep -cE '^$TS mail_gate: rules file $W/rules34e.json is not right \\(.*\\); telling every letter as \"hold\"\$' '$B34/log')\" = 1 ]"
idle34 "$B34" "$N"; put34 "$B34" /a/alpha REQUEST 'again broken'
c "34e.6 ... the next letter told too" waitfor "hj34 '$B34' 'M[-1][\"text\"].startswith(\"[mail] 1 new: #7 REQUEST from a/alpha (/a/alpha): again broken. \")'" 100
c "34e.6 ... the same problem is not logged again" [ "$(grep -c 'mail_gate: ' "$B34/log")" = 1 ]
idle34 "$B34" $((N + 1)); waitfor '[ "$(ast "$B34")" = idle ]' 100
echo '{"rules": [{"status": 5, "do": "now"}]}' > "$W/rules34e.json"; N=$(nm34 "$B34" status '"to": "idle"'); NM=$(nm34 "$B34" new_mail)
"$C" "$B34" agent say slow 5 busy now >/dev/null; waitfor '[ "$(ast "$B34")" = busy ]'
put34 "$B34" /b/beta FAILED 'held with bad rules'; waitfor "[ \"\$(nm34 '$B34' new_mail)\" -gt $NM ]" 100
c "34e.7 a rule of the wrong type: the whole file counts as none (FAILED is held, not now)" rec34 "not any('#8 ' in e['text'] for e in L)"
c "34e.7 ... a second log line (a new problem)" grep -qE "^$TS mail_gate: rules file $W/rules34e.json is not right \(rule 1: \"status\" is not a string or a list of strings\); telling every letter as \"hold\"\$" "$B34/log"
c "34e.7 ... not lost: in the summary at idle (alone: #2, #6, #7 were told already)" waitfor "hj34 '$B34' 'M[-1][\"text\"] == \"[mail] 1 unread: #8 FAILED from b/beta (/b/beta): held with bad rules. Read: mail show <n>\"'" 200
idle34 "$B34" $((N + 1)); waitfor '[ "$(ast "$B34")" = idle ]' 100

# --- the rules file in the source folder (S/agent/mail-gate.json), hung by the source; "unread" at start ---
S34=$W/src34e; mkdir -p "$S34/agent/hooks/new_mail/notify" "$S34/agent/hooks/status/notify"; ln -s "$ME/agent-src" "$S34/.exec"
echo "$ME/fake-llm" > "$S34/agent/llm"; ln -s "$G34" "$S34/agent/hooks/new_mail/notify/mail_gate"; ln -s "$G34" "$S34/agent/hooks/status/notify/mail_gate"
echo '{"rules": [{"topic": ["quotes", "minutes"], "do": "drop"}]}' > "$S34/agent/mail-gate.json"
newagent "$S34"; C34=$P; I34=$ID; "$C" "$C34" agent hook new_mail add "$W/h/zmark34e" >/dev/null
xt "34e.8 a source hangs mail_gate (S/agent/hooks/new_mail/notify/mail_gate)" 0 "^mail_gate${TAB}notify${TAB}$S34/agent/hooks/new_mail/notify/mail_gate\$" "$C" "$C34" agent hook new_mail ls
put34 "$C34" /q/recorder DONE 'a quote' quotes; put34 "$C34" /a/alpha REQUEST 'not a quote' other
c "34e.8 S/agent/mail-gate.json (found through X src): topic in the list dropped, the other told" waitfor "hj34 '$C34' 'len(M) == 1 and M[0][\"text\"] == \"[mail] 1 new: #2 REQUEST from a/alpha (/a/alpha) [other]: not a quote. $RD34\"'" 100
c "34e.8 ... (after both hooks ran)" waitfor "[ \"\$(nm34 '$C34' new_mail)\" -ge 2 ]" 100
c "34e.8 ... still only the one" hj34 "$C34" 'len(M) == 1'
waitfor '[ "$(ast "$C34")" = idle ]' 100
"$C" "$K" kernel kill "$I34" >/dev/null; waitfor 'lsl "$K" "$I34${TAB}stopped${TAB}$S34"' 100; "$C" "$K" kernel start "$I34" >/dev/null; waitfor '[ -S "$C34/.sock" ]'
c "34e.9 up again with both unread: the \"unread\" in one summary, the dropped one left out" waitfor "hj34 '$C34' 'len(M) == 2 and M[1][\"text\"] == \"[mail] 1 unread: #2 REQUEST from a/alpha (/a/alpha) [other]: not a quote. Read: mail show <n>\"'" 200
c "34e.9 ... the told list is kept under X/agent/" [ -f "$C34/agent/mail-gate-told.json" ]
waitfor '[ "$(ast "$C34")" = idle ]' 100

# --- the mail door (line alt-door-1212): X/agent/mail/door/ holds .exec, .sock, spool/ and takes letters only ---
echo; echo "# 34e.10. the mail door: X/agent/mail/door/ (.exec, .sock, spool/) takes one letter a call, nothing else"
newagent; RD=$P; RDI=$ID; DR=$RD/agent/mail/door; newagent; SD=$P
waitfor '[ -S "$DR/.sock" ]' 100
c "34e.10 the door holds .exec (a plain file, runnable), .sock (a socket), spool/ (a folder) and nothing else" bash -c '[ -f "$0/.exec" ] && [ ! -L "$0/.exec" ] && [ -x "$0/.exec" ] && [ -S "$0/.sock" ] && [ -d "$0/spool" ] && [ ! -L "$0/spool" ] && [ "$(ls -A "$0" | LC_ALL=C sort | tr "\n" " ")" = ".exec .sock spool " ]' "$DR"
c "34e.10 ... the .exec needs nothing outside the door (a zip of mail-door and what it imports)" bash -c 'python3 -c "import sys, zipfile; n = sorted(zipfile.ZipFile(sys.argv[1]).namelist()); sys.exit(0 if n == [\"__main__.py\", \"aosreq.py\", \"aoswire.py\", \"mailspool.py\"] else 1)" "$0"' "$DR/.exec"
xt "34e.10 mail send goes in through the door" 0 '^[0-9]+$' "$C" "$SD" agent mail send --to "$RD" --status REQUEST through the door
xt "34e.10 ... it is in the mailbox as any letter" 0 "^1${TAB}in${TAB}new${TAB}REQUEST${TAB}$SD${TAB}$TS${TAB}through the door\$" "$C" "$RD" agent mail ls
IN=$(let34 /d/direct DONE 'by the door exec' door-x) xt "34e.10 the door's .exec put -> 0, nothing on stdout" 0 '' "$CX" "$DR" put
xt "34e.10 ... numbered next, topic and all (the same put as ever)" 0 "^2${TAB}in${TAB}new${TAB}DONE${TAB}/d/direct${TAB}2026-12-12T00:00:00Z${TAB}by the door exec${TAB}door-x\$" "$C" "$RD" agent mail ls -n 1
IN=$(let34 /d/sock DONE 'by the sock') xt "34e.10 put on the door's .sock itself (aos req <door> put) -> 0" 0 '' "$C" "$DR" put
IN='[1]' xt "34e.10 ... a bad letter: refused as put refuses it -> 1" E1 'not taken: not a JSON object' "$C" "$DR" put
# only the door's path: every other call is refused, nothing done, one line in X/log
printf '#!/bin/sh\ntouch %s/evil-ran\n' "$W" > "$W/h/evil34"; chmod +x "$W/h/evil34"
for a in "agent tools add evil $W/h/evil34" "agent status" "agent history ls -a" "agent mail ls" "agent mail show 1" "ctl stop" "log" "src" "agent say hi" "put extra" "mail put"; do
  xt "34e.11 through the door: $a -> 2, refused, it takes letters only" E2 'is a mail door: it takes letters only .*Nothing was done' "$C" "$DR" $a
done
xt "34e.11 ... no tool evil on the agent" 0 '' "$C" "$RD" agent tools ls
c "34e.11 ... (not listed)" bash -c '! printf "%s\n" "$0" | grep -q evil' "$OUT"
c "34e.11 ... still running (ctl stop did nothing), the mailbox as it was" bash -c '[ "$("$0" "$1" agent mail ls | wc -l)" = 3 ] && [ -S "$1/.sock" ]' "$C" "$RD"
c "34e.11 ... X/log: one line a refused call: who (the pid), what (cut), no letter text" grep -qE "^$TS mail: the mail door refused a call that is not a letter from pid [0-9]+: \"agent tools add evil $W/h/evil34\"\$" "$RD/log"
c "34e.11 ... ten lines: agent mail ls and agent mail show are one call (agent mail) a minute; one only looking whether it answers (an empty call) is not logged" bash -c '[ "$(grep -c "mail door refused" "$0/log")" = 10 ]' "$RD"
for i in $(seq 30); do "$C" "$DR" agent tools add evil "$W/h/evil34" > /dev/null 2>&1; done
c "34e.11 ... the same refusal 30 times more within a minute: not logged again" [ "$(grep -c 'mail door refused .*"agent tools add evil' "$RD/log")" = 1 ]
AOS_AGENT_SELF=/claimed/root "$C" "$DR" agent hook ls > /dev/null 2>&1
c "34e.11 ... the root the caller says it is (its AOS_AGENT_SELF), its word only" grep -qE "^$TS mail: the mail door refused a call that is not a letter from pid [0-9]+ \\(which says it is /claimed/root\\): \"agent hook ls\"\$" "$RD/log"
for i in $(seq 40); do "$C" "$DR" "k$i" > /dev/null 2>&1; done
c "34e.11 ... 40 different ones: at most 20 lines of the door a minute in all" [ "$(grep -c 'mail door refused' "$RD/log")" -le 20 ]
c "34e.11 ... the tool never ran" [ ! -e "$W/evil-ran" ]
# a letter too big; fields that hold paths
python3 -c 'import json, sys; open(sys.argv[1], "w").write(json.dumps({"id": 1, "from": "/b/big", "to": "/x", "at": "t", "status": "DONE", "title": "big", "text": "x" * (1 << 20)}))' "$W/big34.json"
xt "34e.12 a letter over 1 MiB through the door -> 1, not taken" E1 'not taken: the letter is larger than 1048576 bytes' bash -c '"$0" "$1" put < "$2"' "$C" "$DR" "$W/big34.json"
xt "34e.12 ... through the door's .exec too -> 1" E1 'larger than 1048576 bytes' bash -c '"$0" "$1" put < "$2"' "$CX" "$DR" "$W/big34.json"
c "34e.12 ... (not in the mailbox)" bash -c '! "$0" "$1" agent mail ls -a | grep -q "/b/big"' "$C" "$RD"
python3 -c 'import sys; open(sys.argv[1], "w").write("[" * 200000)' "$W/deep34.json"
xt "34e.12 JSON nested 200000 deep through the door -> 1, not taken (no crash)" E1 'not taken: not JSON \(nested too deep\)' bash -c '"$0" "$1" put < "$2"' "$C" "$DR" "$W/deep34.json"
IN='{"id": "../../../escape34", "from": "../../escape34", "to": "'"$W"'/escape34/to", "at": "../escape34", "status": "DONE", "title": "../../escape34", "reply_to": "'"$W"'/escape34/rt", "topic": "../escape34", "text": "/etc/passwd"}' xt "34e.12 a letter whose fields are paths -> 0: taken as words" 0 '' "$C" "$DR" put
c "34e.12 ... nothing made where they point; in the mailbox only" bash -c '[ ! -e "$0/escape34" ] && [ ! -e "$1/agent/escape34" ] && [ ! -e "$1/escape34" ] && [ -z "$(ls -A "$2/spool")" ] && "$3" "$1" agent mail ls -n 1 | grep -q "escape34"' "$W" "$RD" "$DR" "$C"
# stopped: the door's spool, read as input nobody vouches for
"$C" "$K" kernel kill "$RDI" > /dev/null; waitfor 'lsl "$K" "$RDI${TAB}stopped${TAB}$S"' 100
xt "34e.13 stopped: send -> 0 through the door's .exec" 0 "^$RD is not running; the letter will be read when it starts\\.\$" "$C" "$SD" agent mail send --to "$RD" --status PROGRESS while stopped
c "34e.13 ... a sender that can write agent/mail/spool puts it there, as ever (door/spool is for one that sees only the door)" bash -c '[ "$(ls "$0/agent/mail/spool" | wc -l)" = 1 ] && [ -z "$(ls -A "$0/agent/mail/door/spool")" ] && [ ! -e "$0/agent/mail/door/.sock" ]' "$RD"
chmod a-w "$RD/agent/mail/spool"
IN=$(let34 /door/only DONE 'into the door spool') xt "34e.13 ... agent/mail/spool not writable (as for one shut in): into door/spool -> 0" 0 'is not running' "$CX" "$DR" put
chmod u+w "$RD/agent/mail/spool"
c "34e.13 ... (there)" [ "$(ls "$DR/spool" | wc -l)" = 1 ]
IN=$(let34 /old/exec DONE 'by the old exec') xt "34e.13 ... the old .exec puts it in agent/mail/spool, as before" 0 'is not running' "$CX" "$RD/agent/mail" put
c "34e.13 ... (there: two now)" [ "$(ls "$RD/agent/mail/spool" | wc -l)" = 2 ]
mkfifo "$RD/agent/mail/spool/00000000000000000005-fifo.json"
let34 /s/linked DONE 'through a link' > "$W/secret34.json"; ln -s "$W/secret34.json" "$DR/spool/00000000000000000001-link.json"
mkfifo "$DR/spool/00000000000000000002-fifo.json"; mkdir -p "$DR/spool/00000000000000000003-dir.json/sub"
python3 -c 'import sys; open(sys.argv[1], "w").write("{" + " " * (1 << 20) + "}")' "$DR/spool/00000000000000000004-big.json"
python3 -c 'import os, sys
for i in range(10000):
    open(os.path.join(sys.argv[1], "1%019d-junk.json" % i), "w").write("not a letter")' "$DR/spool"
cp "$W/deep34.json" "$DR/spool/00000000000000000006-deep.json"
let34 /s/good DONE 'good one among junk' > "$DR/spool/2000000000000000000-good.json"
printf 'x' > "$DR/spool/.old-tmp"; touch -d '2 hours ago' "$DR/spool/.old-tmp"; printf 'x' > "$DR/spool/.new-tmp"
NL=$(wc -l < "$RD/log"); T34=$(date +%s)
"$C" "$K" kernel start "$RDI" > /dev/null; waitfor '[ -S "$RD/.sock" ]' 400
c "34e.13 up again with a link, a FIFO, a folder, a file over 1 MiB, JSON nested too deep and 10000 junk files in the spool: no hang (within 20 s)" bash -c '[ -S "$0/.sock" ] && [ $(( $(date +%s) - $1 )) -le 20 ]' "$RD" "$T34"
xt "34e.13 ... the letters taken from both spools: the three put while stopped and the good one" 0 "while stopped.*into the door spool.*by the old exec.*good one among junk" bash -c '"$0" "$1" agent mail ls -a | tr "\n" " "' "$C" "$RD"
c "34e.13 ... the link not followed: not taken, the link gone, its target left" bash -c '! "$0" "$1" agent mail ls -a | grep -q "through a link" && [ ! -L "$2/spool/00000000000000000001-link.json" ] && [ -f "$3" ]' "$C" "$RD" "$DR" "$W/secret34.json"
c "34e.13 ... the FIFO, the big file and the junk gone; the folder with something in it left; the old temp file gone, the new one left" bash -c '[ "$(ls -A "$0/spool" | LC_ALL=C sort | tr "\n" " ")" = ".new-tmp 00000000000000000003-dir.json " ]' "$DR"
c "34e.13 ... X/log: why, a line a kind of trouble (not 10000 lines), no name of a file" bash -c 'l=$(tail -n +$(($1 + 1)) "$0/log" | grep " mail: "); printf "%s\n" "$l" | grep -q "mail: deleted a letter it could not read (not JSON)\$" && printf "%s\n" "$l" | grep -q "mail: spool: took away a symbolic link (not a letter; not followed, not read)\$" && printf "%s\n" "$l" | grep -q "mail: spool: took away a FIFO " && printf "%s\n" "$l" | grep -q "mail: spool: left a folder in it (not a letter; not empty, so not taken away)\$" && printf "%s\n" "$l" | grep -q "mail: deleted a letter it could not read (larger than 1048576 bytes)\$" && n=$(printf "%s\n" "$l" | wc -l) && [ "$n" -ge 5 ] && [ "$n" -le 8 ] && ! printf "%s\n" "$l" | grep -q "json"' "$RD" "$NL"
c "34e.13 ... agent/mail/spool read the same way (its FIFO taken away too)" [ -z "$(ls -A "$RD/agent/mail/spool")" ]
# an agent from before the door: no door yet, a letter left in its spool; started now: the door is made, nothing lost
"$C" "$K" kernel kill "$RDI" > /dev/null; waitfor 'lsl "$K" "$RDI${TAB}stopped${TAB}$S"' 100
rm -rf "$DR"; let34 /old/spool DONE 'left in an old spool' > "$RD/agent/mail/spool/00000000000000000009-old.json"
"$C" "$K" kernel start "$RDI" > /dev/null; waitfor '[ -S "$RD/.sock" ]' 200
xt "34e.14 an agent from before the door started again: the letter in its old spool is taken" 0 "left in an old spool" "$C" "$RD" agent mail ls -n 1
c "34e.14 ... and it has its door now" bash -c '[ -f "$0/.exec" ] && [ -S "$0/.sock" ] && [ -d "$0/spool" ]' "$DR"
# the sending side: door/.exec first, else the .exec (a receiver from before the door); a door that fails is not gone around
mkdir -p "$W/old34/agent/mail" "$W/both34/agent/mail/door"
printf '#!/bin/sh\ncat > /dev/null; echo "$0" >> %s/used34\n' "$W" > "$W/old34/agent/mail/.exec"; cp "$W/old34/agent/mail/.exec" "$W/both34/agent/mail/.exec"
cp "$W/old34/agent/mail/.exec" "$W/both34/agent/mail/door/.exec"; chmod +x "$W/old34/agent/mail/.exec" "$W/both34/agent/mail/.exec" "$W/both34/agent/mail/door/.exec"
xt "34e.15 send to a receiver with only agent/mail/.exec (from before the door) -> 0, through its .exec" 0 '^[0-9]+$' "$C" "$SD" agent mail send --to "$W/old34" --status DONE old one
xt "34e.15 send to a receiver with both -> 0" 0 '^[0-9]+$' "$C" "$SD" agent mail send --to "$W/both34" --status DONE both
c "34e.15 ... the door's .exec was run, not the old one" [ "$(cat "$W/used34")" = "$(printf '%s\n%s' "$W/old34/agent/mail/.exec" "$W/both34/agent/mail/door/.exec")" ]
printf '#!/bin/sh\necho no thanks; exit 1\n' > "$W/both34/agent/mail/door/.exec"
xt "34e.15 a door .exec that fails -> send fails (not tried through the .exec)" E1 'did not take the letter \(its put exited 1\)' "$C" "$SD" agent mail send --to "$W/both34" --status DONE refused
c "34e.15 ... (the .exec not run)" [ "$(wc -l < "$W/used34")" = 2 ]
# a root over 107 bytes: the door's .sock is reached all the same (through /proc/self/fd, as every .sock)
LD=$W/long34-$(printf 'd%.0s' $(seq 100)); ln -s "$RD" "$LD"
IN=$(let34 /l/long DONE 'by a long path') xt "34e.16 a root path over 107 bytes: the door's .exec put reaches its .sock -> 0" 0 '' "$CX" "$LD/agent/mail/door" put
xt "34e.16 ... taken" 0 "by a long path\$" "$C" "$RD" agent mail ls -n 1
