# test-page.sh: items 2.11 on of test.sh (sourced by it, in its section 2): what maigpt.user.js does with the page -- sizes, the page's errors, the ask-back panel, model and effort, its own limits, a stopped answer, a tab that goes away, the 深度研究 tag, a frozen page. Not a script of its own; the helpers (wc, st1, mkscript, browser, done_with, c, t) are test.sh's. Old numbers (the 12-09 section 2) are in brackets.
online() { waitfor "curl -s -H 'X-Aos-Bridge: 1' http://127.0.0.1:$PORT/status | grep -q '\"polling\": [1-9]'" 150; }
fresh() { mkscript "$2"; browser "$1" "inject=1${3}"; online; }     # fresh NAME OVERRIDES [&QUERY]: a new aos tab with the script as it is, OVERRIDES laid over
bigf() { python3 -c 'import sys; open(sys.argv[2], "w", encoding="utf-8").write("x" * int(sys.argv[1]))' "$1" "$W/big.txt"; }
big() { OUT=$(timeout -k 2 "${CAP:-90}" "$C" "$WC" webchat send "$@" < "$W/big.txt" 2>&1); RC=$?; }      # big FLAGS: the message is $W/big.txt (stdin)

fresh D '{}'
python3 -c '
import sys
t = "中文第一行\n第二行 \"引號\" \\ 反斜線\n" + "長字" * 2500 + "\nend ECHO ALL"
open(sys.argv[1], "w", encoding="utf-8").write(t)' "$W/chinese.txt"
OUT=$(timeout 60 "$C" "$WC" webchat send < "$W/chinese.txt" 2>&1); RC=$?
printf '%s' "$OUT" > "$W/chinese.got"
c "2.11 [2.2] Chinese, newlines, quotes and 5000 more chars typed and read back unchanged: 0" bash -c "[ '$RC' = 0 ] && cmp -s '$W/chinese.txt' '$W/chinese.got'"
bigf 300000; big
t "2.12 [2.2] exactly 300000 chars (CONFIG.maxChars as shipped): sent and answered, 0" 0 '^turn 1 on f[0-9]+: you said 300000 chars, ends xxxx'
bigf 300001; big
t "2.13 [2.2] 300001 chars: 1, not sent, says the count and the limit" 1 'input too long: 300001 chars, limit 300000 \(CONFIG.maxChars\); not sent'
wc send SORRY; t "2.14 [2.3] the page's error reply (text starts with 很抱歉，系統暫時無法處理您的請求): sent, so 3" 3 'page returned its error message: 很抱歉，系統暫時無法處理您的請求'
wc send 'quote it: 很抱歉，系統暫時無法處理您的請求'; t "2.15 [2.3] ... an answer that only quotes that sentence is an answer: 0" 0 '^turn 1 on f[0-9]+: you said 26 chars'
wc send TOO FAST please; t "2.16 [2.3] the page shows an error line (errorBox set): 3 with its text" 3 'MaiGPT said: 請求太頻繁，請稍後再試 \(429\)'
wc send ASK BACK please; t "2.17 [2.4] MaiGPT asks back with a panel (choicePanel set): 0, the answer plus the panel's question and options" 0 '\[MaiGPT asks back\]'
c "2.17 ... the panel's text is in it, and it was closed with 略過 (W/log)" bash -c "printf '%s' '$OUT' | grep -q -e '你希望這支程式做什麼' && grep -q 'asked back with a panel' '$WC/log'"
wc send ASK BACK EMPTY; t "2.17 an answer with no text, only the panel (as seen 12-09): 0, the panel's question and options are the answer" 0 '^\[MaiGPT asks back\]$'
c "2.17 ... (its options too)" bash -c "printf '%s' '$OUT' | grep -q -e '^- 基礎練習$'"
wc send after the empty one; t "2.17 ... the panel was closed, the input box is back: the next one works" 0 '^turn [0-9]+ on f[0-9]+: you said 19 chars'
wc send ASK BACK LATE; t "2.17 a panel that shows only after the answer was taken: 0, the answer alone" 0 '^你還沒說要做什麼。先選一個方向。$'
sleep 4; wc send after the late one; t "2.17 ... the next job closes it first and works (W/log says so)" 0 '^turn [0-9]+ on f[0-9]+: you said 18 chars'
c "2.17 ... (W/log)" grep -q 'ask-back panel left from before was closed' "$WC/log"
T0=$(date +%s); wc send STOP ME; t "2.18 [2.7] the answer is stopped in the tab (stop button gone, no feedback row): 3, said so" 3 'the answer ended without its finished mark .*; [0-9]+ chars were written'
c "2.18 ... in seconds, not after the 60 s timeout (took $(( $(date +%s) - T0 )) s)" [ $(( $(date +%s) - T0 )) -lt 20 ]
wc send WHICH MODEL; t "2.19 [2.8] no model or effort given: the page's own model is left as it is" 0 'model: Grok 4\.7 \(Bedrock\), effort: -$'
wc send RELOAD ME; t "2.20 [2.9] (the page reloads after this answer, on an address without #aos)" 0 '^turn 1 on f'
sleep 3; online
wc send after the reload; t "2.20 ... the reloaded tab is still the aos tab (sessionStorage) and answers" 0 'you said 16 chars'
wc send ALL CHATS; t "2.21 [2.10] (the tab goes to the all-chats view after this answer)" 0 '^turn 1 on f'
sleep 2.5
wc send from the chats view; t "2.21 ... a send on the all-chats view: it goes back by itself (the side list's 新對話), 0" 0 'you said 19 chars'
c "2.21 ... W/log says so" grep -q 'script: .*on the all-chats page' "$WC/log"
wc send -j UNMARKED; U=$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["conv"])')
wc rm "$U"; t "2.22 [2.17] rm of a chat whose side-list item does not show which it is: 1, not deleted" 1 'chat not deleted: could not tell which side-list item'
wc ls; c "2.22 ... W still has it" bash -c "printf '%s\n' '$OUT' | cut -f1 | grep -qx '$U'"
done_with

fresh E '{deleteChat: null, errorBox: null, choicePanel: null}'
wc send -j no delete steps; U=$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["conv"])')
wc rm "$U"; t "2.23 [2.18] deleteChat null: rm -> 1, said so" 1 'the script has no deleteChat settings'
T0=$(date +%s); wc send TOO FAST; t "2.23 [2.19] errorBox null and the page shows an error: 3 'no answer showed up' (not stuck)" 3 'no answer showed up in 6 s after sending'
c "2.23 ... (took $(( $(date +%s) - T0 )) s, under 20)" [ $(( $(date +%s) - T0 )) -lt 20 ]
wc send ASK BACK; t "2.23 [2.19] choicePanel null: the answer only, the panel left alone" 0 '^turn|^你還沒說要做什麼。先選一個方向。$'
c "2.23 ... (no 'asked back' in the text)" bash -c "! printf '%s' '$OUT' | grep -q 'MaiGPT asks back'"
done_with 6

browser F 'inject=1' ''
sleep 4
wc send not the aos tab; t "2.24 [2.20] a tab opened without #aos does nothing: no tab polling, 1 at once" 1 'offline'
stop "$HB_PID"

fresh G '{}'
N0=$(grep -c 'script: job [0-9]*: sent,' "$WC/log")
( timeout 60 "$C" "$WC" webchat send SLOW and then the tab closes > "$W/closed.out" 2>&1; echo $? > "$W/closed.rc" ) &
waitfor "[ \$(grep -c 'script: job [0-9]*: sent,' '$WC/log') -gt $N0 ]" 100
sleep 2; stop "$HB_PID"
waitfor "[ -s '$W/closed.rc' ]" 300
c "2.25 [2.21] the tab closes mid-answer (after sending): 3" bash -c "[ \"\$(cat '$W/closed.rc')\" = 3 ]"
sleep 4

fresh H '{}' '&lateeffort=3000'
wc send --model 'Claude Sonnet 5.5' --effort 高 WHICH MODEL; t "2.26 [2.22] --model and --effort: picked in the new chat before the first message (the effort button shows up 3 s late)" 0 'model: Claude Sonnet 5\.5 \(Bedrock\), effort: 高$'
c "2.26 ... (W/log: model set, effort set)" bash -c "grep -q 'script: model set to Claude Sonnet 5.5' '$WC/log' && grep -q 'script: effort set to' '$WC/log'"
wc send WHICH MODEL again; t "2.26 ... the next new chat keeps them (the page remembers; the model is locked only once a chat has started)" 0 'model: Claude Sonnet 5\.5 \(Bedrock\), effort: 高$'
wc send --model 'No Such Model' WHICH MODEL; t "2.28 [2.24] a model that is not in the list: 1, nothing sent, the choices listed" 1 'model "No Such Model" is not in the model list \(choices: Claude Haiku 5\.5, .*Grok 4\.7\); not sent'
wc send --model 'No Such Model' WHICH MODEL; t "2.28 ... again (the list was closed again)" 1 'is not in the model list'
wc send --model 'GPT-6.1' WHICH MODEL; t "2.29 [2.25] a model name that fits two choices (GPT-6.1 Sol, Terra): 1, not a guess" 1 'model "GPT-6\.1" matches more than one choice'
done_with

fresh I '{graceMs: -3000}'
wc send -t 8 SLOW; t "2.27 [2.23] the script's own limit (3 s before W's): 3, said so" 3 "no finished answer in [3-5] s \(the script's own limit\)"
c "2.27 ... and it clicked stop" waitfor "grep -q 'stop clicked (own limit)' '$WC/log'" 30
wc send --model 'Grok 4.7' --effort 高 WHICH MODEL; t "2.30 [2.26] an effort for a model that does not think: 1, not sent" 1 'effort "高" is set but no thinking-effort button showed up in 5 s \(model "Grok 4\.7"'
done_with

fresh L '{fillOrder: ["setter"], setInput(el, t) { el.value = t; }}'
wc send typed without an input event; t "2.31 [2.27] typing the page does not take (no input event): 1, said so" 1 'the send button stayed disabled after typing: the page did not take the text'
wc send again; t "2.31 ... the box was emptied (the next one fails the same way, not as 'someone typing')" 1 'the send button stayed disabled'
done_with

fresh L2 '{}' '&trusted=1'
wc send a page that takes only real typing from the browser; t "2.31b (0.3.3) the setter is not taken, the browser's insertText is: 0" 0 'you said 51 chars'
c "2.31b ... W/log: which way took it, and what the setter read back" grep -q 'script: job [0-9]*: typed with insertText; new chat ready in [0-9.]* s, its input box drawn anew; tried before: setter: read back 51 of 51 chars, box still on the page, send button disabled$' "$WC/log"
done_with
fresh L3 '{}' '&deaf=1'
wc send nothing types here; t "2.31c (0.3.3) no way is taken: 1; each way, the box, the button, the tab and where the script runs" 1 'tried setter: read back 18 of 18 chars, box still on the page, send button disabled; insertText: read back 18 of 18 .*; events: read back 18 of 18 .*; page: skipped, unsafeWindow is this window; tab (visible|hidden), window focus (yes|no); input boxes 1 shown of 1; send buttons 1 shown of 1; no GM_info, unsafeWindow is this window; new chat ready in'
wc send again; t "2.31c ... the box was emptied each time (the next one fails the same way, not as 'someone typing')" 1 'the send button stayed disabled after typing'
done_with
fresh L4 '{}' '&staybox=830'
wc send -j a new chat whose box is drawn anew; U=$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["conv"])'); t "2.31d (0.3.3) 新對話 as measured on the real page (new address at 0.4 s, the old box until 0.83 s, a gap, a new box): typed into the new one, 0 (0.3.2 typed into the old one: 1)" 0 'you said 34 chars'
c "2.31d ... W/log: typed at the first try, into the box drawn anew" bash -c "grep -q 'script: job [0-9]*: typed with setter; new chat ready in [0-9.]* s, its input box drawn anew$' '$WC/log' && ! grep -q 'replaced while typing' '$WC/log'"
wc send --conv "$U" the same chat; t "2.31d ... the same chat again (no new chat, no new box): 0" 0 'you said 13 chars'
c "2.31d ... (W/log has a typed-with-setter line with no new-chat note)" grep -q 'script: job [0-9]*: typed with setter$' "$WC/log"
done_with
fresh L6 '{readyMs: 1500}' '&staybox=4000'
wc send the old box stays 4 s; t "2.31f (0.3.3) the old box outlasts readyMs (taken) and is swapped while typing: typed again into the new one, 0" 0 'you said 21 chars'
c "2.31f ... W/log says the box was replaced, then typed" bash -c "grep -q 'the input box was replaced while typing with setter; typing again' '$WC/log' && grep -q 'typed with setter; new chat ready in [0-9.]* s, its input box the same as before; tried before: setter: read back 21 of 21 chars, box replaced by a new one' '$WC/log'"
done_with
fresh L7 '{}' '&decoy=1'
wc send hidden box and a lookalike button first; t "2.31g (0.3.3) a hidden box and a disabled lookalike send button first in the page: the shown ones are used, 0" 0 'you said 39 chars'
done_with
# 2.39: a tab nobody can see (hidden=1: no animation frames, 新對話's swap waits for them), 12-10 13:31 and 15:58; 0.3.4 ships frames 'pump'
nlog() { grep -c "$1" "$WC/log"; }
fresh H1 '{frames: null}' '&hidden=1'
T0=$(nlog 'script: job [0-9]*: typed with')
wc send a hidden tab; t "2.39a frames null (the page's requestAnimationFrame left alone), hidden: the old box is not used: 1 (notsent), says tab hidden and page frames left alone" 1 'no empty new chat within 5 s after clicking newChat \(the old input box is still shown; answers on the page 0; tab hidden, window focus no; .*; page frames left alone; the tab is hidden, so the old box was not used\)$'
c "2.39a ... and nothing was typed into the old box (no 'typed with' in W/log)" [ "$(nlog 'script: job [0-9]*: typed with')" = "$T0" ]
c "2.39a ... W/log says frames were left alone" grep -q "script: up in this tab; timers by worker; page frames left alone" "$WC/log"
done_with
fresh H2 '{frames: null}' '&hidden=1&seed=1&conversation=f1'
T0=$(nlog 'script: job [0-9]*: typed with')
wc send a hidden tab showing a chat; t "2.39b ... the tab showed a chat with answers: 1, no empty new chat, with the tab's facts" 1 'no empty new chat within 5 s after clicking newChat \(the old input box is still shown; answers on the page 1; tab hidden, window focus no; input boxes 1 shown of 1; .*; page frames left alone; the tab is hidden, so the old box was not used\)$'
c "2.39b ... nothing typed" [ "$(nlog 'script: job [0-9]*: typed with')" = "$T0" ]
done_with
fresh H3 '{}' '&hidden=1&seed=1&conversation=f1'
wc send -j pumped frames; U=$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["conv"])'); t "2.39c as shipped (frames 'pump', document-start), hidden, a chat with answers shown: 新對話 goes through: 0" 0 'you said 13 chars'
c "2.39c ... W/log: typed into the box drawn anew" grep -q 'script: job [0-9]*: typed with setter; new chat ready in [0-9.]* s, its input box drawn anew$' "$WC/log"
c "2.39c ... W/log: up line says the page's requestAnimationFrame is ours: yes, and the 5 s check too" bash -c "grep -q \"script: up in this tab; timers by worker; page frames pump, the page's requestAnimationFrame is ours: yes\" '$WC/log' && grep -q \"script: 5 s after load: page frames pump, the page's requestAnimationFrame is ours: yes\" '$WC/log'"
wc send --conv "$U" the same chat; t "2.39c ... the same chat again: 0" 0 'you said 13 chars'
done_with
fresh H4 '{}' '&hidden=1'
wc send hidden at the start; t "2.39d as shipped, hidden, an empty page: 新對話 (frames 4 times by the script's pump, between the jobs by the Worker's tick): 0" 0 'you said 19 chars'
done_with
fresh H5 "{newChatBy: 'address'}" '&hidden=1&seed=1&conversation=f1'
wc send by the address; t "2.39e newChatBy 'address' (frames as shipped): the tab loads a new chat page and W hands the job back: 0" 0 'you said 14 chars'
c "2.39e ... W/log: reloaded, then typed into the new page's box" bash -c "grep -q 'opening a new chat by the address (the tab reloads)' '$WC/log' && grep -q 'typed with setter; new chat by its address, ready in' '$WC/log'"
wc send by the address again; t "2.39e ... and again (a second reload): 0" 0 'you said 20 chars'
done_with
fresh H6 '{frames: null, readyMs: 1500}' '&staybox=4000'
wc send visible, frames null; t "2.39f frames null in a visible tab: the old box is still the way out (taken after readyMs), the old behaviour: 0" 0 'you said 20 chars'
c "2.39f ... W/log: typed, its input box the same as before" grep -q 'script: job [0-9]*: typed with setter; new chat ready in [0-9.]* s, its input box the same as before' "$WC/log"
done_with
fresh H7 '{}' '&late=1'
wc send a script that comes after the page; t "2.39g late=1 (the script loads at the end of <body>, as before), visible, as shipped: 0" 0 'you said 34 chars'
c "2.39g ... W/log says, truthfully, whether the page's requestAnimationFrame is ours (the fake page looks it up at each call: yes)" grep -q "script: up in this tab; timers by worker; page frames pump, the page's requestAnimationFrame is ours: yes" "$WC/log"
done_with
fresh H8 '{}' '&redraw=250&quietdelay=500'
N0=$(nlog 'after the quiet call')
wc send the box is drawn anew after the quiet call; t "2.39h redraw: the box is swapped for an empty one while the quiet call is out: typed again, sent, 0" 0 'you said 42 chars, ends .*quiet call$'
c "2.39h ... W/log says it typed again (after the quiet call)" [ "$(nlog 'after the quiet call')" -gt "$N0" ]
done_with
c "2.39i the Worker timer: every up line says timers by worker (none by the fallback)" bash -c "grep -q 'script: up in this tab; timers by worker' '$WC/log' && ! grep -q 'timers by setTimeout' '$WC/log'"
# 2.40: the stop button stays a while after a stop (12-11 real page: an rm 0.05 s after the stop was refused with "still being written")
fresh S0 '{stopGoneMs: 0, busyWaitMs: 0}' '&stoplinger=3000'
wc new; X0=$OUT
wc send --conv "$X0" -t 3 SLOW; t "2.40a (reproduction: both waits 0) a stopped answer, stop button kept 3 s by the page: 3" 3 ''
wc rm "$X0"; t "2.40a ... the rm right after is refused: 1, an answer is still being written (what the real page did)" 1 'still being written in the aos tab \(the stop button stayed 0 s\); job [0-9]+ not started$'
c "2.40a ... W/log: the stop button was still shown 0 s after stop was clicked" grep -q 'script: job [0-9]*: the stop button was still shown 0 s after stop was clicked' "$WC/log"
done_with
fresh S1 '{}' '&stoplinger=3000'
wc new; X1=$OUT
wc send --conv "$X1" -t 3 SLOW; t "2.40b (as shipped: stopGoneMs 10 s, busyWaitMs 5 s) same page, a stopped answer: 3" 3 ''
wc rm "$X1"; t "2.40b ... the rm right after goes through: 0" 0 ''
c "2.40b ... W/log: the stop button went N s after stop was clicked" waitfor "grep -q 'script: job [0-9]*: the stop button went [0-9.]* s after stop was clicked' '$WC/log'" 150
wc new; X2=$OUT
wc send --conv "$X2" -t 3 SLOW; t "2.40c a stopped answer again: 3" 3 ''
wc send --conv "$X2" the next one; t "2.40c ... the next send right after goes through: 0 (turn 2 of that chat)" 0 '^turn 2 on f[0-9]+: you said 12 chars'
done_with
fresh S2 '{}' '&stoplinger=20000'
wc new; X3=$OUT
wc send --conv "$X3" -t 3 SLOW; t "2.40d stop button kept 20 s (longer than stopGoneMs): the job is still reported after the 10 s: 3" 3 ''
c "2.40d ... W/log: the stop button was still shown 10 s after stop was clicked (W answers 3 at its limit; the line comes when the script's wait is over)" waitfor "grep -q 'script: job [0-9]*: the stop button was still shown 10 s after stop was clicked' '$WC/log'" 150
wc rm "$X3"; t "2.40d ... the next job waits its 5 s (busyWaitMs), the button is still there: 1, says it stayed 5 s" 1 'still being written in the aos tab \(the stop button stayed 5 s\); job [0-9]+ not started$'
done_with
fresh S3 '{}' '&selfbusy=1'
T0=$(date +%s); wc send hello; T1=$(( $(date +%s) - T0 ))
t "2.40e the page is writing an answer of its own (stop button up for minutes): 1, still being written, not sent" 1 'an answer is still being written in the aos tab \(the stop button stayed 5 s\)'
c "2.40e ... (took $T1 s from sending the job to the 1; at most 8)" [ "$T1" -le 8 ]
done_with
# 2.41: a new chat whose address has no conversation id yet when the answer is in (12-11 real page, newChatBy 'address':
# W took it for a chat never on the page, and its rm said 0 with the chat still there); fake ?idlate=ms (-1: never)
jc() { printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["conv"])' 2>/dev/null; }
jf() { printf '%s' "$OUT" | grep -oE 'on f[0-9]+' | head -1 | cut -c4-; }      # the page's id of the chat that answered (the fake says it)
wpage() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["convs"].get(sys.argv[2], {}).get("page"))' "$WC/webchat/convs.json" "$1"; }
onpage() { printf '%s\n' "$OUT" | grep -qE "^chats:.* $1( |\$)"; }            # after "wc send LIST CHATS": is the page's chat $1 there
fresh I1 "{newChatBy: 'address', idWaitMs: 2000}" '&idlate=-1'
wc send -j hello; t "2.41a 'address', the id never comes: the answer comes back, 0" 0 '"text": "turn 1 on f[0-9]+'
A1=$(jc); F1=$(jf)
c "2.41a ... W/log: no id within 2 s after the answer, it may stay on the page" grep -q 'script: job [0-9]*: no conversation id showed in the address within 2 s after the answer' "$WC/log"
c "2.41a ... W keeps it with the page id aos-no-id (not none: none means never on the page)" [ "$(wpage "$A1")" = aos-no-id ]
wc rm "$A1"; t "2.41a ... its rm: 1, not 0; says the chat may still be on the page" 1 'cannot open it to delete it: the chat may still be on the page'
c "2.41a ... W still has it (webchat forget takes it off)" [ "$(wpage "$A1")" = aos-no-id ]
wc send --conv "$A1" again; t "2.41a ... a send to it: 1, cannot open it again, not sent" 1 'cannot open it again .*not sent'
wc send LIST CHATS; t "2.41a ... (the page's chats)" 0 '^chats:'
c "2.41a ... the chat is still on the page ($F1)" onpage "$F1"
done_with
fresh I2 "{newChatBy: 'address'}" '&idlate=3000'
wc send -j hello; t "2.41b 'address', the id comes 3 s after the first message (after the answer): 0" 0 '"text": "turn 1 on f[0-9]+'
A2=$(jc); F2=$(jf)
c "2.41b ... W/log: the id showed N s after the answer" grep -q "script: job [0-9]*: the new chat's id showed in the address [0-9.]* s after the answer" "$WC/log"
c "2.41b ... W has the page's id ($F2)" [ "$(wpage "$A2")" = "$F2" ]
wc rm "$A2"; t "2.41b ... its rm: 0" 0 ''
wc send LIST CHATS; t "2.41b ... (the page's chats)" 0 '^chats:'
c "2.41b ... it is off the page" bash -c "! printf '%s\n' '$OUT' | grep -qE '^chats:.* $F2( |\$)'"
done_with
fresh I3 '{idWaitMs: 2000}' '&idlate=-1&seed=1&conversation=f1'
wc send -j hello; t "2.41c 'click', the tab shows a chat the script did not open (f1), the new one's id never comes: 0" 0 '"text": "turn 1 on f[0-9]+'
A3=$(jc)
c "2.41c ... W is not given f1 (still in the address) but aos-no-id" [ "$(wpage "$A3")" = aos-no-id ]
wc rm "$A3"; t "2.41c ... its rm: 1, the chat may still be on the page" 1 'the chat may still be on the page'
wc send LIST CHATS; t "2.41c ... (the page's chats)" 0 '^chats:'
c "2.41c ... f1 is still on the page" onpage f1
done_with
fresh I4 '{}' '&idlate=5000'
wc send -j first; FA=$(jf)
wc send -j second; t "2.41d 'click', the id comes 5 s after 新對話 (the address names the chat before till then): 0" 0 '"text": "turn 1 on f[0-9]+'
A4=$(jc); F4=$(jf)
c "2.41d ... W has the new chat's id ($F4), not the one before ($FA)" bash -c "[ '$(wpage "$A4")' = '$F4' ] && [ '$F4' != '$FA' ] && [ -n '$FA' ]"
wc rm "$A4"; t "2.41d ... its rm: 0" 0 ''
wc send LIST CHATS; t "2.41d ... (the page's chats)" 0 '^chats:'
c "2.41d ... the chat before ($FA) is still on the page" onpage "$FA"
c "2.41d ... the new one is off it" bash -c "! printf '%s\n' '$OUT' | grep -qE '^chats:.* $F4( |\$)'"
done_with
fresh L5 '{readChoice: () => ""}'
wc send ASK BACK EMPTY no words; t "2.31e (0.3.3) a panel whose words cannot be read (readChoice finds none): 0, says a panel was there" 0 'a panel was shown, but no text was read from it'
done_with
fresh M '{maxChars: 3000}' '&maxlength=1500'
bigf 4000; big; t "2.32 [2.28] longer than CONFIG.maxChars: 1 before anything is sent" 1 'input too long: [0-9]+ chars, limit 3000 \(CONFIG.maxChars\); not sent'
bigf 2000; big; t "2.32 ... longer than the input box's maxlength: 1, not sent" 1 "input too long: [0-9]+ chars, limit 1500 \(the input box's maxlength\); not sent"
wc send short one; t "2.32 ... a short one still goes through" 0 'you said 9 chars'
done_with

fresh N '{}' '&cut=1500&block=1000'
bigf 2000; big; t "2.33 [2.29] the page cuts what is typed: 1, said how much it kept, not sent" 1 'input too long: [0-9]+ chars, but the input box kept 1500 \(cut by the page\); not sent'
bigf 1200; T0=$(date +%s); big; t "2.34 [2.30] the page refuses to send (no new question shows up): 1 well before the timeout" 1 'the page did not take the message: no new question showed up within 10 s after sending \([0-9]+ chars'
c "2.34 ... (took $(( $(date +%s) - T0 )) s, under 25)" [ $(( $(date +%s) - T0 )) -lt 25 ]
wc send short one; t "2.34 ... a short one still goes through (the box was not left full)" 0 'you said 9 chars'
done_with

fresh P '{}' '&research=1'
wc send only reply ok; t "2.35 [2.31] the 深度研究 tag was left on: removed with its × first, then a plain answer" 0 '^turn 1 on f[0-9]+: you said 13 chars'
c "2.35 ... (W/log: deep research tag removed)" grep -q 'script: deep research tag removed before sending' "$WC/log"
done_with
fresh Q '{}' '&research=stuck'
wc send only reply ok; t "2.36 [2.32] the 深度研究 tag cannot be removed: 1, not sent" 1 'the 深度研究 \(deep research\) tag is on and could not be removed; not sent'
done_with
fresh R '{}' '&freeze=12000'
bigf 30000; CAP=90 big; t "2.37 [2.33] a long message freezes the page 12 s (W's gone 3 s, sentMs 10 s): still answered, 0" 0 'you said 30000 chars'
done_with
c "2.38 [2.34] no browser console shows a script error" bash -c "! grep -il 'Uncaught' '$W'/browser-*.log"
