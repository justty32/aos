# test-serve.sh: tg serve takes text and the bridge commands: letters, other chats, /help, /list (its refusals), /who.
# Sourced by test.sh (its variables and helpers set); not run alone.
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
ok "other chat: ignored, logged" grep -q "ignored a message from another chat" "$ST/log"
ok "  its words nowhere" eval "! grep -rqF 'secret words' '$ST' '$D/letters'";  red "  (wrong) words logged" grep -rqF "你好" "$ST/log"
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
import os, sys, time; sys.path.insert(0, '$TGD'); import tgstate as S, tgcmd as C
said = []
class X: env, st = {'AOS_TG_MNT': '$M'}, S.State('$D/hang'); tell = lambda self, t: said.append(t)
slow = lambda f: (lambda p, *a, **k: (time.sleep(60) if str(p).startswith('$M') else None) or f(p, *a, **k))
os.path.isdir, os.path.realpath, os.lstat, os.listdir = map(slow, (os.path.isdir, os.path.realpath, os.lstat, os.listdir))
C.c_list(X(), 'repo-aos'); sys.exit(0 if said and '秒沒有回' in said[0] else 1)"
K=$(sent_n); push "/who"; ok "/who: the butler, the names" waitfor 10 has "可以接的：lab/opus, repo-aos/argon, repo-aos/opus" "$K"
: > "$D/fail"; K=$(sent_n); push "will fail"; ok "a text that is no letter is said so" waitfor 10 has "沒有變成信" "$K"; rm "$D/fail"
echo stopped > "$B/state"; K=$(sent_n); push "no butler now"; ok "no butler: refused with a hint" waitfor 10 has "沒有管家在線" "$K"
echo running > "$B/state"
