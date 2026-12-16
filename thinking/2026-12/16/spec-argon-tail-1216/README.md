這份是 12-16 晚（家機）把 12-15 Argon 審查留下的尾巴收完的紀錄：盤點、做了什麼、hook 搬家、還等使用者裁的。

# spec-argon-tail-1216：Argon 審查的尾巴

← [12-16](../README.md)

來源：[12-15 spec-new-argon-1215](../../15/spec-new-argon-1215/01-前半.md) 與 [02-後半](../../15/spec-new-argon-1215/02-後半.md)。opus 盤點、兩隻 opus 分做 base 與 proc、opus 審兩輪。兩棵樹（`proto9/spec`、`proto9/spec-zh`）同步，`spec/spec/.exec --same-as` 兩個方向都 ok。

## 盤點

全表在 [01-盤點](01-盤點.md)。02-後半 40 條：已做 13、過時 2、不採 3、還要做 22；A 九處；C 前半 14 條（已做 3）；D 過時（使用者 12-16 改了做法，已做）。

## hook 搬家

使用者：「把spec/base/hook搬到spec/proc/hook」。`base/hook/` 整夾搬到 `proc/hook/`，排在 proc 子領域第一個（hook、kernel、ns）。base 與 proc 主線不再提 hook：base/call.md 兩張表的 hook 列拿掉、內容進 proc/hook 的 main 與 main-detail；proc/log.md 的兩處進 hook 細項。「hook」這個共用動作字由 proc/hook 自己宣告（使用者選項框裁）。

## 這次補的

- base：A 五句；ext 的 ls、add、rm 用詞、空清單；req 第一行的空白與跳脫（照收方 aoswire.py，補了互通的洞）、另一種寫法的找法順序，返回碼與框拆到 `req/main-detail-frame.md`；cmd 的 exec、mv 同夾、提示字；main-detail 的路徑不解連結。`.aosm`「可以拿來做任何用途」整點刪（使用者選項框裁）。
- proc：A 兩處；state 第一行一個字、`status` 是別名；ctl stop 回 0 不等停完、停之前先回完手上的；log 照字元碼排；kernel 的「指令 × 狀態」表（start、wake、rm、rm --kill、procs），重啟六節原樣拆到 `kernel/main-detail-restart.md`。

## 還等使用者裁

1. ext #1：手改 `"ext"` 後程式補 `"ext-added"` 不補 `"ext-deleted"`，規範說不補齊。照程式寫規範，還是改程式？
2. kernel #17：`exec` 回 0 時 `.sock` 不一定開好。寫進規範，還是改程式等開好再回？
3. kernel #18：對 add 進來的 `kill` 送 `ctl stop` 並記 stopped，跟「不替 add 進來的記狀態」不合。表裡 kill、sleep 兩列等這題。
4. proc #22：proc 級 `ctl pause` 沒程式在做，建議先不補。
5. hook #29：proc/hook 主線「一個物件同時是 agent 和 llm kernel」移去 agent／llm，還是留著？
6. 程式與規範不合四處：aosmt 不認物件形式的 `"meta"`（#23）、mapping 值認不認 `$AOS_HOME/`（#25）、沒給路徑要不要印用法（#27）、`which -a` 全標 yes（#29）。
7. A 裡 iface 兩句（`.aosma`→`.aosmi`、「以後可能換路徑」）：現在改還是等 iface-check 重做。

另有：hook 細項第 9 行含糊、hook #14、#15 等 hook 的事；kernel 這一級的 ext 清單不寫 `meta.json`（kernel:78），「本體裡的清單」對 kernel 不成立，是舊的落差。
