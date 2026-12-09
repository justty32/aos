#!/bin/bash
# test.sh: checks the MaiGPT pieces end to end -- 1) the bridge and maigpt-llm against fake-script, 2) maigpt.user.js in a throwaway headless Chromium on fake-chat.html (skipped when none is found), 3) a dedicated llm kernel (limit 1) and an agent asking through it, on a clean copy of the agent-1207 prototype (skipped without --proto). Prints PASS/FAIL per item and the totals.
# usage: test.sh <work dir (new or empty; left in place)> [--proto <a git-archive copy of proto9/experiments/agent-1207>] [--headless <chrome-headless-shell>|none]
ME=$(cd "$(dirname "$0")" && pwd)
W=${1:?usage: test.sh <work dir> [--proto DIR] [--headless PATH|none]}; shift
PROTO=; HL=
while [ $# -gt 0 ]; do
  case "$1" in
    --proto) PROTO=$(cd "$2" && pwd) || exit 2; shift 2;;
    --headless) HL=$2; shift 2;;
    *) echo "test.sh: unknown argument $1" >&2; exit 2;;
  esac
done
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$W" || exit 2
W=$(cd "$W" && pwd)
[ -z "$(ls -A "$W")" ] || { echo "test.sh: $W is not empty" >&2; exit 2; }
echo "work: $W"
PASS=0; FAIL=0; BG=()
cleanup() { for p in "${BG[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT
ok() { PASS=$((PASS + 1)); echo "PASS $1"; }
no() { FAIL=$((FAIL + 1)); echo "FAIL $1"; [ -n "$2" ] && printf '     %s\n' "$2" | head -8 | cut -c1-300; }
# x: run a command (capped), stdin = $IN; OUT, RC, SEC
x() { local t0; t0=$(date +%s.%N); OUT=$(printf '%s' "${IN-}" | timeout -k 2 "${CAP:-30}" "$@" 2>/dev/null); RC=$?; SEC=$(echo "$(date +%s.%N) - $t0" | bc); }
# t NAME RC ERE: the last x returned RC and its output matches ERE
t() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -qE -- "$3"; then ok "$1"; else no "$1" "rc $RC (want $2), out: ${OUT:0:300}"; fi; }
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.1; done; return 1; }
req() { python3 -c 'import json, sys; print(json.dumps({"system": "be brief", "history": [{"role": "user", "text": sys.argv[1]}], "tools": []}))' "$1"; }
LLM=$ME/maigpt-llm

start_bridge() {   # start_bridge NAME [args...]: BR_PID, BR (URL), BR_LOG
  local n=$1; shift; rm -f "$W/$n.port"
  "$ME/bridge" --port 0 --port-file "$W/$n.port" "$@" 2> "$W/$n.log" & BR_PID=$!; BG+=("$BR_PID")
  waitfor "[ -s '$W/$n.port' ]" 50 || echo "     (bridge $n did not come up)"
  BRPORT=$(cat "$W/$n.port"); BR=http://127.0.0.1:$BRPORT; BR_LOG=$W/$n.log
}
start_fake() {     # start_fake NAME args...: FS_PID, FS_OUT
  local n=$1; shift
  "$ME/fake-script" --bridge "$BR" "$@" > "$W/$n.out" 2>&1 & FS_PID=$!; BG+=("$FS_PID"); FS_OUT=$W/$n.out
  waitfor "curl -s -H 'X-Aos-Bridge: 1' $BR/status | grep -q '\"online\"'" 50
}
stop() { kill "$1" 2>/dev/null; wait "$1" 2>/dev/null; }

echo; echo "# 1. the bridge and maigpt-llm (fake-script stands in for the browser)"
start_bridge b1 --gone 3
c "1.1 the bridge is up and writes its port" [ -n "$BRPORT" ]
c "1.1 it listens on 127.0.0.1 only (ss)" bash -c "ss -ltnH 'sport = :$BRPORT' | awk '{print \$4}' | grep -qx '127.0.0.1:$BRPORT'"
OTHER=$(hostname -I 2>/dev/null | awk '{print $1}')
if [ -n "$OTHER" ]; then
  c "1.1 ... not reachable on this machine's other address ($OTHER)" bash -c "! curl -s -m 3 -H 'X-Aos-Bridge: 1' http://$OTHER:$BRPORT/status"
fi
x curl -s -o /dev/null -w '%{http_code}' "$BR/status"; t "1.2 a request without X-Aos-Bridge -> 403" 0 '^403$'
x curl -s -o /dev/null -w '%{http_code}' -X OPTIONS -H 'Origin: https://evil.example' "$BR/ask"; t "1.2 a cross-origin preflight -> 403 (a web page cannot post to it)" 0 '^403$'
x curl -s -H 'X-Aos-Bridge: 1' "$BR/status"; t "1.2 /status: no tab yet -> offline" 0 '"script": "offline"'
IN=$(req 'only reply ok') x "$LLM" --bridge "$BR"
t "1.3 no tab polling -> maigpt-llm exits 1 with an English reason" 1 '^maigpt-llm: not answered \(bridge said 503\): no MaiGPT tab is polling'
c "1.3 ... at once (under 3 s, took $SEC)" bash -c "(( \$(echo '$SEC < 3' | bc) ))"

start_fake f1 --mode echo
IN=$(req 'only reply ok') x "$LLM" --bridge "$BR"
t "1.4 one question in, one answer out: exit 0, stdout {\"text\": ...}" 0 '^\{"text": "You said \(13 chars\): only reply ok"\}$'
c "1.4 ... the fake script got it and answered" grep -q '^answered 1 200$' "$FS_OUT"
python3 -c '
import json, sys
big = "中文第一行\n第二行 \"引號\" \\ 反斜線\t定位\n" + "長" * 100000 + "\nend"
json.dump({"system": "s", "history": [{"role": "user", "text": "first"}, {"role": "assistant", "text": "x"}, {"role": "user", "text": big}], "tools": [{"name": "t"}]}, open(sys.argv[1], "w"))
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps({"text": "You said (%d chars): %s" % (len(big), big)}, ensure_ascii=False) + "\n")' "$W/big.json" "$W/big.want"
"$LLM" --bridge "$BR" < "$W/big.json" > "$W/big.got"; RC=$?
c "1.5 Chinese, newlines, quotes, tabs and 100000 more chars come back unchanged" cmp -s "$W/big.got" "$W/big.want"
c "1.5 ... exit 0" [ "$RC" = 0 ]
stop "$FS_PID"; start_fake f1b --mode slow --slow 1
( req 'two at once A' | timeout 30 "$LLM" --bridge "$BR" > "$W/two-a.out"; echo $? > "$W/two-a.rc" ) &
( req 'two at once B' | timeout 30 "$LLM" --bridge "$BR" > "$W/two-b.out"; echo $? > "$W/two-b.rc" ) &
waitfor "[ -s '$W/two-a.rc' ] && [ -s '$W/two-b.rc' ]" 300
c "1.6 two questions at once straight to the bridge: both answered (exit 0, 0)" bash -c "[ \"\$(cat '$W/two-a.rc' '$W/two-b.rc' | tr -d '\n')\" = 00 ]"
c "1.6 ... each got its own answer" bash -c "grep -q 'two at once A' '$W/two-a.out' && grep -q 'two at once B' '$W/two-b.out'"
stop "$FS_PID"; start_fake f1c --mode echo
c "1.6 ... the second one waited in line (bridge log: 1 ahead in line)" grep -q 'chars, timeout 180 s, 1 ahead in line' "$BR_LOG"
IN='not json' x "$LLM" --bridge "$BR"; t "1.7 stdin not JSON -> 2" 2 '^maigpt-llm: bad stdin'
IN='{"system": "", "history": [{"role": "assistant", "text": "x"}]}' x "$LLM" --bridge "$BR"; t "1.7 a history with no user message -> 2" 2 'no user message'
IN='{"history": [{"role": "robot", "text": "x"}]}' x "$LLM" --bridge "$BR"; t "1.7 a bad role -> 2" 2 'history\[0\]'
IN=$(req hi) x "$LLM" --temperature 0.2; t "1.7 an argv it does not take -> 2" 2 '^maigpt-llm: bad argv'
c "1.8 the bridge log has no conversation text by default (only lengths)" bash -c "! grep -q -e 'only reply ok' -e '中文第一行' -e 'two at once' '$BR_LOG' && grep -q 'answered, [0-9]* chars' '$BR_LOG'"
stop "$FS_PID"

start_fake f2 --mode slow --slow 30
IN=$(req 'take your time') x "$LLM" --bridge "$BR" --timeout 3
t "1.9 the tab takes too long: exit 1 after the timeout" 1 '^maigpt-llm: not answered \(bridge said 504\): no answer in 3 s'
waitfor "grep -q '^cancelled' '$FS_OUT'" 50
c "1.9 ... and the tab is told to press stop (cancel: timeout)" grep -q '^cancelled [0-9]* timeout$' "$FS_OUT"
c "1.9 ... its late answer gets 410 (the question is gone)" bash -c "waitfor() { for i in \$(seq 50); do grep -q '^answer-status [0-9]* 410' '$FS_OUT' && return 0; sleep 0.1; done; return 1; }; waitfor"
N0=$(grep -c '^got' "$FS_OUT")
req 'caller goes away' > "$W/away.json"; "$LLM" --bridge "$BR" < "$W/away.json" > /dev/null 2>&1 & LP=$!
waitfor "[ \$(grep -c '^got' '$FS_OUT') -gt $N0 ]" 50
sleep 1; kill "$LP"; wait "$LP" 2>/dev/null
waitfor "grep -q 'caller\$' '$FS_OUT'" 50
c "1.10 the caller is killed mid-answer (as the llm kernel does when its caller hangs up): the tab is told to stop" grep -q '^cancelled [0-9]* caller$' "$FS_OUT"
stop "$FS_PID"

start_fake f3 --mode vanish
IN=$(req 'are you there') x "$LLM" --bridge "$BR" --timeout 60
t "1.11 the tab goes away mid-answer: exit 1, said so" 1 '^maigpt-llm: not answered \(bridge said 502\): the MaiGPT tab went away mid-answer'
c "1.11 ... noticed after the 3 s gone limit, not the 60 s timeout (took $SEC)" bash -c "(( \$(echo '$SEC < 15' | bc) ))"
waitfor "! kill -0 $FS_PID 2>/dev/null" 50
sleep 6
IN=$(req 'anyone') x "$LLM" --bridge "$BR"
t "1.11 ... and with no tab polling any more, the next one is 1 at once" 1 'no MaiGPT tab is polling'

start_fake f4 --mode fail
IN=$(req 'too fast') x "$LLM" --bridge "$BR"
t "1.12 the page shows an error: exit 1, its text passed on as it is" 1 '^maigpt-llm: not answered \(bridge said 502\): the MaiGPT tab said: MaiGPT said: 請求太頻繁'
stop "$FS_PID"

start_fake f5 --mode wrong --count 1
IN=$(req 'wrong id') x "$LLM" --bridge "$BR" --timeout 4
c "1.13 an answer for a question that is not open gets 410; the real one times out (1)" bash -c "[ '$RC' = 1 ] && grep -q '^answered [0-9]* 410$' '$FS_OUT'"
stop "$FS_PID"

stop "$BR_PID"
IN=$(req 'is the bridge up') x "$LLM" --bridge "$BR"
t "1.14 the bridge is not running: exit 1, said so" 1 '^maigpt-llm: the bridge is not running at http://127\.0\.0\.1'
FREE=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
IN=$(req 'hi') x "$LLM" --bridge "http://127.0.0.1:$FREE"
t "1.14 ... same for another port nobody listens on" 1 'the bridge is not running'
IN=$(req 'hi') x "$LLM" --bridge "http://127.0.0.1:1"
t "1.14 ... an address that does not answer at all (here 127.0.0.1:1 is dropped): exit 1 in seconds" 1 '^maigpt-llm: (cannot reach|the bridge is not running)'
c "1.14 ... (took $SEC s, under 8)" bash -c "(( \$(echo '$SEC < 8' | bc) ))"
c "1.14 the bridge log has no BUG line" bash -c "! grep -q 'BUG' '$W'/b1.log"

start_bridge b2 --log-content
start_fake f6 --mode echo
IN=$(req 'log this 內容 please') x "$LLM" --bridge "$BR"
c "1.15 --log-content: the bridge log has the prompt and the answer" bash -c "[ '$RC' = 0 ] && grep -q 'prompt: .*log this 內容 please' '$BR_LOG' && grep -q 'answer: .*You said' '$BR_LOG'"
umask 077; printf 'tok-%s\n' "$RANDOM$RANDOM" > "$W/token"; umask 022
stop "$FS_PID"; stop "$BR_PID"
start_bridge b3 --token-file "$W/token"
x curl -s -o /dev/null -w '%{http_code}' -H 'X-Aos-Bridge: 1' "$BR/status"; t "1.16 --token-file: the wrong token -> 403" 0 '^403$'
x curl -s -H "X-Aos-Bridge: $(cat "$W/token")" "$BR/status"; t "1.16 ... the right one -> 200" 0 '"script": "offline"'
IN=$(req hi) x "$LLM" --bridge "$BR" --token-file "$W/token"; t "1.16 ... maigpt-llm with --token-file gets past it (no tab: 503)" 1 'bridge said 503'
stop "$BR_PID"

# ---------------------------------------------------------------------------------------------------------------
echo; echo "# 2. maigpt.user.js on fake-chat.html in a throwaway headless Chromium"
if [ -z "$HL" ]; then HL=$(ls -d "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell 2>/dev/null | tail -1); fi
if [ "$HL" = none ] || [ ! -x "$HL" ]; then
  echo "SKIP 2.* no headless Chromium found (give --headless <chrome-headless-shell>)"
else
  echo "     headless: $HL"
  WEB=$W/web; mkdir -p "$WEB"; cp "$ME/fake-chat.html" "$ME/gm-shim.js" "$WEB/"
  python3 -I -c '
import functools, http.server, sys
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=sys.argv[1]))
open(sys.argv[2], "w").write(str(s.server_address[1]))
s.serve_forever()' "$WEB" "$W/web.port" & WS_PID=$!; BG+=("$WS_PID")
  waitfor "[ -s '$W/web.port' ]" 50; WEBP=$(cat "$W/web.port")
  start_bridge b4 --gone 4
  # mkscript OVERRIDES: maigpt.user.js as it is (the real CONFIG), with fake-config.js put right after the CONFIG block
  # (bridge port, quicker timings, and OVERRIDES, a JS object literal for this test browser)
  mkscript() {
    python3 -c '
import re, sys
src, conf, port, over, out = sys.argv[1:6]
s = open(src, encoding="utf-8").read(); c = open(conf, encoding="utf-8").read()
c = c.replace("BRIDGE-PORT", port).replace("TEST-OVERRIDES", over)
s2, n = re.subn(r"(  // ==/CONFIG==\n)", lambda m: m.group(1) + c, s)
assert n == 1, "no CONFIG block"
open(out, "w", encoding="utf-8").write(s2)' "$ME/maigpt.user.js" "$ME/fake-config.js" "$BRPORT" "${1:-{\}}" "$WEB/maigpt.test.user.js"
  }
  browser() {    # browser NAME QUERY [HASH]: a new headless browser with its own new profile; HB_PID
    "$HL" --no-sandbox --disable-web-security --user-data-dir="$W/prof-$1" \
      "http://127.0.0.1:$WEBP/fake-chat.html?$2${3-#aos}" > "$W/browser-$1.log" 2>&1 & HB_PID=$!; BG+=("$HB_PID")
  }
  online() { waitfor "curl -s -H 'X-Aos-Bridge: 1' $BR/status | grep -q '\"online\"'" "${1:-150}"; }
  done_with() { stop "$HB_PID"; sleep 6; }     # close this browser; wait until the bridge no longer counts it online
  long() { python3 -c 'import sys; print("x" * int(sys.argv[1]))' "$1"; }
  exact() {      # exact N FILE: a request whose flattened prompt (what is typed into the page) is exactly N chars
    local o; o=$(req x | "$LLM" --print-prompt | python3 -c 'import sys; print(len(sys.stdin.read()) - 1)')
    python3 -c 'import json, sys; n = int(sys.argv[1]) - int(sys.argv[2]) + 1; json.dump({"system": "be brief", "history": [{"role": "user", "text": "x" * n}], "tools": []}, open(sys.argv[3], "w"))' "$1" "$o" "$2"
    c "2.2 (setup) the request in $(basename "$2") flattens to $1 chars" bash -c "[ \"\$('$LLM' --print-prompt < '$2' | python3 -c 'import sys; print(len(sys.stdin.read()) - 1)')\" = $1 ]"
  }

  mkscript
  c "2.0 the test copy keeps the real CONFIG (real selectors; the fake page is built like the real one)" grep -qF "input: 'textarea[name=\"text\"]'" "$WEB/maigpt.test.user.js"
  c "2.0 ... with only fake-config.js laid over it" grep -q '^  Object.assign(CONFIG, {$' "$WEB/maigpt.test.user.js"
  c "2.0 the script's header: @match https://MAIGPT-HOST-FILL-ME/maigpt* and @noframes" \
    bash -c "grep -q '^// @match        https://MAIGPT-HOST-FILL-ME/maigpt\*$' '$ME/maigpt.user.js' && grep -q '^// @noframes' '$ME/maigpt.user.js'"
  browser A 'inject=1'
  c "2.1 the script in the #aos tab starts polling the bridge" online
  IN=$(req 'only reply ok') x "$LLM" --bridge "$BR"
  t "2.1 one question: new chat (side 新對話), typed, sent, done by the feedback row, text read back" 0 '^\{"text": "You said \(13 chars\): only reply ok"\}$'
  c "2.1 ... only the answer's text, not the 已思考 part" bash -c "! printf '%s' '$OUT' | grep -q THINKING"
  python3 -c '
import json, sys
big = "中文第一行\n第二行 \"引號\" \\ 反斜線\n" + "長字" * 2500 + "\nend"
json.dump({"system": "s", "history": [{"role": "user", "text": big}], "tools": []}, open(sys.argv[1], "w"))
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps({"text": "You said (%d chars): %s" % (len(big), big)}, ensure_ascii=False) + "\n")' "$W/big2.json" "$W/big2.want"
  timeout 60 "$LLM" --bridge "$BR" < "$W/big2.json" > "$W/big2.got"
  c "2.2 Chinese, newlines and 5000 more chars typed and read back unchanged (the renderer is rebuilt while writing)" cmp -s "$W/big2.got" "$W/big2.want"
  exact 300000 "$W/max.json"; exact 300001 "$W/max1.json"
  IN=$(cat "$W/max.json"); CAP=90 x "$LLM" --bridge "$BR"    # (IN set apart: a prefix assignment would export 300000 chars)
  t "2.2 exactly 300000 chars (CONFIG.maxChars as shipped): sent and answered" 0 '^\{"text": "You said \([0-9]+ chars\): xxxx'
  IN=$(cat "$W/max1.json"); x "$LLM" --bridge "$BR"; IN=
  t "2.2 300001 chars: exit 1, not sent, says the count and the limit" 1 'input too long: 300001 chars, limit 300000 \(CONFIG.maxChars\); not sent'
  IN=$(req 'SORRY') x "$LLM" --bridge "$BR"
  t "2.3 the page's error reply (looks like any answer, text starts with 很抱歉，系統暫時無法處理您的請求): exit 1" 1 'page returned its error message: 很抱歉，系統暫時無法處理您的請求'
  IN=$(req 'quote it: 很抱歉，系統暫時無法處理您的請求') x "$LLM" --bridge "$BR"
  t "2.3 ... an answer that only quotes that sentence (not at its start) is an answer" 0 'You said \([0-9]+ chars\): quote it: 很抱歉'
  IN=$(req 'TOO FAST please') x "$LLM" --bridge "$BR"
  t "2.3 the page shows an error line (errorBox set): exit 1 with its text" 1 'MaiGPT said: 請求太頻繁，請稍後再試 \(429\)'
  IN=$(req 'ASK BACK please') x "$LLM" --bridge "$BR"
  t "2.4 MaiGPT asks back with a panel (choicePanel set): the answer plus the panel's question and options" 0 '\[MaiGPT asks back\]\\n你希望這支程式做什麼？\\n- 基礎練習'
  c "2.4 ... and the panel was closed with 略過" grep -q 'asked back with a panel' "$BR_LOG"
  IN=$(req 'SLOW one') x "$LLM" --bridge "$BR" --timeout 5
  t "2.5 a slow answer past the bridge's timeout: exit 1" 1 'bridge said 504\): no answer in 5 s \(the tab had written [0-9]+ chars\)'
  waitfor "grep -q 'stop clicked (timeout)' '$BR_LOG'" 50
  c "2.5 ... the script clicked the stop button" grep -q 'stop clicked (timeout)' "$BR_LOG"
  IN=$(req 'after the stop') x "$LLM" --bridge "$BR"
  t "2.6 the next question works again" 0 'You said \(14 chars\): after the stop'
  IN=$(req 'STOP ME') x "$LLM" --bridge "$BR" --timeout 60
  t "2.7 the answer is stopped in the tab (stop button gone, no feedback row): exit 1, said so" 1 'the answer ended without its finished mark .*; [0-9]+ chars were written'
  c "2.7 ... in seconds, not after the 60 s timeout (took $SEC)" bash -c "(( \$(echo '$SEC < 20' | bc) ))"
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.8 model and effort not set: the page's own model is left as it is" 0 'model: Grok 4\.7 \(Bedrock\), effort: -'
  IN=$(req 'WHERE') x "$LLM" --bridge "$BR"
  t "2.9 after 新對話 the address is ?inboxId=...&conversation=... and the #aos is gone" 0 'address: \?inboxId=[0-9a-f-]+&conversation=[0-9a-f-]+"'
  IN=$(req 'RELOAD ME') x "$LLM" --bridge "$BR"
  t "2.9 (the page reloads after this answer, on that address without #aos)" 0 'RELOAD ME'
  sleep 3; online
  IN=$(req 'after the reload') x "$LLM" --bridge "$BR"
  t "2.9 ... the reloaded tab is still the aos tab (sessionStorage) and answers" 0 'You said \(16 chars\): after the reload'
  IN=$(req 'ALL CHATS') x "$LLM" --bridge "$BR"
  t "2.10 (the tab goes to the all-chats view after this answer)" 0 'ALL CHATS'
  sleep 2.5
  IN=$(req 'from the chats view') x "$LLM" --bridge "$BR"
  t "2.10 ... a question on the all-chats view: the side list's 新對話 (not the page's other one), answered" 0 'You said \(19 chars\): from the chats view'
  c "2.11 the chats are kept by default (nothing deleted, nothing said about deleting)" bash -c "! grep -q -e 'chat deleted' -e 'chat kept although' -e 'chat not deleted' '$BR_LOG'"
  IN=$(req 'LOG ME OUT') x "$LLM" --bridge "$BR"
  t "2.12 (the fake page answers, then goes to its login page)" 0 'You said|bye'
  sleep 2.5
  IN=$(req 'are you logged in') x "$LLM" --bridge "$BR"
  t "2.12 logged out (no input box, no side list): exit 1 'login expired'" 1 'login expired'
  c "2.13 the bridge log has no question text from the page run" bash -c "! grep -q -e 'only reply ok' -e '中文第一行' '$BR_LOG'"
  done_with

  browser B 'inject=1&draft=someone%20typing'
  online
  IN=$(req 'do not overwrite') x "$LLM" --bridge "$BR"
  t "2.14 someone is typing in the aos tab: exit 1, the text left as it is" 1 'the input box already has text in it'
  done_with

  browser C 'inject=1&view=chats'
  online
  c "2.15 a tab opened on the all-chats page goes back to the chat page by itself" grep -q 'script: on the all-chats page; going back' "$BR_LOG"
  IN=$(req 'after going back') x "$LLM" --bridge "$BR"
  t "2.15 ... and answers" 0 'You said \(16 chars\): after going back'
  done_with

  mkscript
  browser D 'inject=1&keep=0'
  online
  IN=$(req 'delete me after') x "$LLM" --bridge "$BR"
  t "2.16 keep chats off (the menu value): still answered" 0 'You said \(15 chars\): delete me after'
  waitfor "grep -q 'chat deleted' '$BR_LOG'" 150
  c "2.16 ... then this chat was deleted: menu, 刪除對話, 確認, waited for 刪除成功 (2.5 s late)" grep -q 'script: chat deleted$' "$BR_LOG"
  IN=$(req 'HOW MANY CHATS') x "$LLM" --bridge "$BR"
  t "2.16 ... the side list has the 2 old chats and this one only" 0 'chats in the side list: 3; old ones still there: 2'
  waitfor "[ \$(grep -c 'script: chat deleted' '$BR_LOG') -ge 2 ]" 150
  IN=$(req 'NEW ID please') x "$LLM" --bridge "$BR"
  waitfor "grep -q 'chat not deleted' '$BR_LOG'" 100
  c "2.17 the address shows another conversation id after the answer: not deleted" grep -q 'chat not deleted: the tab now shows another chat' "$BR_LOG"
  IN=$(req 'UNMARKED please') x "$LLM" --bridge "$BR"
  waitfor "grep -q 'chat not deleted: could not tell' '$BR_LOG'" 150
  c "2.17 the side list does not show which item is this chat: not deleted" grep -q 'chat not deleted: could not tell which side-list item' "$BR_LOG"
  IN=$(req 'HOW MANY CHATS') x "$LLM" --bridge "$BR"
  t "2.17 ... nothing else was deleted: 2 old + the 2 kept + this one" 0 'chats in the side list: 5; old ones still there: 2'
  done_with

  mkscript '{deleteChat: null, errorBox: null, choicePanel: null}'
  browser E 'inject=1&keep=0'
  online
  IN=$(req 'no delete steps') x "$LLM" --bridge "$BR"
  waitfor "grep -q 'chat kept although' '$BR_LOG'" 50
  c "2.18 keep chats off but deleteChat null: answered, not deleted, one log line" bash -c "[ '$RC' = 0 ] && grep -q 'chat kept although \"keep chats\" is off: no deleteChat settings' '$BR_LOG'"
  IN=$(req 'TOO FAST') x "$LLM" --bridge "$BR"
  t "2.19 errorBox null and the page shows an error: exit 1 'no answer showed up' (not stuck)" 1 'no answer showed up in 6 s after sending'
  c "2.19 ... (took $SEC s, under 20)" bash -c "(( \$(echo '$SEC < 20' | bc) ))"
  IN=$(req 'ASK BACK') x "$LLM" --bridge "$BR"
  t "2.19 choicePanel null: the answer only, the panel left alone" 0 '^\{"text": "你還沒說要做什麼。先選一個方向。"\}$'
  done_with

  mkscript
  browser F 'inject=1' ''
  sleep 4
  IN=$(req 'not the aos tab') x "$LLM" --bridge "$BR"
  t "2.20 a tab opened without #aos does nothing: no tab polling (1)" 1 'no MaiGPT tab is polling'
  stop "$HB_PID"

  browser G 'inject=1'
  online
  ( req 'SLOW and then the tab closes' | timeout 60 "$LLM" --bridge "$BR" --timeout 60 > "$W/closed.out"; echo $? > "$W/closed.rc" ) &
  waitfor "grep -q 'sent, [0-9]* chars' '$BR_LOG'" 100
  sleep 2; stop "$HB_PID"
  waitfor "[ -s '$W/closed.rc' ]" 300
  c "2.21 the tab (Chrome) closes mid-answer: exit 1, 'went away'" bash -c "[ \"\$(cat '$W/closed.rc')\" = 1 ] && grep -q 'went away mid-answer' '$W/closed.out'"
  sleep 6

  mkscript "{model: 'Claude Sonnet 5.5', effort: '高', graceMs: -3000}"
  browser H 'inject=1&lateeffort=3000'
  online
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.22 model and effort set: picked in the new chat before the first message (the effort button shows up 3 s late)" 0 'model: Claude Sonnet 5\.5 \(Bedrock\), effort: 高'
  c "2.22 ... (log: model set, effort set)" bash -c "grep -q 'script: model set to Claude Sonnet 5.5' '$BR_LOG' && grep -q 'script: effort set to' '$BR_LOG'"
  IN=$(req 'WHICH MODEL again') x "$LLM" --bridge "$BR"
  t "2.22 ... the next new chat keeps them (the page remembers; the model is locked only once a chat has started)" 0 'model: Claude Sonnet 5\.5 \(Bedrock\), effort: 高'
  IN=$(req 'SLOW') x "$LLM" --bridge "$BR" --timeout 8
  t "2.23 the script's own limit (here 3 s before the bridge's): exit 1, said so" 1 "no finished answer in [3-5] s \(the script's own limit\)"
  c "2.23 ... and it clicked stop" grep -q 'stop clicked (own limit)' "$BR_LOG"
  done_with

  mkscript "{model: 'No Such Model'}"
  browser I 'inject=1'
  online
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.24 a model that is not in the list: exit 1, nothing sent, the choices listed" 1 'model "No Such Model" is not in the model list \(choices: Claude Haiku 5\.5, .*Grok 4\.7\); not sent'
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.24 ... again (the list was closed again)" 1 'is not in the model list'
  done_with

  mkscript "{model: 'GPT-6.1'}"
  browser J 'inject=1'
  online
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.25 a model name that fits two choices (GPT-6.1 Sol, Terra): exit 1, not a guess" 1 'model "GPT-6\.1" matches more than one choice'
  done_with

  mkscript "{effort: '高'}"
  browser K 'inject=1'
  online
  IN=$(req 'WHICH MODEL') x "$LLM" --bridge "$BR"
  t "2.26 effort set but the model (Grok) does not think: exit 1, not sent" 1 'effort "高" is set but no thinking-effort button showed up in 5 s \(model "Grok 4\.7"'
  done_with

  mkscript '{setInput(el, t) { el.value = t; }}'
  browser L 'inject=1'
  online
  IN=$(req 'typed without an input event') x "$LLM" --bridge "$BR"
  t "2.27 typing the page does not take (no input event): exit 1, said so" 1 'the send button stayed disabled after typing: the page did not take the text'
  IN=$(req 'again') x "$LLM" --bridge "$BR"
  t "2.27 ... the box was emptied (the next one fails the same way, not as 'someone typing')" 1 'the send button stayed disabled'
  done_with

  mkscript '{maxChars: 3000}'
  browser M 'inject=1&maxlength=1500'
  online
  IN=$(req "$(long 4000)") x "$LLM" --bridge "$BR"
  t "2.28 longer than CONFIG.maxChars: exit 1 before anything is sent" 1 'input too long: [0-9]+ chars, limit 3000 \(CONFIG.maxChars\); not sent'
  IN=$(req "$(long 2000)") x "$LLM" --bridge "$BR"
  t "2.28 longer than the input box's maxlength: exit 1, not sent" 1 "input too long: [0-9]+ chars, limit 1500 \(the input box's maxlength\); not sent"
  IN=$(req 'short one') x "$LLM" --bridge "$BR"
  t "2.28 ... a short one still goes through" 0 'You said \(9 chars\): short one'
  done_with

  mkscript
  browser N 'inject=1&cut=1500&block=1000'
  online
  IN=$(req "$(long 2000)") x "$LLM" --bridge "$BR"
  t "2.29 the page cuts what is typed: exit 1, said how much it kept, not sent" 1 'input too long: [0-9]+ chars, but the input box kept 1500 \(cut by the page\); not sent'
  IN=$(req "$(long 1200)") x "$LLM" --bridge "$BR"
  t "2.30 the page refuses to send (no new question shows up): exit 1 well before the timeout" 1 'the page did not take the message: no new question showed up within 10 s after sending \([0-9]+ chars'
  c "2.30 ... (took $SEC s, under 25)" bash -c "(( \$(echo '$SEC < 25' | bc) ))"
  IN=$(req 'short one') x "$LLM" --bridge "$BR"
  t "2.30 ... a short one still goes through (the box was not left full)" 0 'You said \(9 chars\): short one'
  done_with

  mkscript
  browser P 'inject=1&research=1'
  online
  IN=$(req 'only reply ok') x "$LLM" --bridge "$BR"
  t "2.31 the 深度研究 tag was left on: removed with its × first, then a plain answer" 0 '^\{"text": "You said \(13 chars\): only reply ok"\}$'
  c "2.31 ... (log: deep research tag removed)" grep -q 'script: deep research tag removed before sending' "$BR_LOG"
  done_with

  browser Q 'inject=1&research=stuck'
  online
  IN=$(req 'only reply ok') x "$LLM" --bridge "$BR"
  t "2.32 the 深度研究 tag cannot be removed: exit 1, not sent" 1 'the 深度研究 \(deep research\) tag is on and could not be removed; not sent'
  done_with

  browser R 'inject=1&freeze=12000'
  online
  IN=$(req "$(long 30000)") CAP=90 x "$LLM" --bridge "$BR"
  t "2.33 a long message freezes the page 12 s (bridge gone limit 4 s, sentMs 10 s): still answered" 0 '^\{"text": "You said \(30000 chars\)'
  done_with

  c "2.34 no browser console shows a script error" bash -c "! grep -il 'Uncaught' '$W'/browser-*.log"
  stop "$BR_PID"; stop "$WS_PID"
  c "2.34 the bridge log has no BUG line" bash -c "! grep -q BUG '$W'/b4.log"
fi

# ---------------------------------------------------------------------------------------------------------------
echo; echo "# 3. a dedicated llm kernel (limit 1, model maigpt = maigpt-llm) and an agent asking through it"
if [ -z "$PROTO" ]; then
  echo "SKIP 3.* no --proto (a git-archive copy of proto9/experiments/agent-1207)"
else
  C=$PROTO/aoscall
  start_bridge b5 --gone 4
  start_fake f7 --mode echo
  K=$W/K
  "$PROTO/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!; BG+=("$KP")
  waitfor "[ -S '$K/kernel/.sock' ]" 100
  LS=$W/maigpt-lk; mkdir -p "$LS/llm"; ln -s "$PROTO/llm-kernel" "$LS/.exec"
  cat > "$LS/llm/conf.json" <<EOF
{"limit": 1,
 "models": [
  {"name": "maigpt", "about": "MaiGPT through the bridge and the browser tab (no tools)", "llm": ["$LLM", "--bridge", "$BR", "--timeout", "180"], "flags": [], "timeout": 240}
 ]}
EOF
  x "$C" "$K" kernel exec "$LS"; L=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
  t "3.1 kernel exec <a source folder whose .exec is llm-kernel, limit 1> -> the llm kernel L" 0 '^maigpt-lk$'
  waitfor "[ -S '$L/.sock' ]" 100
  x "$C" "$L" llm models; t "3.1 L llm models: maigpt" 0 '^maigpt	MaiGPT through the bridge'
  x "$C" "$L" llm queue; t "3.1 L llm queue: running 0/1 waiting 0 (limit 1)" 0 '^running 0/1 waiting 0$'
  AS=$W/maigpt-user; mkdir -p "$AS/agent"; ln -s "$PROTO/agent-src" "$AS/.exec"; echo "$PROTO/fake-llm" > "$AS/agent/llm"
  echo "Answer briefly." > "$AS/agent/system.md"
  x "$C" "$K" kernel exec "$AS"; A=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
  t "3.2 an agent (the one he picks)" 0 '^maigpt-user$'
  waitfor "[ -S '$A/.sock' ]" 100
  x "$C" "$A" agent llm set "$L" llm call --model maigpt --from maigpt-user
  t "3.2 X agent llm set <L> llm call --model maigpt --from maigpt-user" 0 ''
  CAP=60 x "$C" "$A" agent ask 'only reply ok'
  t "3.3 the agent asks: agent -> L -> maigpt-llm -> bridge -> the tab -> back (one full ask)" 0 'You said \(13 chars\): only reply ok'
  c "3.3 ... L's ledger has the call under the agent's name, rc 0, in/out null" bash -c "grep -h '\"from\": \"maigpt-user\"' '$L'/llm/ledger/* | grep -q '\"model\": \"maigpt\", \"in\": null, \"out\": null, .*\"rc\": 0'"
  stop "$FS_PID"
  start_fake f8 --mode slow --slow 4
  ( req 'first' | timeout 60 "$C" "$L" llm call --model maigpt --from one > "$W/q1.out"; echo $? > "$W/q1.rc" ) &
  waitfor "grep -q '^got' '$FS_OUT'" 100
  ( req 'second' | timeout 60 "$C" "$L" llm call --model maigpt --from two > "$W/q2.out"; echo $? > "$W/q2.rc" ) &
  waitfor "'$C' '$L' llm queue | grep -q 'waiting 1'" 50
  x "$C" "$L" llm queue
  t "3.4 two calls at once: L sends one, the other waits in L (running 1/1 waiting 1)" 0 '^running 1/1 waiting 1$'
  waitfor "[ -s '$W/q1.rc' ] && [ -s '$W/q2.rc' ]" 300
  c "3.4 ... both answered in turn (0, 0)" bash -c "[ \"\$(cat '$W/q1.rc' '$W/q2.rc' | tr -d '\n')\" = 00 ] && grep -q 'You said (5 chars): first' '$W/q1.out' && grep -q 'You said (6 chars): second' '$W/q2.out'"
  c "3.4 ... the bridge never had two at once (nothing waited in its own line)" bash -c "! grep -q '[1-9] ahead in line' '$BR_LOG'"
  stop "$FS_PID"
  IN=$(req hi) x "$C" "$L" llm call --model maigpt --temperature 0.2; t "3.5 a flag the model does not take -> 2 (L)" 2 'temperature'
  IN=$(req hi) x "$C" "$L" llm call --model maigpt --from x
  t "3.6 no tab polling: L passes on 1 with maigpt-llm's reason" 1 'model "maigpt" failed \(exit 1\).*|maigpt-llm: not answered'
  start_fake f9 --mode echo
  mkdir -p "$W/h"; cp "$ME/only-from-hook" "$W/h/only-from-hook"; echo maigpt-user > "$W/h/only-from-hook.allow"
  x "$C" "$L" llm hook before_call add -b "$W/h/only-from-hook"; t "3.7 the optional hook: L llm hook before_call add -b only-from-hook" 0 '^only-from-hook$'
  IN=$(req hi) x "$C" "$L" llm call --model maigpt --from mallory
  t "3.7 ... a call from a name not on the list -> 5, blocked" 5 'blocked by before_call hook only-from-hook: only-from-hook: "mallory" may not use MaiGPT'
  IN=$(req hi) x "$C" "$L" llm call --model maigpt
  t "3.7 ... no --from (-) -> 5 too" 5 '"-" may not use MaiGPT'
  CAP=60 x "$C" "$A" agent ask 'still allowed'
  t "3.7 ... the agent on the list still gets through" 0 'You said \(13 chars\): still allowed'
  stop "$FS_PID"
  kill "$KP"; waitfor "! kill -0 $KP 2>/dev/null" 100
  c "3.8 the kernel ended; L and the agent with it" waitfor "[ -z \"\$(pgrep -f '$K/')\" ]" 100
  stop "$BR_PID"
  c "3.8 no BUG line in the bridge log" bash -c "! grep -q BUG '$W'/b5.log"
fi

cleanup
sleep 0.5
LEFT=$(pgrep -af -- "$W" | grep -v -e 'test\.sh' -e pgrep)
c "9. nothing left running from this test (pgrep -f <work dir>)" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
