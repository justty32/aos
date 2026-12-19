# test-tree-line.sh: the tree test on the default line, /connect and holding letters while connected.
# Sourced by test-tree.sh (its variables and helpers set); not run alone.
echo "== the default line"
push "今天天氣如何
第二行"
ok "text -> letter to the butler, from user, topic tg" waitfor 10 inbox_has "$B" "{\"from\": \"$U\", \"topic\": \"tg\", \"title\": \"今天天氣如何\", \"status\": \"REQUEST\"}"
red "  (wrong) to opus" inbox_has "$RA/opus" "{\"title\": \"今天天氣如何\"}"
K=$(sent_n); mail "$B" "" DONE "天氣" "晴天，二十度。" --re 1 > /dev/null
ok "a letter from the butler: 【管家】" waitfor 10 has "【管家】天氣

晴天，二十度。" "$K";      red "  (wrong) 【opus】" has "【opus】天氣" "$K"

echo "== /connect"
K=$(sent_n); push "/connect nosuch"; ok "/connect nosuch: the names" waitfor 10 has "沒有叫「nosuch」的 agent。可以接的：lab/opus, repo-aos/argon, repo-aos/opus" "$K"
K=$(sent_n); push "/connect opus"; ok "/connect opus: two match" waitfor 10 has "「opus」對到好幾個：lab/opus, repo-aos/opus" "$K"
K=$(sent_n); push "/connect@fake_bot repo-aos/OPUS"; ok "/connect repo-aos/opus" waitfor 10 has "已接通 repo-aos/opus（你接的）" "$K"
push "build 過了嗎"
ok "text on the line -> opus, with the head" waitfor 10 inbox_has "$RA/opus" "{\"from\": \"$U\", \"topic\": \"tg\", \"text\": \"---\nbuild 過了嗎\"}"
ok "  head names the user" inbox_has "$RA/opus" "{\"text\": \"Answer by mail to $U\"}"
red "  (wrong) to the butler" inbox_has "$B" "{\"title\": \"build 過了嗎\"}"
K=$(sent_n); mail "$RA/opus" "" DONE "build 結果" "全綠。" --re 1 > /dev/null
ok "opus answers: 【opus】 at once" waitfor 10 has "【opus】build 結果" "$K"
ON=$(user_n "build 結果")
ok "the connected agent's letter is not copied (skip)" waitfor 10 copy_why "$ON" skip;  red "  (wrong) copied" copy_why "$ON" None
K=$(sent_n); push "/over"; waitfor 10 has "回到管家了" "$K"
mail "$RA/opus" "$U" PROGRESS "早到的" "sent before the connect" > /dev/null; PN=$(user_n "早到的"); waitfor 10 copy_why "$PN" None
K=$(sent_n); push "/connect repo-aos/opus"; ok "a letter copied before the connect goes on the line" waitfor 10 has "【opus】早到的" "$K"
K=$(sent_n); mail "$B" "" DONE "note on opus" "opus is half done" --re "$(copy_n "$PN")" --topic butler > /dev/null
ok "the butler's note on a letter sent on the line: dropped" waitfor 10 logged "its original $PN went on the line"
red "  (wrong) shown" has "note on opus" "$K"

echo "== holding while connected"
K=$(sent_n); mail "$RA/argon" "$U" NEEDS-USER "合併嗎" "argon asks: merge?" > /dev/null
ok "argon, copy unread after AOS_TG_WAIT: one 〔待看〕 line" waitfor 15 has "〔待看〕〔未經管家〕repo-aos/argon〔NEEDS-USER〕 合併嗎" "$K"
ok "  the letter itself not yet" hasnt "argon asks: merge?" "$K"
mail "$RA/argon" "$U" DONE "測試跑完" "tests all pass" > /dev/null; AN=$(user_n "測試跑完")
waitfor 10 eval "box '$B' | grep -qF '#$AN '"; CN=$(copy_n "$AN"); aos req "$B" agent mail show --keep "$CN" > /dev/null
mail "$B" "" DONE "條子：argon 測試" "argon: tests pass" --re "$CN" --topic butler > /dev/null
ok "the butler read the copy: no raw" waitfor 15 logged "letter $AN: the butler has read its copy"
ok "the butler's note while connected: 〔待看〕【管家】" waitfor 10 has "〔待看〕【管家】 條子：argon 測試" "$K"
red "  (wrong) raw for it" has "〔未經管家〕repo-aos/argon〔DONE〕" "$K"
K=$(sent_n); push "/over"; ok "/over: 2 held follow" waitfor 10 has "回到管家了。接通時擋下的 2 封信接著送來。" "$K"
ok "  in order" waitfor 10 eval "texts $K | grep -n 'argon asks\|argon: tests' | tr '\n' ' ' | grep -q 'argon asks.*argon: tests'"
red "  (wrong order)" eval "texts $K | grep -n 'argon asks\|argon: tests' | tr '\n' ' ' | grep -q 'argon: tests.*argon asks'"
