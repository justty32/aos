# tests/34l-mail-kept-surrogate.sh: run.sh section 34l (task 010 exp1, item 2): a letter with a lone surrogate (JSON "\ud800" with no pair) already in the mailbox of save.json from before -- the agent still starts, mail ls lists it, mail show reads it (U+FFFD in place of each lone surrogate, in a key too), read without --keep it is gone as usual, the other letters are untouched; and a good save.json (CJK, emoji raw and as an escaped pair, nested fields, numbers) is read back exactly as it was, nothing in it changed. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34l. a lone surrogate already in the mailbox (save.json from before); a good save.json read back exactly"
k34() { I34=$1; "$C" "$K" kernel kill "$I34" > /dev/null; waitfor 'lsl "$K" "$I34${TAB}stopped${TAB}$S"' 100; }      # k34 ID: stop it, wait until stopped
s34() { P34=$2; "$C" "$K" kernel start "$1" > /dev/null; waitfor '[ -S "$P34/.sock" ]' 200; }                      # s34 ID PROC: start it, wait for its .sock
# the good letters, written into save.json as given (ensure_ascii as given), kept in $W/k34good.json to compare with
cat > "$W/k34mk.py" << 'EOF'
import json, sys
path, ascii_only, bad = sys.argv[1], sys.argv[2] == 'ascii', sys.argv[3] == 'bad'
good = [{'n': 1, 'dir': 'in', 'seen': False, 'letter': {'id': 7, 'from': '/f/k34', 'to': '/y', 'at': 't', 'status': 'DONE',
         'title': 'good 中文 \U0001F600 one', 'text': 'line 1\né \U0001F680 \\ud800 as text\n',
         'x': {'y': [1, 1.5, -0.0, 1e300, None, True, '​\U0001F600'], '\U0001F600k': 'v'}, 'topic': 't34'}},
        {'n': 3, 'dir': 'out', 'seen': False, 'letter': {'id': 3, 'from': '/me', 'to': '/f/k34', 'at': 't', 'status': 'DONE',
         'title': 'sent \U0001F600'}},
        {'n': 4, 'dir': 'in', 'seen': True, 'letter': {'id': 9, 'from': '/f/k34', 'to': '/y', 'at': 't', 'status': 'INFO',
         'title': 'seen one'}}]
box = list(good)
if bad:
    box.insert(1, {'n': 2, 'dir': 'in', 'seen': False, 'letter': {'id': 8, 'from': '/f/k34', 'to': '/y', 'at': 't',
                   'status': 'DONE', 'title': 'bad \ud800 one', 'text': 'a \udfff b 😀 c', '\udc00k': ['\ud800']}})
d = json.load(open(path, encoding='utf-8'))
d['mail'] = {'next': 10, 'box': box}
d['system'] = 'sys \U0001F600 中'
open(path, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=ascii_only))
json.dump({'mail': {'next': 10, 'box': good}, 'system': d['system']}, open(sys.argv[4], 'w'))
EOF
# same JSON value, and the same once written out (so -0.0 vs 0, 1 vs 1.0, key order, every character count)
same34() { python3 -c 'import json, sys
a, b = json.loads(sys.argv[1]), json.loads(sys.argv[2])
sys.exit(0 if a == b and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) else 1)' "$1" "$2"; }
gl34() { python3 -c 'import json, sys; g = json.load(open(sys.argv[1]))["mail"]["box"]; print(json.dumps(next(r for r in g if r["n"] == int(sys.argv[2]))["letter"]))' "$W/k34good.json" "$1"; }
# 1. a lone surrogate in a letter kept from before
newagent; R34=$P; RI34=$ID; waitfor '[ -S "$R34/.sock" ]' 200; k34 "$RI34"
python3 "$W/k34mk.py" "$R34/agent/save.json" ascii bad "$W/k34good.json"
c "34l.1 save.json holds a letter with lone surrogates (\\ud800, \\udfff, one in a key) as JSON escapes" grep -q 'bad \\ud800 one' "$R34/agent/save.json"
NL34=$(wc -l < "$R34/log"); s34 "$RI34" "$R34"
xt "34l.1 ... the agent starts: mail ls answers, the letter listed with U+FFFD in its title" 0 "^2${TAB}in${TAB}new${TAB}DONE${TAB}/f/k34${TAB}t${TAB}bad � one\$" "$C" "$R34" agent mail ls -a
c "34l.1 ... its state is running, no traceback in X/log" bash -c '[ "$(head -1 "$0/state")" = running ] && ! tail -n +$(($1 + 1)) "$0/log" | grep -q Traceback' "$R34" "$NL34"
c "34l.1 ... the other letters listed as they were" bash -c 'o=$("$0" "$1" agent mail ls -a | cut -f1-3,7 | tr "\t" " ") && [ "$o" = "1 in new good 中文 😀 one
2 in new bad � one
3 out - sent 😀
4 in seen seen one" ]' "$C" "$R34"
xt "34l.1 ... mail show --keep reads it: U+FFFD for each lone surrogate, the good pair kept as one emoji" 0 '^text: a � b 😀 c$' "$C" "$R34" agent mail show --keep 2
xt "34l.1 ... mail show -j --keep: valid JSON, the key with U+FFFD too" 0 '"�k": \["�"\]' "$C" "$R34" agent mail show -j --keep 2
c "34l.1 ... (that JSON is UTF-8 that python reads)" python3 -c 'import json, sys; d = json.loads(sys.argv[1]); sys.exit(0 if d["title"] == "bad � one" else 1)' "$OUT"
xt "34l.1 ... mail show without --keep reads it" 0 '^title: bad � one$' "$C" "$R34" agent mail show 2
xt "34l.1 ... then it is gone, as any letter read" E1 'no letter 2 in this mailbox' "$C" "$R34" agent mail show 2
x "$C" "$R34" agent mail show -j --keep 1
c "34l.1 ... letter 1 is exactly as it was (every field, every character)" same34 "$OUT" "$(gl34 1)"
k34 "$RI34"
c "34l.1 ... save.json written when it stopped: UTF-8, no lone surrogate, letter 2 gone, the others exactly as they were" python3 -c 'import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); g = json.load(open(sys.argv[2]))
d["mail"]["box"] = [dict(r, seen=False) if r["n"] == 1 else r for r in d["mail"]["box"]]
sys.exit(0 if d["mail"] == g["mail"] and d["system"] == g["system"] else 1)' "$R34/agent/save.json" "$W/k34good.json"
s34 "$RI34" "$R34"
xt "34l.1 ... up again: the mailbox as it was left" 0 "^1${TAB}in${TAB}seen${TAB}DONE" "$C" "$R34" agent mail ls -a
k34 "$RI34"
# 2. a good save.json is read back exactly: written raw (UTF-8), and written with every non-ASCII character as an escape
for m in utf8 ascii; do
  newagent; R34=$P; RI34=$ID; waitfor '[ -S "$R34/.sock" ]' 200; k34 "$RI34"
  python3 "$W/k34mk.py" "$R34/agent/save.json" "$m" good "$W/k34good.json"
  s34 "$RI34" "$R34"
  x "$C" "$R34" agent mail ls -a -j
  c "34l.2 a good save.json ($m): mail ls -j gives each letter exactly as kept" python3 -c 'import json, sys
g = json.load(open(sys.argv[2]))["mail"]["box"]
o = [json.loads(l) for l in sys.argv[1].splitlines()]
want = [dict(r["letter"], n=r["n"], dir=r["dir"], seen=r["seen"] if r["dir"] == "in" else None) for r in g]
sys.exit(0 if o == want and [json.dumps(a, sort_keys=True) for a in o] == [json.dumps(a, sort_keys=True) for a in want] else 1)' "$OUT" "$W/k34good.json"
  x "$C" "$R34" agent mail show -j --keep 1
  c "34l.2 ... ($m) mail show -j: letter 1 exactly as kept" same34 "$OUT" "$(gl34 1)"
  xt "34l.2 ... ($m) mail show: the text as kept (a \\\\ud800 typed as text stays text)" 0 '^text: line 1$' "$C" "$R34" agent mail show --keep 1
  c "34l.2 ... ($m) (that line)" has 'é 🚀 \ud800 as text'
  k34 "$RI34"
  c "34l.2 ... ($m) save.json written when it stopped: the mail and the system prompt exactly as they were" python3 -c 'import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8")); g = json.load(open(sys.argv[2]))
d["mail"]["box"] = [dict(r, seen=False) if r["n"] == 1 else r for r in d["mail"]["box"]]
sys.exit(0 if d["mail"] == g["mail"] and d["system"] == g["system"] and json.dumps(d["mail"], sort_keys=True) == json.dumps(g["mail"], sort_keys=True) else 1)' "$R34/agent/save.json" "$W/k34good.json"
done
