# test-tree-more.sh: the tree test on Telegram replies, the butler's tool, held quiet across a restart, raw fallback, other chats, the token.
# Sourced by test-tree.sh (its variables and helpers set); not run alone.
echo "== Telegram replies"
K=$(sent_n); push --reply-to "$(mid_of 'argon asks: merge?')" "合併吧"
ok "reply to a raw letter -> argon, --re" waitfor 10 inbox_has "$RA/argon" "{\"from\": \"$U\", \"title\": \"合併吧\", \"status\": \"DONE\", \"re\": 1}"
ok "  tg says so" waitfor 10 has "已回 repo-aos/argon" "$K"
push --reply-to "$(mid_of 'argon: tests pass')" "謝謝"
ok "reply to the butler's note -> argon (the original)" waitfor 10 inbox_has "$RA/argon" "{\"title\": \"謝謝\", \"re\": 2}"
red "  (wrong) to the butler" inbox_has "$B" "{\"title\": \"謝謝\"}"
push --reply-to "$(mid_of '回到管家了')" "普通的字"
ok "reply to tg's own words: ordinary text to the butler" waitfor 10 inbox_has "$B" "{\"title\": \"普通的字\"}"

echo "== the butler's tool, held quiet, restart"
K=$(sent_n); "$TG" line connect argon --by butler --user "$U" > /dev/null      # what line_connect runs
ok "connect by the butler: announced" waitfor 10 has "已接通 repo-aos/argon（管家接的）" "$K"; sleep 2
ok "  once" eq "$(count_of '已接通 repo-aos/argon' "$K")" 1
tg_restart "$D/quiet.env"; K=$(sent_n)
mail "$RA/opus" "$U" PROGRESS "opus 進度" "half done" > /dev/null; sleep 14      # rounds every 5 s
ok "AOS_TG_HELD=quiet: held, no line" eq "$(sent_n)" "$K";   ok "  in held.json" grep -qF "opus 進度" "$ST/held.json"
red "  (wrong) a line" has "〔待看〕" "$K"
ok "restart kept the line" eq "$("$TG" line --user "$U" | cut -f1)" repo-aos/argon
tg_restart "$E"; sleep 2; ok "restart: nothing sent again" eq "$(sent_n)" "$K"
K=$(sent_n); push "/over"; ok "/over: the quiet one follows" waitfor 10 has "half done" "$K"

echo "== raw fallback on the default line"
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "沒人看" "nobody looks" > /dev/null
ok "copy unread after AOS_TG_WAIT: raw" waitfor 15 has "〔未經管家〕repo-aos/argon〔REQUEST〕
沒人看" "$K"
x "$U" agent hook new_mail rm mail_copy; K=$(sent_n); mail "$RA/argon" "$U" REQUEST "沒抄" "no copy row" > /dev/null
ok "no copy row: raw after min(30 s, AOS_TG_WAIT)" waitfor 15 has "沒抄" "$K"
x "$U" agent hook new_mail add --name mail_copy -- "${HOOK[@]}"; x "$U" kernel kill butler
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "管家不在" "butler down" > /dev/null
ok "no butler running: raw at once" waitfor 12 has "管家不在" "$K"
K=$(sent_n); push "沒管家時打字"; ok "no butler: text refused with a hint" waitfor 10 has "沒有管家在線" "$K"
x "$U" kernel start butler; sleep 1
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "管家看了" "butler looked" > /dev/null; AN=$(user_n "管家看了")
waitfor 10 eval "box '$B' | grep -qF '#$AN '"; aos req "$B" agent mail show --keep "$(copy_n "$AN")" > /dev/null; sleep 8
ok "copy seen: no raw" hasnt "butler looked" "$K";   red "  (wrong) raw" has "butler looked" 0
ok "  logged" logged "letter $AN: the butler has read its copy"

echo "== chats, the token, cleaning up"
push --chat 777 "zebra words"; sleep 2; ok "another chat: ignored" logged "ignored a message from another chat"
ok "  its words nowhere" eval "! grep -rqF 'zebra words' '$ST' '$B/agent'"
ok "the token in nothing of the tree, state, log, output" no_token "$R" "$D/install.out" "$D/fake.out"
red "(wrong) the token in the env file" no_token "$E"
