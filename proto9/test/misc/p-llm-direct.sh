#!/usr/bin/env bash
# p-llm-direct.sh: the four llms called directly (eca-llm, fake-llm, human-llm, webchat-llm): "system" and "text" strings only, pictures judged as opened.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-direct "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub" "$W/pic" "$W/run"
unset AOS_AGENT_SELF
# the CLIs are stubs: each keeps its argv and stdin, and answers with one JSON result
cat > "$W/stub/claude" <<EOP
#!/usr/bin/env python3
import json, sys
d = sys.stdin.read()
open("$W/seen", "a").write(" ".join(sys.argv[1:]).replace("\\n", " ") + "\\n" + d + "\\n")
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": "s"}))
EOP
cp "$W/stub/claude" "$W/stub/codex"; chmod +x "$W/stub/claude" "$W/stub/codex"
: > "$W/seen"
P=$W/pic
python3 - "$P" <<'EOP'
import os, struct, sys, zlib
d = sys.argv[1] + '/'
def png(more=b''):
    def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\0' * 4)) + chunk(b'IEND', b'') + more)
open(d + 'ok.png', 'wb').write(png())
open(d + 'big.png', 'wb').write(png(b'\0' * (5 << 20)))
open(d + 'five.png', 'wb').write(png(b'\0' * ((5 << 20) - 200)))
open(d + 'secret.png', 'w').write('SECRET-WORDS\n')
os.mkfifo(d + 'fifo')
EOP
declare -A PROG=([eca]="$H/lib/agent/eca/eca-llm claude" [codex]="$H/lib/agent/eca/eca-llm codex" [fake]="$H/lib/llm/fake-llm"
  [ack]="$H/lib/llm/human-llm --mode ack --desk $W/desk" [park]="$H/lib/llm/human-llm --mode park --desk $W/desk"
  [web]="$H/lib/agent/wca/webchat-llm $W/nope -t 5")
ok() { if [ "$1" = 0 ]; then pass=$((pass+1)); echo "PASS $2"; else fail=$((fail+1)); echo "FAIL $2"; printf '  rc=%s out=%s\n' "$RC" "$OUT" | head -5 | cut -c1-500; fi; }
call() { OUT=$(cd "$W/run" && printf '%s' "$2" | PATH=$W/stub:$PATH timeout 20 ${PROG[$1]} 2>&1); RC=$?; }
# no NAME WHO WANT-OUT... BODY(last): exit 2, one line with each fixed string, nothing at the CLI or on the desk
no() {
  local name=$1 who=$2 body=${!#} n r=0 w; shift 2
  rm -rf "$W/desk"; n=$(wc -c < "$W/seen"); call $who "$body"
  [ "$RC" = 2 ] && [ "$(printf '%s\n' "$OUT" | wc -l)" = 1 ] && [ "$(wc -c < "$W/seen")" = "$n" ] && [ ! -e "$W/desk" ] || r=1
  while [ $# -gt 1 ]; do printf '%s' "$OUT" | grep -Fq -- "$1" || r=1; shift; done
  ok $r "$name"
}

PARTS='[{"type":"image_url","image_url":{"url":"file:///etc/hostname"}}]'
for who in eca fake ack park web; do
  no $who-system-parts $who '"system" must be a string' '{"system":'"$PARTS"',"history":[{"role":"user","text":"x"}],"round":[{"id":"1","text":"x"}]}'
  no $who-text-parts $who 'history message 2' '"text"' '{"history":[{"role":"user","text":"x"},{"role":"user","text":'"$PARTS"'}]}'
  no $who-round-parts $who 'round item 1' '"text"' '{"history":[{"role":"user","text":"x"}],"round":[{"id":"1","text":'"$PARTS"'}]}'
done
for who in ack park; do
  no $who-round-object $who '"round" must be a list' '{"history":[],"round":{"id":"1"}}'
  no $who-round-words $who '"round" must be a list' '{"history":[],"round":["x"]}'
  no $who-not-json $who 'not a JSON object' 'nonsense'
done
no fake-not-json fake 'fake-llm: ' 'nonsense'
no fake-empty fake 'fake-llm: ' ''
no fake-not-object fake 'fake-llm: ' '[1]'
no fake-history-words fake 'fake-llm: ' '"history"' '{"history":["x"]}'

pic() { printf '{"type":"image","mime":"%s","path":"%s"}' "${2:-image/png}" "$1"; }
one() { printf '{"history":[{"role":"user","text":"look","media":[%s]}]}' "$1"; }
nine=$(pic "$P/ok.png"); for i in 2 3 4 5 6 7 8 9; do nine+=,$(pic "$P/ok.png"); done
seven=$(pic "$P/five.png"); for i in 2 3 4 5 6 7; do seven+=,$(pic "$P/five.png"); done
# pics WHO WORDS: every picture that cannot go; WORDS = what names the history entry, %n its number
pics() {
  local who=$1 h=$2
  no $who-pic-not-a-picture $who "${h/\%n/1}" 'is not a png, jpeg, gif or webp picture' "$(one "$(pic "$P/secret.png")")"
  no $who-pic-mime-differs $who "${h/\%n/1}" 'says image/jpeg, but the file is image/png' "$(one "$(pic "$P/ok.png" image/jpeg)")"
  no $who-pic-too-large $who "${h/\%n/1}" 'image too large' "$(one "$(pic "$P/big.png")")"
  no $who-pic-relative $who "${h/\%n/1}" 'not an absolute path' "$(one "$(pic ok.png)")"
  no $who-pic-folder $who "${h/\%n/1}" 'is not a file' "$(one "$(pic "$P")")"
  no $who-pic-fifo $who "${h/\%n/1}" 'is not a file' "$(one "$(pic "$P/fifo")")"
  no $who-pic-missing $who "${h/\%n/1}" 'No such file' "$(one "$(pic "$P/none.png")")"
  no $who-pic-nine $who "${h/\%n/1}" 'too many pictures: 9, limit 8' "$(one "$nine")"
  no $who-pic-second $who "${h/\%n/1}" 'image 2' 'is not a png' "$(one "$(pic "$P/ok.png"),$(pic "$P/secret.png")")"
  no $who-pic-in-all $who "${h/\%n/2}" 'too large together' '{"history":[{"role":"user","text":"x","media":['"$seven"']},{"role":"user","text":"y","media":['"$seven"']}]}'
  no $who-pic-media-not-a-list $who "${h/\%n/1}" 'not a list' '{"history":[{"role":"user","text":"x","media":"'"$P/ok.png"'"}]}'
  no $who-pic-item-not-object $who "${h/\%n/1}" 'not an image item' '{"history":[{"role":"user","text":"x","media":["'"$P/ok.png"'"]}]}'
}
pics eca 'cannot hand over an image (history entry %n'
pics fake 'history message %n'
no codex-pic codex 'codex does not take images yet (history entry 1' "$(one "$(pic "$P/ok.png")")"

call eca "$(one "$(pic "$P/ok.png")")"; [ $RC = 0 ] && grep -Fq "$P/ok.png" "$W/seen"; ok $? eca-pic-good
call fake "$(one "$(pic "$P/ok.png")")"; [ $RC = 0 ] && printf '%s' "$OUT" | grep -Fq "look [image image/png $(wc -c < "$P/ok.png")B]"; ok $? fake-pic-good

# null is absent: a good picture with no words; no "None" reaches anybody
: > "$W/seen"
call eca '{"system":null,"history":[{"role":"user","text":null,"media":['"$(pic "$P/ok.png")"']}]}'
[ $RC = 0 ] && grep -Fq "$P/ok.png" "$W/seen" && ! grep -Fq None "$W/seen"; ok $? eca-null-history
: > "$W/seen"
call eca '{"history":[{"role":"user","text":"x"}],"round":[{"id":"1","text":null,"from":"f","media":['"$(pic "$P/ok.png")"']}]}'
[ $RC = 0 ] && grep -Fq "$P/ok.png" "$W/seen" && ! grep -Fq None "$W/seen"; ok $? eca-null-round
said() { [ $RC = 0 ] && ! printf '%s' "$OUT" | grep -Eq 'None|Traceback' && printf '%s' "$OUT" | grep -Fq -- "$1"; ok $? "$2"; }
CALLS='{"role":"assistant","text":null,"calls":[{"id":"a","name":"n","args":{}}]},{"role":"tool","id":"a","text":"r"}'
call fake '{"system":null,"history":[{"role":"user","text":"show system"}]}'; said '"system="' fake-null-system
call fake '{"history":[{"role":"user","text":null,"media":['"$(pic "$P/ok.png")"']}],"round":[{"id":"1","text":null}]}'; said '[image image/png' fake-null-text
call fake '{"history":[{"role":"user","text":null,"media":['"$(pic "$P/ok.png")"']},'"$CALLS"']}'; said 'tool results: r' fake-null-tool-round
call fake '{"history":['"$CALLS"',{"role":"user","text":"Write a summary of the conversation above"}]}'; said 'assistant: / tool:r' fake-null-summary
call ack '{"system":null,"history":[],"round":[{"id":"1","text":null}]}'; said 'Automatic acknowledgement' human-null-ack
call park '{"system":null,"history":[],"round":[{"id":"1","text":null}]}'
[ $RC = 3 ] && grep -Fq '"text": ""' "$W/desk/pending/1.json"; ok $? human-null-park
# webchat-llm with null: W is faked inside the process (as p-wca-keep does), the pasted prompt is looked at
cat > "$W/web.py" <<'EOP'
import io, json, os, runpy, sys
H, work = sys.argv[1:]
sys.dont_write_bytecode = True
sys.path.insert(0, H + '/lib/base')
import aos_path  # noqa: F401
import wcllmcall
sent = []
def fake(w, argv, data, budget, cap=None):      # no request goes anywhere; limit: what the paste must be cut to
    if argv[:2] == ['webchat', 'limit']:
        return 0, str(limit)
    sent.append(data.decode())
    return 0, json.dumps({'session': 's', 'text': 'ok'})
wcllmcall.call = fake
main = runpy.run_path(H + '/lib/agent/wca/webchat-llm')['main']
CALLS = [{'role': 'assistant', 'text': None, 'calls': [{'id': 'a', 'name': 'n', 'args': {}}]}, {'role': 'tool', 'id': 'a', 'text': 'r'}]
def run(name, limit_, req):
    global limit
    limit = limit_
    sys.stdin, out, real = io.TextIOWrapper(io.BytesIO(json.dumps(req).encode())), io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        rc = main(['w'])
    except Exception as e:
        rc = f'{type(e).__name__}: {e}'
    finally:
        sys.stdout = real
    good = rc == 0 and sent and 'None' not in sent[-1]
    print(('PASS ' if good else 'FAIL ') + name + ('' if good else f'\n  rc={rc} out={out.getvalue()[:300].strip()}'))
run('web-null-system', '-', {'system': None, 'history': CALLS})
big = {'role': 'user', 'text': 'w' * 3000}
run('web-null-cut', 2000, {'system': None, 'history': [{'role': 'user', 'text': None, 'calls': CALLS[0]['calls']}, big]})
import wcllmrecord
same = (wcllmrecord.norm({'role': 'user', 'text': None}) == wcllmrecord.norm({'role': 'user'}) == wcllmrecord.norm({'role': 'user', 'text': ''}))
print('PASS web-null-same-conversation' if same else 'FAIL web-null-same-conversation')
EOP
timeout 60 python3 -I "$W/web.py" "$H" "$W" > "$W/web.out" 2>&1
cat "$W/web.out"; pass=$((pass+$(grep -c '^PASS ' "$W/web.out"))); fail=$((fail+$(grep -vc '^PASS \|^  ' "$W/web.out")))
finish
