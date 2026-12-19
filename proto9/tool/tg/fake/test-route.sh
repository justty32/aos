# test-route.sh: tg serve on the line: /connect, who a letter is from decides how it goes, holding, /over, a restart.
# Sourced by test.sh (its variables and helpers set); not run alone.
echo "== serve: the line, routing, holding"
K=$(sent_n); push "/connect argon"; ok "/connect argon announced" waitfor 10 has "已接通 repo-aos/argon（你接的）" "$K"
push "to argon"; ok "text to argon with the head" waitfor 10 grep -qF -- "--to $RA/argon --status REQUEST" "$D/letters"
ok "  the head, then ---" grep -qF 'nobody reads it in between' "$D/letters"
K=$(sent_n); echo stopped > "$RA/argon/state"; ok "the agent stops: said" waitfor 10 has "接通的 repo-aos/argon 停了" "$K"
push "while down"; ok "  text still goes to it" waitfor 10 grep -qF '"title": "while down"' "$D/letters"
ok "  and that it waits is said" waitfor 10 has "repo-aos/argon 現在沒有在跑" "$K"; sleep 2
ok "  the stop said once" eq "$(count_of "停了" "$K")" 1;      red "  (wrong) twice" eq "$(count_of "停了" "$K")" 2
K=$(sent_n); push "/who"; ok "  /who says it" waitfor 10 has "它現在沒有在跑" "$K"; echo running > "$RA/argon/state"
printf '{"to": "%s"}\n' "$RA/argon" > "$ST/line.json"; K=$(sent_n); push "/who"; waitfor 10 has "現在接的是" "$K"
ok "/who with no since: no None" hasnt "None" "$K"
K=$(sent_n); "$TG" line connect repo-aos/opus --by butler --state "$ST" > /dev/null
ok "connect by the butler announced" waitfor 10 has "已接通 repo-aos/opus（管家接的）" "$K"; sleep 3
ok "  exactly once" eq "$(count_of "已接通 repo-aos/opus" "$K")" 1;   red "  (wrong) twice" eq "$(count_of "已接通 repo-aos/opus" "$K")" 2
row() { printf '{"n": %s, "id": %s, "from": "%s", "status": "%s", "title": "%s", "text": "%s"}\n' "$@" >> "$D/box.jsonl"; }
K=$(sent_n); row 101 1 "$RA/opus" DONE "built" "all green"
ok "letter from the connected agent: 【opus】" waitfor 10 has "【opus】built" "$K"
row 102 2 "$B" DONE "note one" "from the butler"; ok "butler letter held: 〔待看〕" waitfor 10 has "〔待看〕【管家】 note one" "$K"
row 103 3 "$RA/argon" NEEDS-USER "argon asks" "yes or no"
ok "other letter, no copy row: raw, held" waitfor 15 has "〔待看〕〔未經管家〕repo-aos/argon〔NEEDS-USER〕 argon asks" "$K"
ok "  not sent whole yet" hasnt "yes or no" "$K"
serve_stop; K=$(sent_n); serve_start "$E"; sleep 2
ok "restart: nothing sent again" eq "$(sent_n)" "$K";                red "restart (wrong count)" eq "$(sent_n)" "$((K + 1))"
ok "restart: still opus" eq "$(line | cut -f1)" repo-aos/opus
push "/over"; ok "/over: 2 held follow" waitfor 10 has "回到管家了。接通時擋下的 2 封信接著送來。" "$K"
ok "  in order" waitfor 10 eval "texts $K | grep -n 'from the butler\|yes or no' | tr '\n' ' ' | grep -q 'from the butler.*yes or no'"
ok "held.json empty" eq "$(cat "$ST/held.json")" "[]"
fake fail --port "$PORT" 3; row 104 4 "$B" DONE "refused thrice" "x"
ok "HTTP 400 three times: given up, logged" waitfor 15 grep -q "letter 104 given up after 3 refusals" "$ST/log"
K=$(sent_n); row 105 5 "$B" DONE "after" "y"; ok "the next one goes" waitfor 10 has "【管家】after" "$K"
