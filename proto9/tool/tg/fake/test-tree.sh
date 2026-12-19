#!/bin/bash
# test-tree.sh: tg on a real aos tree in scratch (a git archive of HEAD with proto9/tool/tg and install/install of the working tree over it, installed, booted; every node is src/human, no model) against the fake Telegram API.
# usage: proto9/tool/tg/fake/test-tree.sh DIR [REPO]   DIR: new or empty, short (unix sockets: at most 107 bytes); the tree is shut
#        down at the end. REPO: the git checkout to archive (default: the one this tg is in; give it to test a tg copied elsewhere)
set -u
[ -n "$BASH_VERSION" ] || { echo "not bash, refuse" >&2; exit 2; }
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
env | grep -q '^AOS_' && { echo "AOS_* still set, refuse" >&2; exit 2; }
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: test-tree.sh DIR [REPO]" >&2; exit 2; }
mkdir -p "$1" && [ -z "$(ls -A "$1")" ] || { echo "test-tree.sh: $1 is not a new or empty folder" >&2; exit 2; }
D=$(cd "$1" && pwd); TGD=$(cd "$(dirname "$(realpath "$0")")/.." && pwd); REPO=$(cd "${2:-$TGD/../../..}" && pwd)
export PYTHONDONTWRITEBYTECODE=1
. "$TGD/fake/common.sh"

echo "== install and boot"
mkdir -p "$D/src" && git -C "$REPO" archive HEAD proto9 | tar -x -C "$D/src" || exit 1
mkdir -p "$D/src/proto9/tool/tg" && cp -a "$TGD/." "$D/src/proto9/tool/tg/" && rm -rf "$D/src/proto9/tool/tg/__pycache__"
for f in proto9/tool/base/shell proto9/tool/base/line_connect proto9/tool/lib/aostool/shelltool.py \
         proto9/lib/agent/butler/mailcopy.py proto9/install/install; do      # this line's other files, from the working tree
  [ -e "$REPO/$f" ] && { rm -rf "$D/src/$f"; cp -a "$REPO/$f" "$D/src/$f"; }
done
"$D/src/proto9/install/install" --commit "$(git -C "$REPO" rev-parse HEAD)" "$D/home" > "$D/install.out" 2>&1
echo "install exit $? (3: a set under proto9/tool/ not declared, from another line's work)"
export AOS_HOME=$D/home PATH=$D/home/bin:$PATH
TG=$D/home/bin/aos-tg; [ -x "$TG" ] || { echo "no bin/aos-tg"; exit 1; }
R=$D/r; aos-boot "$R" > /dev/null || exit 1
trap 'serve_stop; fake_stop; aos-shutdown "$R" > /dev/null 2>&1' EXIT
H=$AOS_HOME/src/human; U=$R/kernel/procs/user; B=$U/kernel/procs/butler; RA=$R/kernel/procs/repo-aos/kernel/procs
x() { aos req "$@" > /dev/null || { echo "failed: aos req $*"; exit 1; }; }
x "$R" kernel exec --name user --cwd "$D" "$H"; x "$U" ext add kernel; x "$U" kernel exec --name butler --cwd "$D" "$H"
x "$R" kernel exec --name repo-aos --cwd "$D" "$AOS_HOME/src/kernel"
x "$R/kernel/procs/repo-aos" kernel exec --name opus --cwd "$D" "$H"; x "$R/kernel/procs/repo-aos" kernel exec --name argon --cwd "$D" "$H"
x "$R" kernel exec --name lab --cwd "$D" "$AOS_HOME/src/kernel"; x "$R/kernel/procs/lab" kernel exec --name opus --cwd "$D" "$H"
"$AOS_HOME/lib/agent/butler/mail_copy" --mark-seen "$U" > /dev/null
HOOK=("$AOS_HOME/lib/agent/butler/mail_copy" "$B" butler-in)
x "$U" agent hook new_mail add --name mail_copy -- "${HOOK[@]}"
fake_start
M=$D/mnt; mkdir -p "$M"; E=$D/tg.env
printf 'AOS_TG_TOKEN=%s\nAOS_TG_CHAT=42\nAOS_TG_FROM=%s\nAOS_TG_TO=%s\nAOS_TG_MNT=%s\nAOS_TG_WAIT=4\nAOS_TG_HELD=notice\nTG_API_BASE=http://127.0.0.1:%s\n' \
  "$TOKEN" "$U" "$B" "$M" "$PORT" > "$E"; chmod 600 "$E"
sed 's/^AOS_TG_HELD=.*/AOS_TG_HELD=quiet/' "$E" > "$D/quiet.env"; chmod 600 "$D/quiet.env"
serve_start "$E"

# letters: mail FROM TO STATUS TITLE TEXT [--re n] ; box ROOT: rows as JSON ; nth ROOT ID: n of the letter with that id
mail() { local f=$1 t=$2 s=$3 ti=$4 te=$5; shift 5; echo "$te" | aos req "$f" agent mail send ${t:+--to "$t"} --status "$s" "$@" "$ti" | tail -1; }
box() { aos req "$1" agent mail ls -a -j; }
inbox_has() { box "$1" | python3 -c '
import sys, json
want = json.loads(sys.argv[1])
rows = [json.loads(l) for l in sys.stdin]
sys.exit(0 if any(all(r.get(k) == v or (k == "text" and v in (r.get("text") or "")) for k, v in want.items()) for r in rows) else 1)' "$2"; }
copy_n() { box "$B" | python3 -c '
import sys, json
print([json.loads(l)["n"] for l in sys.stdin if json.loads(l).get("title", "").startswith("#%s " % sys.argv[1])][-1])' "$1"; }
user_n() { box "$U" | python3 -c '
import sys, json
print([json.loads(l)["n"] for l in sys.stdin if json.loads(l).get("title") == sys.argv[1]][-1])' "$1"; }
logged() { grep -qF -- "$1" "$U/tg/log"; }
copy_why() { python3 -c '
import sys, json
rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [r for r in rows if r.get("orig") == int(sys.argv[2])]
sys.exit(0 if rows and str(rows[-1].get("why")) == sys.argv[3] else 1)' "$U/agent/mail_copy/copies.jsonl" "$1" "$2"; }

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
K=$(sent_n); "$TG" line connect argon --by butler --state "$U/tg" > /dev/null
ok "connect by the butler: announced" waitfor 10 has "已接通 repo-aos/argon（管家接的）" "$K"; sleep 2
ok "  once" eq "$(count_of '已接通 repo-aos/argon' "$K")" 1
serve_stop; serve_start "$D/quiet.env"; K=$(sent_n)
mail "$RA/opus" "$U" PROGRESS "opus 進度" "half done" > /dev/null; sleep 8
ok "AOS_TG_HELD=quiet: held, no line" eq "$(sent_n)" "$K";   ok "  in held.json" grep -qF "opus 進度" "$U/tg/held.json"
red "  (wrong) a line" has "〔待看〕" "$K"
ok "restart kept the line" eq "$("$TG" line --state "$U/tg" | cut -f1)" repo-aos/argon
serve_stop; serve_start "$E"; sleep 2; ok "restart: nothing sent again" eq "$(sent_n)" "$K"
K=$(sent_n); push "/over"; ok "/over: the quiet one follows" waitfor 10 has "half done" "$K"

echo "== raw fallback on the default line"
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "沒人看" "nobody looks" > /dev/null
ok "copy unread after AOS_TG_WAIT: raw" waitfor 15 has "〔未經管家〕repo-aos/argon〔REQUEST〕
沒人看" "$K"
x "$U" agent hook new_mail rm mail_copy; K=$(sent_n); mail "$RA/argon" "$U" REQUEST "沒抄" "no copy row" > /dev/null
ok "no copy row: raw after min(30 s, AOS_TG_WAIT)" waitfor 15 has "沒抄" "$K"
x "$U" agent hook new_mail add --name mail_copy -- "${HOOK[@]}"; x "$U" kernel kill butler
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "管家不在" "butler down" > /dev/null
ok "no butler running: raw at once" waitfor 6 has "管家不在" "$K"
K=$(sent_n); push "沒管家時打字"; ok "no butler: text refused with a hint" waitfor 10 has "沒有管家在線" "$K"
x "$U" kernel start butler; sleep 1
K=$(sent_n); mail "$RA/argon" "$U" REQUEST "管家看了" "butler looked" > /dev/null; AN=$(user_n "管家看了")
waitfor 10 eval "box '$B' | grep -qF '#$AN '"; aos req "$B" agent mail show --keep "$(copy_n "$AN")" > /dev/null; sleep 8
ok "copy seen: no raw" hasnt "butler looked" "$K";   red "  (wrong) raw" has "butler looked" 0
ok "  logged" logged "letter $AN: the butler has read its copy"

echo "== chats, the token, cleaning up"
push --chat 777 "zebra words"; sleep 2; ok "another chat: ignored" logged "ignored a message from another chat"
ok "  its words nowhere" eval "! grep -rqF 'zebra words' '$U/tg' '$B/agent'"
ok "the token in nothing of the tree, state, log, output" no_token "$R" "$D/install.out" "$D/fake.out"
red "(wrong) the token in the env file" no_token "$E"
summary
