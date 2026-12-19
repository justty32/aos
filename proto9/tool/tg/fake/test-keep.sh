# test-keep.sh: tg serve keeps going on garbled state files, its own errors and files edited while it runs; the token and size limits.
# Sourced by test.sh (its variables and helpers set); not run alone.
echo "== serve keeps going: garbled state, an error, edited files"
alive() { kill -0 "$SERVEPID" 2>/dev/null; }
answers() { local k; k=$(sent_n); push "$1"; waitfor 10 more_sent "$k" 1; }
for f in 'held.json:["oops", 3]' 'line.json:{"to": 5, "name": [1], "since": 7}' 'line.json:not json' 'announced.json:[1, 2, 3]' \
         'seen.json:{"floor": "x", "done": 5}' 'seen.json:{"floor": 3, "done": "x", "first": [], "bad": 7}' \
         'sent.jsonl:[1]' 'offset:"abc"' 'held.json:[{"text": 1, "meta": 2}]' 'announced.json:{"line": 5, "down": "x"}'; do
  printf '%s\n' "${f#*:}" > "$ST/${f%%:*}"; sleep 2
  ok "${f%%:*} = ${f#*:}: /over answers" answers "/over";   ok "  /connect argon answers" answers "/connect argon";   ok "  serve up" alive
done
push "/over"; sleep 2; rm -f "$ST/seen.json"; mkdir "$ST/seen.json"; K=$(sent_n); sleep 5
ok "an error in a round: said once" eq "$(count_of "程式出了錯" "$K")" 1;   ok "  serve up" alive;  ok "  logged with where" grep -q "inbox: .* at tg.*\.py:[0-9]* (going on)" "$ST/log"
red "  (wrong) said twice" eq "$(count_of "程式出了錯" "$K")" 2;  rmdir "$ST/seen.json"
serve_stop; EVERY=30 serve_start "$E"; K=$(sent_n); "$TG" line connect argon --by butler --state "$ST" > /dev/null; push "quick text"
ok "a switch made elsewhere is announced before the next text" waitfor 4 has "已接通 repo-aos/argon（管家接的）" "$K"
ok "  and the text went to argon" waitfor 10 eval "tail -1 '$D/letters' | grep -qF -- '--to $RA/argon'"
push "/over"; sleep 2; serve_stop; cp -a "$TGD" "$D/tgc"; TG0=$TG; TG=$D/tgc/tg; serve_start "$E"; push "/connect argon"; sleep 2
mv "$D/tgc/letter-head.txt" "$D/tgc/head.away"; echo '{' > "$D/tgc/tg-words.json"; K=$(sent_n); push "after the edit"
ok "files edited while serve runs: the head as at start" waitfor 10 eval "grep -F '\"title\": \"after the edit\"' '$D/letters' | grep -qF 'nobody reads'"
push "/help"; ok "  the words as at start" waitfor 10 has "/over：" "$K"; push "/over"; sleep 2; serve_stop; TG=$TG0; serve_start "$E"
ok "a missing or unfillable words key gives the key" python3 -B -c "
import sys; sys.path.insert(0, '$TGD'); import tgbot as T
T._W = {'a': '{x}'}; sys.exit(0 if T.w('zz') == 'zz' and T.w('a') == 'a' else 1)"

echo "== the token, the size limits"
ok "the token in no state file, log or output" no_token "$ST" "$D/letters" "$D/calls" "$D/rc.out" "$D/setup.out" "$D/fake.out"
red "(wrong) the token in the env file" no_token "$E"
ok "the log is cut at its limit" python3 -B -c "
import sys; sys.path.insert(0, '$TGD'); import tgstate as S
s = S.State('$D/cut'); [s.append('log', 'x' * 99, 2000) for _ in range(100)]
import os; sys.exit(0 if os.path.getsize('$D/cut/log') <= 2000 and (s.read('log') or '').startswith('x') else 1)"
