#!/bin/bash
# test.sh: checks tg (inbox, poll, serve, send) against a fake Telegram API on 127.0.0.1 and a fake `aos` on PATH; no network, no real tree, a fake token. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/tool/tg/test.sh [SCRATCH]    (SCRATCH: where test-<time>-XXXX/ is made and left; default ~/.aos/scratch/tg)
for v in $(env | sed -n 's/^\(AOS9\?_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_SESSION_ID TG_API_BASE
TG=$(cd "$(dirname "$(realpath "$0")")" && pwd)/tg
SCR=${1:-$HOME/.aos/scratch/tg}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") && W=$(cd "$W" && pwd) || exit 2
echo "scratch: $W"
TOKEN=999:THIS-IS-A-FAKE-TEST-TOKEN
CHAT=4242
FROM=/fake/aos9/run/user/kernel/procs/main
TO=/fake/aos9/run/main/kernel/procs/main
SENDER=/home/someone/aos9/run/main/kernel/procs/repo-aos/kernel/procs/main
mkdir -p "$W/bin" "$W/fake"
printf 'AOS_TG_TOKEN=%s\nAOS_TG_CHAT=%s\nAOS_TG_FROM=%s\nAOS_TG_TO=%s\n' "$TOKEN" "$CHAT" "$FROM" "$TO" > "$W/env"
chmod 600 "$W/env"
PASS=0; FAIL=0; SPID=
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
chk() { local n=$1; shift; if "$@" > /dev/null 2>&1; then ok "$n"; else no "$n"; fi; }
trap '[ -n "$SPID" ] && kill "$SPID" 2> /dev/null' EXIT

# the fake aos: logs each call (argv, stdin, whether the env has the token) to fake/aos.jsonl; `mail ls -a -j` prints
# fake/ls.jsonl; `mail send --re N` fails as the real one does when fake/re-fail exists; any other send prints a number
cat > "$W/bin/aos" << 'EOF'
#!/usr/bin/env python3
import json, os, sys
d = os.environ["FAKE_DIR"]
data = "" if sys.stdin.isatty() else sys.stdin.read()
with open(os.path.join(d, "aos.jsonl"), "a") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "stdin": data, "env": sorted(os.environ)}, ensure_ascii=False) + "\n")
a = sys.argv[1:]
if a[2:5] == ["agent", "mail", "ls"]:
    try:
        sys.stdout.write(open(os.path.join(d, "ls.jsonl")).read())
    except FileNotFoundError:
        pass
    sys.exit(0)
if a[2:5] == ["agent", "mail", "send"]:
    if "--re" in a and os.path.exists(os.path.join(d, "re-fail")):
        n = a[a.index("--re") + 1]
        print("error: mail send --re %s: no received letter %s (it is not in this mailbox (read and gone?)); nothing sent" % (n, n))
        sys.exit(1)
    if os.path.exists(os.path.join(d, "unsure")):
        print("error: mail send: not sure the letter was taken (exit 9). Nothing kept here."); sys.exit(1)
    print("77")
    sys.exit(0)
print("error: fake aos: not handled"); sys.exit(1)
EOF
chmod +x "$W/bin/aos"

# the fake Telegram API: records each call (method and its form, not the path with the token) to fake/tg.jsonl; getUpdates
# hands out fake/updates.json once (then []); sendMessage gives message ids 100, 101, ...
cat > "$W/fake/api.py" << 'EOF'
import json, os, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
d = sys.argv[1]
mid = [100]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        method = self.path.rsplit("/", 1)[-1]
        form = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()))
        with open(os.path.join(d, "tg.jsonl"), "a") as f:
            f.write(json.dumps({"method": method, "form": form}, ensure_ascii=False) + "\n")
        res = True
        if method == "sendMessage":
            res = {"message_id": mid[0]}; mid[0] += 1
        elif method == "getUpdates":
            p = os.path.join(d, "updates.json")
            res = json.load(open(p)) if os.path.exists(p) else []
            if os.path.exists(p):
                os.remove(p)
        elif method == "getMe":
            res = {"first_name": "fakebot", "username": "fake_bot"}
        body = json.dumps({"ok": True, "result": res}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
s = HTTPServer(("127.0.0.1", 0), H)
open(os.path.join(d, "port.tmp"), "w").write(str(s.server_port)); os.replace(os.path.join(d, "port.tmp"), os.path.join(d, "port"))
s.serve_forever()
EOF
python3 "$W/fake/api.py" "$W/fake" > "$W/fake/api.out" 2>&1 &
SPID=$!
for i in $(seq 50); do [ -s "$W/fake/port" ] && break; sleep 0.1; done
[ -s "$W/fake/port" ] || { echo "FAIL the fake API did not start"; exit 1; }
export TG_API_BASE=http://127.0.0.1:$(cat "$W/fake/port") FAKE_DIR=$W/fake PATH=$W/bin:$PATH
S=$W/state
t() { "$TG" --env "$W/env" --state "$S" "$@" >> "$W/out.txt" 2>> "$W/err.txt"; }
# q PY: a python expression over C (the Telegram calls) and A (the aos calls) since the marks; exit 0 when true
mark() { TM=$(cat "$W/fake/tg.jsonl" 2> /dev/null | wc -l); AM=$(cat "$W/fake/aos.jsonl" 2> /dev/null | wc -l); }
q() { python3 - "$W/fake" "$TM" "$AM" "$1" << 'EOF'
import json, os, sys
d, tm, am, expr = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
def rd(name, skip):
    try:
        return [json.loads(l) for l in open(os.path.join(d, name)).read().splitlines()[skip:]]
    except FileNotFoundError:
        return []
C, A = rd("tg.jsonl", tm), rd("aos.jsonl", am)
SM = [c for c in C if c["method"] == "sendMessage"]
SEND = [a for a in A if a["argv"][2:5] == ["agent", "mail", "send"]]
sys.exit(0 if eval(expr) else 1)
EOF
}
L() { printf '%s\n' "$@" > "$W/fake/ls.jsonl"; }
U() { printf '%s' "$1" > "$W/fake/updates.json"; }
LONG=$(python3 -c 'print("長" * 1500)')

# 1. first run: the letters already there are taken as sent, nothing goes out
L '{"id":3,"from":"/x/a","to":"'$FROM'","at":"t","status":"REQUEST","title":"old one","text":"hi","n":1,"dir":"in","seen":false}' \
  '{"id":2,"from":"'$FROM'","to":"/x/a","at":"t","status":"DONE","title":"sent by it","n":2,"dir":"out","seen":null}'
mark; t inbox --once
chk "inbox: first run sends nothing" q 'len(SM) == 0'
chk "inbox: first run writes forwarded.json" test -s "$S/forwarded.json"
chk "inbox: only mail ls is called (no show, rm)" q 'len(A) == 1 and A[0]["argv"] == ["req", "'$FROM'", "agent", "mail", "ls", "-a", "-j"]'

# 2. two new letters: one short, one long with decide
L '{"id":3,"from":"/x/a","to":"'$FROM'","at":"t","status":"REQUEST","title":"old one","text":"hi","n":1,"dir":"in","seen":false}' \
  '{"id":9,"from":"'$SENDER'","to":"'$FROM'","at":"t","status":"NEEDS-USER","title":"short one","text":"please look","topic":"dept-1213","n":3,"dir":"in","seen":false}' \
  '{"id":10,"from":"'$SENDER'","reply_to":"/x/replyhere","to":"'$FROM'","at":"t","status":"REQUEST","title":"long one","text":"'"$LONG"'","decide":["yes","no","later"],"n":4,"dir":"in","seen":true}'
mark; t inbox --once
chk "inbox: two new letters sent" q 'len(SM) == 2'
chk "inbox: first line 〔status〕 title, bold" q 'SM[0]["form"]["text"].startswith("〔NEEDS-USER〕 short one\n") and json.loads(SM[0]["form"]["entities"])[0]["length"] == len("〔NEEDS-USER〕 short one")'
chk "inbox: second line the short name (and topic), no home path" q 'SM[0]["form"]["text"].split("\n")[1] == "main/repo-aos/main [dept-1213]" and "/home/someone" not in SM[0]["form"]["text"]'
chk "inbox: the text follows" q 'SM[0]["form"]["text"].endswith("please look")'
chk "inbox: a long letter is cut to 1000 with a note" q 'len(SM[1]["form"]["text"]) <= 1000 and SM[1]["form"]["text"].endswith("（全文 1500 字，已截短；回這則問寄件人要全文）")'
chk "inbox: decide becomes buttons keyed m<n>" q '[b[0]["callback_data"] for b in json.loads(SM[1]["form"]["reply_markup"])["inline_keyboard"]] == ["m4|1", "m4|2", "m4|3"]'
chk "inbox: no buttons without decide" q '"reply_markup" not in SM[0]["form"]'
chk "inbox: asked.jsonl keeps from and n" python3 -c 'import json,sys; d=[json.loads(l) for l in open(sys.argv[1])]; sys.exit(not (d[-1]["key"]=="m4" and d[-1]["n"]==4 and d[-1]["from"]==sys.argv[2] and d[-1]["message_id"]==101))' "$S/asked.jsonl" "$SENDER"
mark; t inbox --once
chk "inbox: sent letters are not sent again" q 'len(SM) == 0'
mark; "$TG" --env "$W/env" --state "$W/state-all" inbox --once --all >> "$W/out.txt" 2>> "$W/err.txt"
chk "inbox --all: the old received ones too (not the sent one)" q 'len(SM) == 3 and all("sent by it" not in c["form"]["text"] for c in SM)'

# 2b. more than 8 decide options: 8 buttons, and the text says how many were left out
L2=$(cat "$W/fake/ls.jsonl")
L '{"id":11,"from":"'$SENDER'","to":"'$FROM'","at":"t","status":"REQUEST","title":"many options","text":"pick","decide":["a1","a2","a3","a4","a5","a6","a7","a8","a9","a10","a11"],"n":7,"dir":"in","seen":false}' \
  '{"id":12,"from":"'$SENDER'","to":"'$FROM'","at":"t","status":"REQUEST","title":"exactly eight","text":"pick","decide":["a1","a2","a3","a4","a5","a6","a7","a8"],"n":8,"dir":"in","seen":false}'
mark; "$TG" --env "$W/env" --state "$W/state-dec" inbox --once --all >> "$W/out.txt" 2>> "$W/err.txt"
chk "inbox: 11 decide options -> 8 buttons" q 'len(SM) == 2 and len(json.loads(SM[0]["form"]["reply_markup"])["inline_keyboard"]) == 8'
chk "inbox: the text says 3 options were not shown" q 'SM[0]["form"]["text"].endswith("（還有 3 個選項沒顯示；回這則問寄件人看全部）")'
chk "inbox: exactly 8 options -> no such line" q '"沒顯示" not in SM[1]["form"]["text"]'
printf '%s\n' "$L2" > "$W/fake/ls.jsonl"

# 3. a button on a letter -> mail to its sender with --re, status DONE
U '[{"update_id":500,"callback_query":{"id":"cq1","data":"m4|2","message":{"message_id":101,"chat":{"id":'$CHAT'}}}}]'
mark; t poll --once
chk "poll: button -> send --re 4 --status DONE from the mailbox" q 'len(SEND) == 1 and SEND[0]["argv"][:2] == ["req", "'$FROM'"] and SEND[0]["argv"][5:9] == ["--re", "4", "--status", "DONE"]'
chk "poll: the mail carries the choice" q '"選項 2：no" in SEND[0]["stdin"] and "long one" in SEND[0]["stdin"]'
chk "poll: the button is ticked" q 'any(c["method"] == "editMessageReplyMarkup" and "done|0" in c["form"]["reply_markup"] for c in C)'
U '[{"update_id":501,"callback_query":{"id":"cq2","data":"done|0","message":{"message_id":101,"chat":{"id":'$CHAT'}}}}]'
mark; t poll --once
chk "poll: the tick tapped again sends nothing" q 'len(SEND) == 0 and C[-1]["method"] == "answerCallbackQuery" and "答過" in C[-1]["form"]["text"]'

# 4. a Telegram reply to a letter that is gone -> --re refused, then --to its reply_to (or from) with the old title
touch "$W/fake/re-fail"
U '[{"update_id":502,"message":{"message_id":7,"chat":{"id":'$CHAT'},"text":"send me all of it","reply_to_message":{"message_id":101}}}]'
mark; t poll --once
chk "poll: --re refused, then --to the letter's reply_to" q 'len(SEND) == 2 and "--re" in SEND[0]["argv"] and SEND[1]["argv"][5:7] == ["--to", "/x/replyhere"] and "--re" not in SEND[1]["argv"]'
chk "poll: the --to mail starts with 回你的信：〈原標題〉" q 'SEND[1]["stdin"].startswith("回你的信：〈long one〉\n") and "send me all of it" in SEND[1]["stdin"]'
U '[{"update_id":503,"message":{"message_id":8,"chat":{"id":'$CHAT'},"text":"ok","reply_to_message":{"message_id":100}}}]'
mark; t poll --once
chk "poll: no reply_to -> --to the letter's from" q 'len(SEND) == 2 and SEND[1]["argv"][5:7] == ["--to", "'$SENDER'"]'
rm "$W/fake/re-fail"
touch "$W/fake/unsure"
U '[{"update_id":5031,"message":{"message_id":81,"chat":{"id":'$CHAT'},"text":"again","reply_to_message":{"message_id":100}}}]'
mark; t poll --once
chk "poll: a --re failure that may have gone in is not sent again with --to" q 'len(SEND) == 1 and any(c["method"] == "sendMessage" and "失敗" in c["form"]["text"] for c in C)'
rm "$W/fake/unsure"

# 5. plain typed text -> --to the default, REQUEST, topic tg; another chat is not heard
U '[{"update_id":504,"message":{"message_id":9,"chat":{"id":'$CHAT'},"text":"just a thought"}},{"update_id":505,"message":{"message_id":10,"chat":{"id":999},"text":"stranger"}},{"update_id":506,"callback_query":{"id":"cq3","data":"m4|1","message":{"message_id":101,"chat":{"id":999}}}}]'
mark; t poll --once
chk "poll: typed text -> --to AOS_TG_TO, REQUEST, topic tg" q 'len(SEND) == 1 and SEND[0]["argv"][5:11] == ["--to", "'$TO'", "--status", "REQUEST", "--topic", "tg"] and "just a thought" in SEND[0]["stdin"]'
chk "poll: another chat's text and button are not heard" q 'all("stranger" not in a["stdin"] for a in A) and not any(c["method"] == "answerCallbackQuery" for c in C)'

# 6. tg send and a reply to it go to the default as before
mark; printf 'which one?' | t send --title "pick" --opt A --opt B --key k1
chk "send: one message with two buttons" q 'len(SM) == 1 and "k1|2" in SM[0]["form"]["reply_markup"]'
MID=$(python3 -c 'import json,sys; print([json.loads(l) for l in open(sys.argv[1])][-1]["message_id"])' "$S/asked.jsonl")
U '[{"update_id":507,"callback_query":{"id":"cq4","data":"k1|2","message":{"message_id":'$MID',"chat":{"id":'$CHAT'}}}},{"update_id":508,"message":{"message_id":11,"chat":{"id":'$CHAT'},"text":"also this","reply_to_message":{"message_id":'$MID'}}}]'
mark; t poll --once
chk "poll: a send's button and a reply to it -> --to the default" q 'len(SEND) == 2 and all(a["argv"][5:7] == ["--to", "'$TO'"] for a in SEND) and "選項 2：B" in SEND[0]["stdin"] and "第 k1 題" in SEND[1]["stdin"]'
mark; python3 -c 'print("x" * 1001)' | "$TG" --env "$W/env" --state "$S" send > "$W/long.out" 2>&1
chk "send: over 1000 refused, nothing sent" q 'len(SM) == 0'

# 7. serve: a new letter and an update in one go; a failed send tells him
L '{"id":11,"from":"/x/b","to":"'$FROM'","at":"t","status":"DONE","title":"third","n":5,"dir":"in","seen":false}'
U '[{"update_id":509,"message":{"message_id":12,"chat":{"id":'$CHAT'},"text":"hello"}}]'
mark; t serve --once
chk "serve: forwards the new letter and handles the update" q 'len(SM) == 1 and SM[0]["form"]["text"].startswith("〔DONE〕 third") and len(SEND) == 1'
chk "serve: forwarded.json kept only letters still there" python3 -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))["boxes"][sys.argv[2]] != [5])' "$S/forwarded.json" "$FROM"
printf '#!/bin/sh\necho "error: down"; exit 1\n' > "$W/bin/aos.down"
cp "$W/bin/aos" "$W/bin/aos.up"; cp "$W/bin/aos.down" "$W/bin/aos"
U '[{"update_id":510,"message":{"message_id":13,"chat":{"id":'$CHAT'},"text":"lost?"}}]'
mark; t poll --once
chk "poll: a failed mail is told to him" q 'len(SM) == 1 and "失敗" in SM[0]["form"]["text"]'
cp "$W/bin/aos.up" "$W/bin/aos"

# 8. the token is nowhere but the env file
mark; t me
chk "me: the bot's name" grep -q "bot: fakebot (@fake_bot)" "$W/out.txt"
chk "token: the search finds it in the env file (the check below can see it)" grep -qF -e "$TOKEN" "$W/env"
chk "token: not in stdout, stderr, log, state, the calls to aos and the API" sh -c 'grep -rlF --exclude=env -e "$1" "$2"; [ $? = 1 ]' _ "$TOKEN" "$W"
chk "token: not in the environment aos gets" q 'all(not any(k.startswith("AOS_TG") for k in a["env"]) for a in A)'
chk "tg wrote no error" test ! -s "$W/err.txt"
chk "state files are 0600" sh -c 'for f in "$1"/*; do [ "$(stat -c %a "$f")" = 600 ] || exit 1; done' _ "$S"

echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
