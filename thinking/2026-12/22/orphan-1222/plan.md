orphan-1222 的建議與步驟：kernel 被硬殺後還活著的 proc 留著、由重起的 kernel 認回來當 running；第一步先修三個已證實的錯，共五步，標出要他裁的四題。

# 建議與步驟

← [README](README.md)｜事實 [work/facts.md](work/facts.md)｜三方稿 [work/](work/)

## 建議

**活著的孤兒不殺，留著；同一個根上重起的 kernel 認得出就收回來，照一般的 `running` 管。上一層 kernel 只在被叫時出手。cgroup 以後選用。Windows 先照現在：跟著 kernel 一起死，寫明。**

fable、astra 第一輪都這樣主張，第二輪對完沒有剩下的岔路；argon 審過（見 [work/argon.md](work/argon.md)）。

## 為什麼，對照他定的三條收拾規則

- **活著的孤兒自己就是持有者**，它佔的東西（根、`.sock`、eca 名額）主人還活著，第 1 條「人一死就放」輪不到它。kernel 死時放掉的是 kernel 自己佔的：根上的鎖、它的入口、看著 proc 的那條 thread。這三樣今天已經會自動放掉。
- **主人沒了，走第 3 條「往上一層交」。** 第一個接手的是同一個根上重起的那一輪 kernel：在 aos 裡 kernel 就是它的夾，不是它的 pid。第二個是上一層 kernel，只在被叫時出手。前例：systemd 重新執行自己時，跑著的服務照跑，起來再接回；eca-kernel 的名額在連線斷了、CLI 還在時記成 orphan，也從不殺。
- **殺掉再起，就是把做到一半的事自動重來**，違反他 12-22 第 32 句「做了一半或不知道做了沒，都不自動重試」。
- 孤兒結束後照第 1 條放掉它的入口，照第 2 條留下它的夾和 log。

## 先要知道的三個錯（實驗與讀碼都確認了）

1. 名冊只在 proc 有 `popen` 又是 `running` 時才寫 pid（`kernreg.py` 的 `save`）。kernel 重起後**隨便一次存檔**，孤兒的 pid 就沒了，下一次 `start` 會在同一個根上起第二支。實驗走的是 `kill` 那條路，見 facts.md。
2. 對認不出的孤兒 `kill`，退 0 說成功，其實沒殺。
3. `rm --kill` 對它更糟：`terminate` 沒有 `popen` 就直接返回，接著 `rmtree` 把還在跑的行程的夾刪掉（`kerncalls.py` 的 `c_rm`）。

## 步驟（小的在前，能不改的現有行為都不改）

| 步 | 做什麼 | 看得到的變化 | 驗 |
|---|---|---|---|
| 1 | 修三個錯。名冊的 pid 跨存檔留著，旁邊多記開始時間與開機 id（名冊私有的欄，`ls` 不印）。開機 id 或開始時間對不上，就當那支已經不在、清掉 pid（重開機後不會卡住）。舊行程還活著（pid 對上，或 `.sock` 接得通）時，`kill` 與 `rm --kill` 退 1、什麼都不改，訊息裡說出 pid。impl.md「認舊行程」補上比對開始時間。 | 只有原本錯的地方變了：`kill` 不再假成功，`rm --kill` 不再刪活行程的夾 | 重演 facts.md，加上不相干的存檔、連續重起兩次、沒有 `.sock` 的 proc、假的開機 id |
| 2 | 起來時認回。`wake` 之前，先 `pidfd_open`，再比對開始時間、開機 id、env，都對上的記回 `running`，`since` 不變；訊號一律經那個 pidfd 送。帶頭的那支結束時照常清入口、記 `stopped`、`by` 記 `self`，`exit` 不寫（拿不到）；但那個根上（env 掃）還有活的，就在 log 列出來，`start` 照樣不起第二支。`kill`、`sleep`、停 kernel 都照一般的走。改 `main-detail-restart.md`「When the kernel stops and starts again」；registry 關著時那兩條不動。 | 孤兒在 `ls -l` 是 `running`，`kill` 真的停得掉；看門狗看到的是同一輪 | pid 被重用、自己結束、帶頭的走了孩子還在、`--if-since`、看門狗把 `exit` 缺著當自己結束 |
| 3 | 上一層 kernel。下一層 kernel 沒有好好結束時，log 一行列出它底下還活著的。`rm --kill` 在那個根底下（env 掃，含更深的 kernel）還有活的時退 1、列出來、不刪；要收就 `start` 它再 `kill`（第 2 步之後這條路會把底下的收乾淨）。`kill` 對停著的 proc 意思不變。 | `rm --kill` 多一種拒絕 | 停著的 k1 底下有活的、k1 底下還有 k2 |
| 4 | 小洞。registry 關著時，起來 log 列出這個根底下還活著的（不收回、不殺）。`terminate` 的 SIGKILL 那段改用 `aos_kill` 的 killtree，自己另開 session、父行程還在的孫子也收得到；已經交給 `/init` 的只有 env 掃或第 5 步收得到。 | log 多一行；kill 收得更乾淨 | 孫子 `setsid` 出去的 proc |
| 5 | 圍起來（選用）。Linux 一個 proc 一個 systemd scope，不再沿用起 kernel 的那個 scope；Windows 寫一頁說明它跟著 kernel 死（`win-kernel/kernjob.py` 用的是 `KILL_ON_JOB_CLOSE`）。 | 只在開了的時候 | 有、沒有 systemd user session |

延後的：`Popen` 之後、存檔之前那一瞬間被殺（astra 提的）。記一筆「要起了」再起，argon 指出會多存一次檔，而且 kernel 正好死在那瞬間時，那個 proc 會卡在起不了也殺不掉；要看到這種漏網的，可以在起來時對每個根做一次 env 掃（可併進第 2 步），先不另做。

第 1 步單獨就值得做，跟後面的方向無關。第 2 步是主菜。argon 的審查改掉了原本第 3 步「對停著的 proc `kill` 就順手收底下的」：那會改 `kill` 的意思、要在上一層重做下一層的帳，還可能跟 `start` 搶鎖卡死。

## 要他裁的

1. **kernel 被硬殺後，還活著的 proc 怎麼辦？** 建議：留著，重起時認回當 `running`。另一個選項是重起時殺掉再照常起，簡單，但等於自動重做做到一半的事。
2. **停著的 kernel proc 底下還有活的時，`rm --kill` 怎麼辦？** 建議：退 1、列出來、不刪，要收就先 `start` 它再 `kill`。另一個選項是 `rm --kill` 自己去收底下的再刪，省一步，但上一層要重做下一層的帳。
3. **registry 關著時？** 建議：照舊不認、不殺，只在 log 列出來，有活行程的夾不准刪。
4. **Windows 先不跟 Linux 一樣？** 建議：先照現在跟著 kernel 一起死，寫明是平台差異；要存活得先做實驗證明 job 在 kernel 死後還能接回。

不問的：狀態名不新增（認回的就叫 `running`）；`ls -j` 裡要不要標「停著的 kernel 底下還有幾支活的」，這要新的鍵名，等有人要用再問。

## 順帶看到的（不屬這條線）

活樹最上層 kernel 和它起的整棵樹（81 支行程）都在 eca 第 4 槽的 cgroup scope 裡，起那個槽的行程（4504）已經不在。eca-kernel 可能一直把那槽當 orphan，並把整棵樹的 cpu、mem 記在那槽上。沒驗，交窗口決定要不要查。
