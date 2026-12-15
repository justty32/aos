這夾是線 experiments-tidy-1215 的紀錄：六題裡的第 3、4、5 題（刪 tracks、拿掉舊送信端的相容分支、刪測試樣本），這次只刪了 `defs/eca`、`tools/fail`、`tools/notool`，其餘查到有人在用或超出「拿掉一個分支」，沒動。

← [2026-12-15](../README.md)｜起因：[experiments-audit-1215](../experiments-audit-1215/README.md) 的六題，使用者 12-15「六題都按照推薦」

## 結論

| 題 | 做了 | 理由 |
|---|---|---|
| 3 tracks | **沒刪** | `proto9/tool/lualib` 在用它，盤點漏看了（見下） |
| 5 樣本 | 刪 `defs/eca`（6 檔）、`tools/fail`、`tools/notool`：8 檔、21 行；`defs/alice` **沒刪**；`defs/wca` 照交代不動 | alice 還是好幾份驗法的假模型 agent |
| 4 相容分支 | **沒拿**，只查清楚、寫好明天怎麼拿 | 活樹沒有舊連結會叫到它，可以拿；但拿乾淨要動 `kernns.py`，不是只拿一個分支，16:30 前做不完也來不及驗 |

補丁：`~/.aos/scratch/experiments-tidy-1215/tidy.patch`（`git diff` 格式，含刪檔），基底 `0eb4ba8c37b286b160750348bd9c544fe5c5aaab`（檔頭 `base-commit:` 那行）。在基底的乾淨抄本上 `git apply --check` 過了。改了 10 個檔，加 3 行、刪 21 行。

## 第 3 題：tracks-llm＋trackslib.py（沒刪）

- 誰在用：`proto9/tool/lualib/aos.lua` 的 `aos.agent{ tracks_llm = … }` 與 `a:track`，會寫出 `agent/llm` 是 `tracks-llm`、`agent/tracks-llm` 連到 `<runtime>/tracks-llm`；`examples/4-tracks.lua` 和 lualib 的 README 一大段（「軌跡夾」那節）都教人這樣用。這是使用者 12-12 第 483、484 段要的「寫很多程式、給權重」。tracks 一刪，lualib 的軌跡功能跟範例 4 就壞了。
- 別處：條文、install、`$AOS_HOME/doc` 都沒提。活樹 `~/aos9` 只有 `home/lib/agent-1207/` 裡那兩個檔，和兩份 `events.jsonl`（歷史紀錄）。沒有連結或存檔指向它。
- 要刪的話得先做：決定 lualib 的軌跡功能要不要一起拿掉（`aos.lua` 的 `tracks_llm`／`track`、`examples/4-tracks.lua`、README 那節）。這要使用者裁，因為盤點講的「沒條文、活樹沒人用」少了 lualib 這個使用者。

## 第 5 題：測試樣本

- **`defs/eca`（刪）**：`install` 不讀它（只裝 `human`、`kernel` 兩個夾，見 `:93` 那個迴圈），活樹的 src 也沒有它。repo 裡提到它的只剩舊紀錄（11-10 那批、12-14 改動），還有 gpt-image-1215 的計畫：計畫說「範例清單加 `image`」，這次刪掉後那一項就不用做了，審查時告訴那條線。
- **`tools/fail`、`tools/notool`（刪）**：`install` 把整個 `tools/` 抄成 `tool/demo/`，刪掉以後那裡就沒有這兩支，install 本身不會壞（驗過）。repo 裡沒有範例或文件叫到它們；`defs/` 裡也沒有連結指向它們。活樹的 `home/tool/demo/` 現在還有這兩支，只有一份 `events.jsonl` 提到。下次照新的 commit 裝就不會再有。
- **`defs/alice`（沒刪）**：install 確實不讀它（`:8`、`:85` 是註解），但它是假模型（fake-llm）的 agent，好幾份會被照抄的驗法拿它起樹：`thinking/2026-12/15/aos-mount施工-1215/03-驗法.md:14`、`aos指令施工-1215/08-施工紀錄-段c.md`（C10、C12）、`換版施工-1215/03-暫存區驗法.md`（舊版的 `src/alice`），還有原型 README 的「怎麼跑」那段（`:88`–`:105`）。這次驗送信也是用它起兩隻。要刪的話，得先在出廠的 src 裡放一份假模型 agent，再把這些步驟單改過去。
- **`defs/wca`**：照交代不動。
- 跟著改的句子：原型 README 的檔案表拿掉 `defs/eca/` 那一列，`tools/` 那一列改成只剩 `echo`；`install` 兩行註解「alice and eca」改成只寫 alice。`docs/` 裡的舊紀錄沒改。

## 第 4 題：相容分支，逐處判斷（沒拿）

活樹 `~/aos9/run`（唯讀，只看檔名和種類）：9 隻 agent，9 隻都有 `agent/mail/door/`。每隻的 `door/.exec` 都是**一般檔案**（mail-put 打包成的 zip，agent 起來時寫的），沒有任何一隻是連結。`agent/mail/.exec` 這 9 個連結都指到 `mail-exec`。沒找到沒有門的 agent。

| 處 | 做什麼 | 現在誰走這條 | 判斷 |
|---|---|---|---|
| `mail-put:12` | 當成 `<R>/agent/mail/door/.exec put` 執行時（舊的寄信端） | 新的 lib 沒有一處去跑 door/.exec；寄信端都是 `mailput.put_to` 直接連 `.sock` 或寫 spool | 可以拿。但每隻 agent 起來時還是會寫 door/.exec（`maildoor.py:9` 的 `DOOR_PROG`、`packed()`），`kernns.py:172`–`:183`、`:265`–`:304` 也要求它存在並唯讀掛進去。只拿分支會留下一個沒用的檔；要拿乾淨，得連「寫 door/.exec」和 kernns 對它的要求一起拿 |
| `mailput.py` 的 `OLD_WAY`、`old_put`、`shut_in`、`old_line`、`REG_MAX`、`Put.old` | 收件人沒有門時（0.8.0 以前的 agent）的退路 | 活樹 9/9 都有門，換版後也都會重寫 | 可以拿。要一起改：`put_to` 沒有門就回錯；`Put` 拿掉 `old`（大約 25 處建構）；`agentmail.py:6`、`:279`–`:281`；`mail-put:22`；`maildoor.py:6`、`:27` 的匯入與註解。檔頭註解寫的就是「a later commit takes it away」 |
| `maildoor.py:158`「an older door/.exec, mail-exec」 | 門的 .sock 收到空呼叫時不寫 log | `mail-exec` 還在用（9 個連結） | 只改註解，邏輯留著 |
| `agentmail.py:65`「(R/agent/.sock: the old way)」 | 只是註解；`agent mail put` 是門轉進來的現行路徑 | 現行 | 改註解就好，`put` 不能拿 |

會被舊連結叫到的：沒有。舊的 door/.exec 是自己裝著程式碼的 zip，不受新的 lib 影響。

明天做的順序（建議）：先拿 `old_put` 那一串（只動 mailput、agentmail、mail-put、maildoor），再決定 door/.exec 要不要整個不寫（動 kernns 的唯讀掛載）。兩步都要重跑下面的送信驗法，另外加一項：namespace 裡的 agent 寄信。`mailput.py` 本來就 305 行，拿掉以後會回到 300 行內。`kernns.py` 338 行，這次沒碰，還要拆。

## 驗了什麼（抄本上，沒用真模型）

- `python3 -m py_compile`：147 個檔（`.py`，加上第一行是 python 的無副檔名程式），0 個錯。
- 用抄本的 `install --commit 0eb4ba8c3` 裝到暫存區：退 0，`tool/demo/` 只剩 `add echo sleep`，`src/` 有 `eca-claude human kernel llm`。
- 殼用 `env -i`（只給 AOS_HOME、PATH、假的 HOME、XDG_RUNTIME_DIR，全部指到暫存區），`aos-boot` 起一棵小樹，用 `defs/alice` 起 a1、a2 兩隻。a1 寄給 a2（REQUEST）、a2 回寄給 a1（DONE），兩邊用 `agent mail ls` 都看得到。a2 有兩封，因為第一次寄的時候 stdin 沒關，卡住，被我自己停掉後還是送到了（以後的驗法要記得 `</dev/null`）。
- `aos-shutdown` 退 0；之後用 `pgrep` 查暫存區路徑，沒有留下行程。只停過我自己記下 pid 的兩個（卡住的那個寄信指令、它的腳本）。

## 明天審查看什麼

1. tracks 要不要連 lualib 的軌跡功能一起刪，要帶給使用者。
2. alice 是不是先換成出廠的假模型 agent 再刪，還是就留著當原型的範例。
3. 補丁只有刪檔和改句子；看 README 表格那兩列、install 那兩行註解改得對不對。
4. 第 4 題照上面的表另外做一個補丁，含 namespace 寄信的驗法。

## 這條線沒做的

- repo 工作樹只新增這一份 README，沒改別的檔。`~/aos9` 只看檔名、種類、有沒有命中，沒印值，也沒對活樹下請求。
- 暫存區：`~/.aos/scratch/experiments-tidy-1215/`（`work/` 是改過的抄本，裡面有自己的 git，只拿來產 diff；`clean/` 是驗 apply 用的；`v/` 是試裝的樹，已經停了）。
