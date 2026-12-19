#!/bin/bash
# test.sh: tg's unit test on the fake Telegram API, a stub aos and a tree made of plain files (no aos running, no network, no model); every check is also shown red once.
# usage: proto9/tool/tg/fake/test.sh DIR      DIR: a scratch folder, new or empty (left for you to look at)
# The real-tree test (install, boot, real mail) is test-tree.sh next to this file.
set -u
[ -n "$BASH_VERSION" ] || { echo "not bash, refuse" >&2; exit 2; }
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
[ $# -eq 1 ] || { echo "usage: test.sh DIR" >&2; exit 2; }
mkdir -p "$1" && [ -z "$(ls -A "$1")" ] || { echo "test.sh: $1 is not a new or empty folder" >&2; exit 2; }
D=$(cd "$1" && pwd); TGD=$(cd "$(dirname "$(realpath "$0")")/.." && pwd); TG=$TGD/tg
export PYTHONDONTWRITEBYTECODE=1
. "$TGD/fake/common.sh"
trap 'serve_stop; fake_stop' EXIT

# a tree of plain files: user (with butler under it), repo-aos/{opus,argon,old}, lab/opus
X=$D/tree; U=$X/kernel/procs/user; B=$U/kernel/procs/butler; RA=$X/kernel/procs/repo-aos/kernel/procs
mk() { mkdir -p "$1/agent"; echo "${2:-running}" > "$1/state"; }
mk "$U"; mk "$B"; mk "$RA/opus"; mk "$RA/argon"; mk "$RA/old" stopped; mk "$X/kernel/procs/lab/kernel/procs/opus"
echo running > "$X/kernel/procs/repo-aos/state"; echo running > "$X/kernel/procs/lab/state"; mkdir -p "$U/agent/mail_copy"
# a stub aos: records each call; mail ls prints $D/box.jsonl; mail send keeps argv and stdin in $D/letters (fails when $D/fail is there)
mkdir -p "$D/home/bin"; cat > "$D/home/bin/aos" <<EOF
#!/bin/bash
echo "\$*" >> "$D/calls"
case "\$*" in
  *"agent mail ls"*) cat "$D/box.jsonl" 2>/dev/null; exit 0;;
  *"agent mail send"*) [ -e "$D/fail" ] && { echo "error: stub refuses"; exit 1; }
     printf '%s\t%s\n' "\$*" "\$(cat)" >> "$D/letters"; echo 7; exit 0;;
esac
exit 1
EOF
chmod 755 "$D/home/bin/aos"; export AOS_HOME=$D/home
line() { "$TG" --env "$D/none.env" line --state "$U/tg" "$@"; }
rc() { local want=$1; shift; "$@" > "$D/rc.out" 2>&1; [ $? -eq "$want" ]; }
said() { grep -qF -- "$1" "$D/rc.out"; }

echo "== tg line (no env file)"
ok "line: default is the butler" eq "$(line)" butler;                red "line: default (wrong)" eq "$(line)" repo-aos/opus
ok "names: three running agents" eq "$(line names | cut -f1 | tr '\n' ' ')" "lab/opus repo-aos/argon repo-aos/opus "
red "names: (wrong) butler listed" eq "$(line names | cut -f1 | tr '\n' ' ')" "lab/opus repo-aos/argon repo-aos/opus user/butler "
ok "connect opus: ambiguous, exit 1" rc 1 line connect opus;          ok "  says several" said 'several agents match "opus": lab/opus, repo-aos/opus'
red "connect opus (wrong exit 0)" rc 0 line connect opus
ok "connect old: not running" rc 1 line connect old;                  ok "  says not running" said "not running: repo-aos/old"
ok "connect nosuch: exit 1" rc 1 line connect nosuch;                 ok "  lists the names" said "names: lab/opus, repo-aos/argon, repo-aos/opus"
ok "connect butler: not connectable" rc 1 line connect butler;        ok "connect with no name: exit 2" rc 2 line connect
ok "connect ARGON: exit 0" rc 0 line connect ARGON;                   ok "  says connected" said "connected: repo-aos/argon ($RA/argon)"
ok "line shows argon, by user" eq "$(line | cut -f1,4)" "repo-aos/argon	by user"
ok "skip.json names argon" grep -qF "\"$RA/argon\"" "$U/agent/mail_copy/skip.json"
red "skip.json (wrong) names opus" grep -qF "\"$RA/opus\"" "$U/agent/mail_copy/skip.json"
ok "over: back" eq "$(line over)" "back to the butler";              ok "  skip.json gone" test ! -e "$U/agent/mail_copy/skip.json"
ok "over again: already" eq "$(line over)" "already on the default line"
ok "line.json is 0600" eq "$(stat -c %a "$U/tg/line.json")" 600
rm -rf "$U/tg"

echo "== me, send, setup (fake API)"
fake_start
E=$D/tg.env
mkenv() { printf 'AOS_TG_TOKEN=%s\nAOS_TG_FROM=%s\nAOS_TG_TO=%s\nAOS_TG_MNT=%s\nAOS_TG_WAIT=2\nTG_API_BASE=http://127.0.0.1:%s\n%s' \
  "$TOKEN" "$U" "$B" "$D/mnt" "$PORT" "$1" > "$E"; chmod 600 "$E"; }
mkenv ""
ok "me: the bot's name" rc 0 "$TG" --env "$E" me;                    ok "  says fake_bot, chat not set" said "not set yet"
sed "s/^AOS_TG_TOKEN=.*/AOS_TG_TOKEN=${TOKEN}x/" "$E" > "$D/bad.env"
ok "me with a wrong token fails" rc 1 "$TG" --env "$D/bad.env" me;    ok "  HTTP 401, token not shown" eval "said 'HTTP 401' && ! said '$TOKEN'"
red "me with a wrong token (wrong exit 0)" rc 0 "$TG" --env "$D/bad.env" me
printf '%s' "$(cat "$E")" > "$D/e.tmp" && cat "$D/e.tmp" > "$E"; grep -m1 '^AOS_TG_TOKEN=' "$E" > "$D/tokline.before"
"$TG" --env "$E" setup --wait 15 > "$D/setup.out" 2>&1 & SP=$!
sleep 1; push --chat 4242 "/start"
ok "setup ends 0" wait "$SP";                                         ok "  wrote AOS_TG_CHAT=4242" grep -qx "AOS_TG_CHAT=4242" "$E"
ok "  said hello in Chinese" has "接上了"
ok "  env file had no last newline: its lines stay whole" eval "tail -n 2 '$E' | head -1 | grep -qx 'TG_API_BASE=http://127.0.0.1:$PORT'"
ok "  token line byte for byte" cmp -s "$D/tokline.before" <(grep -m1 '^AOS_TG_TOKEN=' "$E"); ok "  still 0600" eq "$(stat -c %a "$E")" 600
ok "  me works after" rc 0 "$TG" --env "$E" me
ok "setup again is refused" rc 2 "$TG" --env "$E" setup --wait 1;    red "setup again (wrong exit 0)" rc 0 "$TG" --env "$E" setup --wait 1
mkenv "AOS_TG_CHAT=42
"
ok "send 1001 chars refused" rc 2 eval "head -c 1001 /dev/zero | tr '\\0' a | '$TG' --env '$E' send"
ok "send 1001 chars --long" rc 0 eval "head -c 1001 /dev/zero | tr '\\0' a | '$TG' --env '$E' send --long"
ok "send with a title" rc 0 eval "echo body | '$TG' --env '$E' send --title Head";  ok "  title first" has "Head

body"
red "send 1000 chars (wrong: refused)" rc 2 eval "head -c 1000 /dev/zero | tr '\\0' a | '$TG' --env '$E' send"

echo "== serve: commands, chats, refusals"
M=$D/mnt; mkdir -p "$M/repo-aos/opus" "$M/big" "$M/locked" "$M/realproc"
ln -s "$X" "$M/@real"; ln -s /etc "$M/out"; echo running > "$M/repo-aos/@state"; echo "stopped since" > "$M/realproc/state"
ln -s /tmp "$M/.sock"; mkfifo "$M/fifo"; for i in $(seq 1 60); do : > "$M/big/f$i"; done; chmod 000 "$M/locked"
serve_start "$E"; K=$(sent_n)
push "你好
第二行"
ok "text -> a letter to the butler" waitfor 10 grep -qF -- "--to $B --status REQUEST --topic tg" "$D/letters"
ok "  title is the first line, text whole" grep -qF '"title": "你好", "text": "你好\n第二行"' "$D/letters"
red "  (wrong) to opus" grep -qF -- "--to $RA/opus" "$D/letters"
push --sticker; ok "sticker: text only" waitfor 10 has "目前只收文字" "$K"
push --chat 99 "secret words"; sleep 2
ok "other chat: ignored, logged" grep -q "ignored a message from another chat" "$U/tg/log"
ok "  its words nowhere" eval "! grep -rqF 'secret words' '$U/tg' '$D/letters'";  red "  (wrong) words logged" grep -rqF "你好" "$U/tg/log"
K=$(sent_n); push "/help"; waitfor 10 more_sent "$K" 1
ok "/help lists every command" eval "texts $K | grep -c '^/' | grep -qx 5"; red "/help (wrong count)" eval "texts $K | grep -c '^/' | grep -qx 4"
K=$(sent_n); push "/frob@fake_bot x"; ok "/frob: unknown, with the help" waitfor 10 has "沒有 /frob 這個指令" "$K"
ok "  help follows" has "/over：" "$K"
K=$(sent_n); push "/list"; waitfor 10 more_sent "$K" 1; texts "$K" > "$D/list.top"
ok "/list: proc folder with its state" grep -qx "repo-aos/  running" "$D/list.top"
ok "  @real shown as a link" grep -qx "@real -> $X" "$D/list.top";  ok "  fifo marked" grep -qx "fifo|" "$D/list.top"
ok "  no .sock" eval "! grep -q '^\.' '$D/list.top'"; ok "  plain-state proc" grep -qx "realproc/  stopped" "$D/list.top"; red "  (wrong) @real as folder" grep -qx "@real/" "$D/list.top"
for p in "../x:不收 .." "/etc:不收絕對路徑" "@real:@real 是連結" "out:out 是連結" "repo-aos/../../x:不收 .." "~/x:不收絕對路徑" \
         "nosuch:nosuch 不存在" "big/f1:f1 不是資料夾"; do
  K=$(sent_n); push "/list ${p%%:*}"; ok "/list ${p%%:*} refused: ${p#*:}" waitfor 10 has "不能看這個路徑：${p#*:}" "$K"
done
red "/list (wrong reason)" has "不能看這個路徑：out 不存在" 0
K=$(sent_n); push "/list big"; waitfor 10 more_sent "$K" 1
ok "/list big: 50 then … 10 more" has "… 還有 10 項" "$K";            red "/list big (wrong count)" has "… 還有 11 項" "$K"
K=$(sent_n); push "/list locked"; ok "/list unreadable: said" waitfor 10 has "失敗" "$K"
ok "/list on a mount that hangs: said within 7 s" timeout 7 python3 -B -c "
import os, sys, time; sys.path.insert(0, '$TGD'); import tgbot as T, tgcmd as C
said = []
class X: env, st = {'AOS_TG_MNT': '$M'}, T.State('$D/hang'); tell = lambda self, t: said.append(t)
slow = lambda f: (lambda p, *a, **k: (time.sleep(60) if str(p).startswith('$M') else None) or f(p, *a, **k))
os.path.isdir, os.path.realpath, os.lstat, os.listdir = map(slow, (os.path.isdir, os.path.realpath, os.lstat, os.listdir))
C.c_list(X(), 'repo-aos'); sys.exit(0 if said and '秒沒有回' in said[0] else 1)"
K=$(sent_n); push "/who"; ok "/who: the butler, the names" waitfor 10 has "可以接的：lab/opus, repo-aos/argon, repo-aos/opus" "$K"
: > "$D/fail"; K=$(sent_n); push "will fail"; ok "a text that is no letter is said so" waitfor 10 has "沒有變成信" "$K"; rm "$D/fail"
echo stopped > "$B/state"; K=$(sent_n); push "no butler now"; ok "no butler: refused with a hint" waitfor 10 has "沒有管家在線" "$K"
echo running > "$B/state"

echo "== serve: the line, routing, holding"
K=$(sent_n); push "/connect argon"; ok "/connect argon announced" waitfor 10 has "已接通 repo-aos/argon（你接的）" "$K"
push "to argon"; ok "text to argon with the head" waitfor 10 grep -qF -- "--to $RA/argon --status REQUEST" "$D/letters"
ok "  the head, then ---" grep -qF 'nobody reads it in between' "$D/letters"
K=$(sent_n); echo stopped > "$RA/argon/state"; ok "the agent stops: said" waitfor 10 has "接通的 repo-aos/argon 停了" "$K"
push "while down"; ok "  text still goes to it" waitfor 10 grep -qF '"title": "while down"' "$D/letters"
ok "  and that it waits is said" waitfor 10 has "repo-aos/argon 現在沒有在跑" "$K"; sleep 2
ok "  the stop said once" eq "$(count_of "停了" "$K")" 1;      red "  (wrong) twice" eq "$(count_of "停了" "$K")" 2
K=$(sent_n); push "/who"; ok "  /who says it" waitfor 10 has "它現在沒有在跑" "$K"; echo running > "$RA/argon/state"
printf '{"to": "%s"}\n' "$RA/argon" > "$U/tg/line.json"; K=$(sent_n); push "/who"; waitfor 10 has "現在接的是" "$K"
ok "/who with no since: no None" hasnt "None" "$K"
K=$(sent_n); "$TG" line connect repo-aos/opus --by butler --state "$U/tg" > /dev/null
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
ok "held.json empty" eq "$(cat "$U/tg/held.json")" "[]"
fake fail --port "$PORT" 3; row 104 4 "$B" DONE "refused thrice" "x"
ok "HTTP 400 three times: given up, logged" waitfor 15 grep -q "letter 104 given up after 3 refusals" "$U/tg/log"
K=$(sent_n); row 105 5 "$B" DONE "after" "y"; ok "the next one goes" waitfor 10 has "【管家】after" "$K"

echo "== serve keeps going: garbled state, an error, edited files"
alive() { kill -0 "$SERVEPID" 2>/dev/null; }
answers() { local k; k=$(sent_n); push "$1"; waitfor 10 more_sent "$k" 1; }
for f in 'held.json:["oops", 3]' 'line.json:{"to": 5, "name": [1], "since": 7}' 'line.json:not json' 'announced.json:[1, 2, 3]' \
         'seen.json:{"floor": "x", "done": 5}' 'seen.json:{"floor": 3, "done": "x", "first": [], "bad": 7}' \
         'sent.jsonl:[1]' 'offset:"abc"' 'held.json:[{"text": 1, "meta": 2}]' 'announced.json:{"line": 5, "down": "x"}'; do
  printf '%s\n' "${f#*:}" > "$U/tg/${f%%:*}"; sleep 2
  ok "${f%%:*} = ${f#*:}: /over answers" answers "/over";   ok "  /connect argon answers" answers "/connect argon";   ok "  serve up" alive
done
push "/over"; sleep 2; rm -f "$U/tg/seen.json"; mkdir "$U/tg/seen.json"; K=$(sent_n); sleep 5
ok "an error in a round: said once" eq "$(count_of "程式出了錯" "$K")" 1;   ok "  serve up" alive;  ok "  logged with where" grep -q "inbox: .* at tg.*\.py:[0-9]* (going on)" "$U/tg/log"
red "  (wrong) said twice" eq "$(count_of "程式出了錯" "$K")" 2;  rmdir "$U/tg/seen.json"
serve_stop; EVERY=30 serve_start "$E"; K=$(sent_n); "$TG" line connect argon --by butler --state "$U/tg" > /dev/null; push "quick text"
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
ok "the token in no state file, log or output" no_token "$U/tg" "$D/letters" "$D/calls" "$D/rc.out" "$D/setup.out" "$D/fake.out"
red "(wrong) the token in the env file" no_token "$E"
ok "the log is cut at its limit" python3 -B -c "
import sys; sys.path.insert(0, '$TGD'); import tgbot as T
s = T.State('$D/cut'); [s.append('log', 'x' * 99, 2000) for _ in range(100)]
import os; sys.exit(0 if os.path.getsize('$D/cut/log') <= 2000 and (s.read('log') or '').startswith('x') else 1)"
serve_stop; fake_stop
summary
