#!/bin/bash
# test.sh: checks maigpt.user.js (the page half of a webchat proc, line p9-wca-1210) end to end: 2) the script in a throwaway headless Chromium on fake-chat.html, working for a real webchat proc W started from a clean copy of the agent-1207 prototype (skipped without --proto, or when no headless Chromium is found). Prints PASS/FAIL per item and the totals. 3) a wca (defs/wca-fake, its llm webchat-llm) asking through such a W and the script (skipped as 2).
# usage: test.sh <work dir (new or empty; left in place)> [--proto <a copy of proto9/experiments/agent-1207>] [--headless <chrome-headless-shell>|none]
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
# x: run a command (capped), stdin = $IN; OUT (stdout and stderr), RC
x() { OUT=$(printf '%s' "${IN-}" | timeout -k 2 "${CAP:-40}" "$@" 2>&1); RC=$?; }
# t NAME RC ERE: the last x returned RC and its output matches ERE
t() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -qE -- "$3"; then ok "$1"; else no "$1" "rc $RC (want $2), out: ${OUT:0:300}"; fi; }
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.1; done; return 1; }
stop() { kill "$1" 2>/dev/null; wait "$1" 2>/dev/null; }

echo; echo "# 2. maigpt.user.js on fake-chat.html in a throwaway headless Chromium, working for a webchat proc"
if [ -z "$HL" ]; then HL=$(ls -d "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell 2>/dev/null | tail -1); fi
if [ -z "$PROTO" ]; then
  echo "SKIP 2.* no --proto (a copy of proto9/experiments/agent-1207 to start the webchat proc from)"
elif [ "$HL" = none ] || [ ! -x "$HL" ]; then
  echo "SKIP 2.* no headless Chromium found (give --headless <chrome-headless-shell>)"
else
  echo "     headless: $HL"
  AOSD=$(cd "$PROTO/../../aos" && pwd); export PATH=$AOSD:$PATH      # the aos command; rq = aos req, ex = aos exec, errors merged into stdout
  mkdir -p "$W/bin"
  printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"
  printf '#!/bin/sh\nexec "%s" exec "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/ex"
  chmod +x "$W/bin/rq" "$W/bin/ex"; C=$W/bin/rq; CX=$W/bin/ex
  K=$W/K; S=$W/S
  WEB=$W/web; mkdir -p "$WEB"; cp "$ME"/fake-chat.html "$ME"/fake-chat.js "$ME"/fake-chat-side.js "$ME"/fake-env.js "$ME"/gm-shim.js "$WEB/"
  python3 -I -c '
import functools, http.server, sys
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=sys.argv[1]))
open(sys.argv[2], "w").write(str(s.server_address[1]))
s.serve_forever()' "$WEB" "$W/web.port" & WS_PID=$!; BG+=("$WS_PID")
  waitfor "[ -s '$W/web.port' ]" 50; WEBP=$(cat "$W/web.port")
  # the webchat proc W: the source folder S (its .exec links to the prototype's webchat), a kernel, kernel exec S.
  # Its port is fixed (a free one picked now): W is stopped and started once below and the script keeps the one address.
  PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
  mkdir -p "$S/webchat"; ln -sfn "$PROTO/webchat" "$S/.exec"
  echo '{"port": '$PORT', "limit": null, "running": 1, "gap": 0, "timeout": 60, "features": ["rm", "model", "effort"], "gone": 3}' > "$S/webchat/conf.json"
  "$PROTO/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!; BG+=("$KP")
  waitfor "[ -S '$K/.sock' ]" 100
  x "$C" "$K" kernel exec "$S"; WC=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
  up() { waitfor "[ -S '$WC/.sock' ] && [ -s '$WC/webchat/port' ]" 200; }
  up
  wc() { x "$C" "$WC" webchat "$@"; }
  st1() { "$C" "$WC" webchat status 2>/dev/null | head -1; }
  # two conversations W knows that the script never opened (as if made by hand): c1 = the page's f1 (the fake has it with ?seed=1), c2 = f99 (not on the page)
  "$C" "$WC" ctl stop > /dev/null 2>&1; waitfor "[ ! -e '$WC/state' ]" 200
  python3 -c '
import json, sys, time
e = {"page": None, "t0": time.time(), "last": None, "from": "-", "model": None, "effort": None}
json.dump({"next": 3, "convs": {"c1": dict(e, page="f1"), "c2": dict(e, page="f99")}}, open(sys.argv[1], "w"))' "$WC/webchat/convs.json"
  x "$C" "$K" kernel start "$(basename "$WC")"; up
  # mkscript [OVERRIDES]: maigpt.user.js as it is (the real CONFIG), with fake-config.js put right after the CONFIG block
  # (W's port, quicker timings, and OVERRIDES, a JS object literal for this test browser; none = {})
  mkscript() {
    python3 -c '
import re, sys
src, conf, port, over, out = sys.argv[1:6]
s = open(src, encoding="utf-8").read(); c = open(conf, encoding="utf-8").read()
c = c.replace("WEBCHAT-PORT", port).replace("TEST-OVERRIDES", over)
s2, n = re.subn(r"(  // ==/CONFIG==\n)", lambda m: m.group(1) + c, s)
assert n == 1, "no CONFIG block"
open(out, "w", encoding="utf-8").write(s2)' "$ME/maigpt.user.js" "$ME/fake-config.js" "$PORT" "${1:-{\}}" "$WEB/maigpt.test.user.js"
  }
  mkscript
  browser() {    # browser NAME QUERY [HASH]: a new headless browser with its own new profile; HB_PID
    "$HL" --no-sandbox --disable-web-security --user-data-dir="$W/prof-$1" \
      "http://127.0.0.1:$WEBP/fake-chat.html?$2${3-#aos}" > "$W/browser-$1.log" 2>&1 & HB_PID=$!; BG+=("$HB_PID")
  }
  done_with() { stop "$HB_PID"; sleep "${1:-2}"; }     # close this browser (a pause for W to see it go)
  nconv() { "$C" "$WC" webchat ls 2>/dev/null | grep -c .; }

  c "2.0 the test copy keeps the real CONFIG (real selectors; the fake page is built like the real one)" grep -qF "input: 'textarea[name=\"text\"]'" "$WEB/maigpt.test.user.js"
  c "2.0 ... with only fake-config.js laid over it" grep -q '^  Object.assign(CONFIG, {$' "$WEB/maigpt.test.user.js"
  c "2.0 the script's header: @match https://MAIGPT-HOST-FILL-ME/maigpt* and @noframes" \
    bash -c "grep -q '^// @match        https://MAIGPT-HOST-FILL-ME/maigpt\*$' '$ME/maigpt.user.js' && grep -q '^// @noframes' '$ME/maigpt.user.js'"
  c "2.0 the script's header: @version 0.3.4 and @run-at document-start" \
    bash -c "grep -q '^// @version      0.3.4$' '$ME/maigpt.user.js' && grep -q '^// @run-at       document-start$' '$ME/maigpt.user.js'"
  c "2.0 the shipped frames setting is 'pump'" grep -q "^    frames: 'pump'," "$ME/maigpt.user.js"
  wc status; t "2.0 (setup) no tab yet: W says offline" 0 '^offline$'
  browser A 'inject=1&seed=1'
  c "2.1 the script in the #aos tab starts polling: W's status is idle" waitfor '[ "$(st1)" = idle ]' 150
  wc new; t "2.2 new: the next id (c3; c1, c2 were put in by hand)" 0 '^c3$'
  wc send --conv c3 first one; t "2.2 send --conv c3: new chat opened, typed, sent, the answer read back (exit 0, turn 1 of f2)" 0 '^turn 1 on f2: you said 9 chars, ends first one$'
  wc send --conv c3 second; t "2.3 the same conversation again: turn 2, the same chat f2" 0 '^turn 2 on f2: '
  wc send --conv c3 WHERE; t "2.3 ... the tab's address is still ?conversation=f2 (no reload needed)" 0 '^address: \?conversation=f2$'
  c "2.3 ... and W did not ask the tab to open it again (no 'opening a chat' in W/log yet)" bash -c "! grep -q 'opening a chat by its address' '$WC/log'"
  wc send -j other; t "2.4 another conversation (no --conv): a new chat f3, W's id c4" 0 '^\{"conv": "c4", "text": "turn 1 on f3: '
  wc send --conv c3 back; t "2.4 back to the first: the tab opens f2 by its address, reloads, takes the job again, turn 4 of f2" 0 '^turn 4 on f2: you said 4 chars, ends back$'
  c "2.4 ... W/log says the tab opened a chat by its address" grep -q 'opening a chat by its address' "$WC/log"
  wc send --conv c4 again; t "2.4 and over to the second one: turn 2 of f3" 0 '^turn 2 on f3: '
  wc rm c3; t "2.5 rm c3 (a chat the script opened): 0" 0 ''
  wc send --conv c4 HOW MANY CHATS; t "2.5 ... the side list lost f2 (f1, the seeded old one, and f3 are left)" 0 '^chats in the side list: f1 f3$'
  wc ls; c "2.5 ... and W's ls has no c3" bash -c "! printf '%s\n' '$OUT' | cut -f1 | grep -qx c3"
  wc rm c1; t "2.6 rm c1 (a chat on the page the script did not open): 1, said so" 1 'not a chat this script opened'
  wc send --conv c4 HOW MANY CHATS; t "2.6 ... the old chat f1 is still in the side list" 0 '^chats in the side list: f1 f3$'
  wc ls; c "2.6 ... and W still knows c1" bash -c "printf '%s\n' '$OUT' | cut -f1 | grep -qx c1"
  wc send --conv c2 never sent; t "2.7 c2 is a chat the page does not have (f99): the tab opens it, finds no messages: 4" 4 'chat did not open'
  wc send --conv c4 HOW MANY CHATS; t "2.7 ... nothing was sent: the side list has no new chat" 0 '^chats in the side list: f1 f3$'
  wc ls; c "2.7 ... W forgot c2" bash -c "! printf '%s\n' '$OUT' | cut -f1 | grep -qx c2"
  wc send --conv c4 -t 3 SLOW; t "2.10 a slow answer, -t 3: the answer is not whole, 3" 3 ''
  c "2.10 ... the script pressed stop in the tab (W/log: stop clicked)" waitfor "grep -q 'script: .*stop clicked' '$WC/log'" 50
  wc send --conv c4 after the stop; t "2.10 ... the next one works again" 0 '^turn [0-9]+ on f3: '
  done_with
  N8=$(nconv)
  browser B 'inject=1&draft=someone%20typing'
  c "2.8 (setup) the tab with a person's text already in its box polls" waitfor '[ "$(st1)" = idle ]' 150
  wc send hello; t "2.8 text already in the input box: 1, not overwritten" 1 'input box already has text'
  wc send hello again; t "2.8 ... still 1 the second time (the text is still there)" 1 'input box already has text'
  c "2.8 ... and no conversation id was kept for them" [ "$(nconv)" = "$N8" ]
  done_with
  browser C 'inject=1'
  c "2.9 (setup) a plain aos tab polls" waitfor '[ "$(st1)" = idle ]' 150
  wc send LOG ME OUT; t "2.9 LOG ME OUT: answered (the page goes to its login page 2 s later)" 0 '^bye$'
  sleep 2.5
  wc send are you logged in; t "2.9 logged out (no input box, no side list): 5, login expired" 5 'login expired'
  wc status; t "2.9 ... W says offline, and why on the next line" 0 '^offline$'
  c "2.9 ... the reason is the person needed" bash -c "[ \"\$(sed -n 2p '$WC/webchat/status')\" != '' ] && grep -q 'person is needed' '$WC/webchat/status'"
  wc send again; t "2.9 ... a send now: 5 at once" 5 ''
  done_with
  . "$ME/test-page.sh"      # 2.11 on: what the script does with the page (sizes, errors, model and effort, ...)
  c "2.98 W/log: no BUG line, none of the test sentences sent" bash -c "! grep -q -e BUG -e 'first one' -e 'someone%20typing' -e 'never sent' '$WC/log'"
  kill "$KP"; waitfor "! kill -0 $KP 2>/dev/null" 100
  c "2.99 the kernel ended; W with it" waitfor "[ -z \"\$(pgrep -f '$K/')\" ]" 100
fi

echo; echo "# 3. a wca asking through the webchat proc and the script (defs/wca-fake of --proto, its llm webchat-llm <W>)"
if [ -z "$PROTO" ] || [ "$HL" = none ] || [ ! -x "$HL" ]; then
  echo "SKIP 3.* (as section 2)"
else
  K=$W/K3; S=$W/S3; PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
  mkdir -p "$S/webchat"; ln -sfn "$PROTO/webchat" "$S/.exec"
  echo '{"port": '$PORT', "limit": null, "running": 1, "gap": 0, "timeout": 60, "features": ["rm"], "gone": 3}' > "$S/webchat/conf.json"
  "$PROTO/kernel" "$K" > "$W/kernel3.log" 2>&1 & KP=$!; BG+=("$KP")
  waitfor "[ -S '$K/.sock' ]" 100
  x "$C" "$K" kernel exec "$S"; WC=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1); up
  mkscript; browser WCA3 'inject=1'     # a new profile of its own (2's names are taken)
  c "3.0 (setup) the tab polls the second W" waitfor '[ "$(st1)" = idle ]' 150
  A=$W/A3; cp -r "$PROTO/defs/wca-fake" "$A"; ln -sfn "$PROTO/agent-src" "$A/.exec"; ln -sfn "$PROTO/tools/echo" "$A/agent/tools/echo"
  echo "$PROTO/webchat-llm $WC" > "$A/agent/llm"
  x "$C" "$K" kernel exec "$A"; X=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
  waitfor "[ \"\$('$C' '$X' agent status 2>/dev/null | head -1)\" = idle ]" 100
  x "$C" "$X" ext ls; t "3.1 the agent is a wca (X ext ls has wca)" 0 '^wca$'
  x "$C" "$X" agent ask first wca words; t "3.2 ask -> 0: a new chat, the whole conversation pasted" 0 '^turn 1 on f[0-9]+: '
  F1=$(printf '%s\n' "$OUT" | grep -o 'on f[0-9]*' | cut -c4-)
  x "$C" "$X" agent ask second; t "3.3 ask again -> 0: turn 2 of the same chat (only the new message went)" 0 "^turn 2 on $F1: "
  x "$C" "$X" wca conv; t "3.3 ... X wca conv: W TAB its id" 0 "^$WC$(printf '\t')c[0-9]+\$"
  x "$C" "$X" wca new; t "3.4 X wca new -> 0" 0 ''
  x "$C" "$X" agent ask third; t "3.4 ... the next ask: turn 1 of a new chat" 0 '^turn 1 on f[0-9]+: '
  F2=$(printf '%s\n' "$OUT" | grep -o 'on f[0-9]*' | cut -c4-)
  x "$C" "$X" agent ask HOW MANY CHATS; t "3.4 ... the old chat was taken off the side list, the new one is there" 0 "^chats in the side list: "
  c "3.4 ... (the list: $OUT)" bash -c "printf '%s\n' '$OUT' | grep -qw '$F2' && ! printf '%s\n' '$OUT' | grep -qw '$F1'"
  x "$CX" "$A" agent ask one-shot words; t "3.5 the one-shot S agent ask -> 0: a chat of its own" 0 '^turn 1 on f[0-9]+: '
  F3=$(printf '%s\n' "$OUT" | grep -o 'on f[0-9]*' | cut -c4-)
  x "$C" "$X" agent ask HOW MANY CHATS; t "3.5 ... (the side list again)" 0 "^chats in the side list: "
  c "3.5 ... the one-shot's chat was taken off after the answer (the list: $OUT)" bash -c "[ '$F3' != '$F2' ] && printf '%s\n' '$OUT' | grep -qw '$F2' && ! printf '%s\n' '$OUT' | grep -qw '$F3'"
  c "3.98 X/log and W/log: none of the test sentences" bash -c "! grep -q -e 'first wca words' -e 'one-shot words' '$X/log' '$WC/log'"
  done_with
  kill "$KP"; waitfor "! kill -0 $KP 2>/dev/null" 100
  c "3.99 the kernel ended; W and the wca with it" waitfor "[ -z \"\$(pgrep -f '$K/')\" ]" 100
fi
cleanup
sleep 0.5
LEFT=$(pgrep -af -- "$W" | grep -v -e 'test\.sh' -e pgrep)
c "9. nothing left running from this test (pgrep -f <work dir>)" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
