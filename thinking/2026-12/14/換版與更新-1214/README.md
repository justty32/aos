這份是「有了 aos-boot 之後怎麼換版」的想法入口：照使用者落定的最簡單做法（shutdown → `rm -rf $AOS_HOME` → 重跑安裝 → boot）在暫存夾走一遍的結果、它成立的條件、現在違反的地方，與從 `aos9-switch` 走過去的順序（只想，沒動程式、規範、說明）。

# 換版與更新（12-14 晚）

← [2026-12-14](../README.md)｜線 upgrade-think-1214｜只想；日索引那一列沒加

> 派人去幫我想想，在爲來aos-boot之後，aos-switch換版腳本會長啥樣？我會希望改名爲aos-update和aos-upgrade，update用於確定換版的可能性與影響。預期所謂的更新，就是請用戶先aos-shutdown，然後跑aos-update && upgrade...算了，可以的話還是希望能簡單一點，用戶只需要rm -rf $AOS_HOME，然後重跑安裝就好。至於mount會出啥事就不管，然後我們也跟用戶說了你必須aos-shutdown，所以在正在跑的時候跑安裝程式，這個風險就用戶自己承擔。就照理來說，只是替換一下檔案而已，應該還好吧。

前提（同一晚定的）：`aos-boot`／`aos-shutdown` 取代 `aos9-up`／`aos9-down`，固定一個 root kernel，沒有 `conf/*.env`；`install.sh xxx`，xxx 就是 `AOS_HOME`；log 預設不寫；**registry 預設開**（他後來改口：「算了，registry還是預設開，好了。」要關寫 `{"registry":"off"}`）。

分檔：[01-現況](01-現況.md)（`aos9-switch` 做了什麼、哪些是結構逼出來的）｜[02-實測](02-實測.md)（暫存夾走一遍、boot 之後、正在跑時就裝）｜[03-提案與順序](03-提案與順序.md)

## 結論

1. **最簡單的做法成立，實測走得通。** 停 → 刪 → 同一個路徑重裝 → 起：三隻（一隻 agent、一個巢狀 kernel、它底下的 agent）全部自己醒來，對話紀錄還在。重裝 0.3 秒、3 MB。
2. **它成立只靠一件事：裝回同一個路徑。** 樹裡記的都是指進 `$AOS_HOME` 的絕對路徑（名單的 target、agent 存檔裡的工具／鉤子／llm、本體裡的連結、Claude Code 的 hook 設定）。路徑不變就全部接得回來。`aos9-switch`（72 KB）的大半（改名輪替、改寫名單路徑、重抄範本、搬排法）是「每版一個帶日期的夾」逼出來的，新做法用不到。
3. **代價兩個**：上一版不留著，退回＝checkout 舊 commit 再做一次同樣四行；新舊兩版不能並排裝。
4. **「AOS_HOME 只放裝進去的」這條規矩早就有**（安裝佈局第 11～14 條）。現在違反它的有三處，家機活樹的 `home` 裡就有裝完以後手改的東西，重裝會被蓋回去（下一節）。
5. **`aos-update`、`aos-upgrade` 都不需要。** update 原本要做的「確定可能性與影響」只剩兩句話大小的事，放進現成的兩支：安裝時看有沒有行程還在用那個夾，有就印警告；boot 時讀不懂舊樹就停下說一句、不覆寫。
6. **他說「只是替換檔案，應該還好」大致對。** 安裝程式只肯裝進空夾，所以不會有寫到一半的檔。實際會壞的是刪掉到裝好之間那一小段（那時起的東西會失敗、而且停在 stopped 不會自己回來），與裝好之後新舊程式混著跑到下次重起。
7. **有一次不簡單：aos9 改名成 aos 那一次。** 舊樹釘著 `…/aos9/home/lib/agent-1207/…` 這些名字，名字一換全部斷。那一次要嘛起一棵新樹，要嘛最後用一次改寫路徑的程式。

## 現在放在 AOS_HOME 裡、刪了會丟的

| 東西 | 在哪 | 重裝之後 |
|---|---|---|
| 家機活樹裝完後手改的出廠內容 | `~/aos9/home/src`：少了 6 夾（alice、eca、eca-claude-sub、wca-fake、webchat-fake、webchat-maigpt）；eca-claude 拿掉 `notes_path` 與系統提示的筆記那一行。跟同一個 commit 的乾淨安裝 diff 出來的，改在裝完 6 分鐘後 | 6 夾全回來；筆記那行變回預設的 `wf/ws/eca-aos/notes.md` |
| `install --notes` 給的筆記路徑 | `src/eca-claude/notes_path`、`agent/system.md` | 忘了再給就是預設 |
| 直接在 `src/` 裡改的設定 | `src/llm/llm/conf.json`（模型、金鑰檔路徑）、`src/webchat-*/webchat/conf.json` | 回到出廠（家機這兩份沒改過） |
| 上一版 | `home-backup` | 新做法沒有這個夾 |
| 執行時寫進去的 `__pycache__` | `lib/agent-1207/builtin/` | 重建，不礙事 |

**不會丟**（本來就在外面）：kernel 樹 yyy 整棵（本體、信、agent 存檔、名單、`K/kernel/conf.json` 的 registry 開關、log）；eca 的對話（在 Claude Code 自己的夾，id 記在本體 `eca/session.json`）；帳號夾；殼設定；p9ft（從 repo 跑）與掛載點。

## 規矩怎麼寫

佈局第 11～14 條不用改，補三句（字是提案）：

- **樹裡指進 `$AOS_HOME` 的路徑算介面**：`bin/<指令>`、`src/<名>`、`tool/<包>/<工具>`、被連結的 `lib/` 檔，改名或拿掉等於要所有舊樹重做。
- **換版＝同一個路徑整棵刪掉重裝**；安裝不收每台機器自己的選項（現在的 `--notes`）。
- **`aos-boot yyy` 拒絕 yyy 在 `$AOS_HOME` 裡面**（不然 `rm -rf` 連樹一起刪）。

現在違反的：① `--notes` 把每台機器的設定寫進 `src/`（第 13 條）；② 出廠內容不是他要的，所以裝完要手刪手改；③ 程式執行時往 `lib/` 寫 `__pycache__`（第 12 條；`builtin/mail_gate` 沒有 `.py` 副檔名，安裝時先編不到它）。另外 `lib/agent-1207`、`lib/aos9` 這種帶日期版號的夾名被樹記著，是結論 7 的來源。

## 提案的更新流程（README 四行）

```sh
aos-shutdown yyy                                     # stop the kernel you booted (every one, if several)
git pull                                             # in your clone
rm -rf "$AOS_HOME" && tool/install.sh "$AOS_HOME"    # the same path as before
aos-boot yyy                                         # what was running comes back
```

下面接三句：`$AOS_HOME` 裡只有安裝放進去的東西，自己的 agent、工具、金鑰別放裡面；沒先 shutdown 就裝，跑著的繼續用舊程式到下次重起，中間那一小段起的東西會失敗；要退回就 checkout 舊的 commit、同樣四行再做一次。

## 要他拍板（只問方向）

1. **以後換版只有「同一個路徑重裝」這一條路嗎？** 是的話不留上一版、不並排裝，`aos9-switch` 整套（含範本重抄、`home-backup`、搬排法）可以刪。推薦：是。
2. **新版讀不懂舊樹時怎麼辦？** 轉正前照「當成沒有舊版」：boot 停下說一句、請用戶換一棵新樹，不做格式編號、不寫遷移。還是現在就要編號？推薦：轉正前不做編號，只做「讀不懂就停、不覆寫」。
3. **aos9 改名成 aos 那一次，家機與公司機的活樹要帶過去，還是各起一棵新的？** 帶過去要改寫樹裡的路徑一次；起新的，窗口那幾隻的信與 agent 存檔留在舊樹。推薦：起新的。
4. **以後更新都是他本人在普通的殼裡跑嗎？** 樹裡的 agent 跑不了這四行（第一行就把自己停掉）。窗口也要能自己換版的話，得留一支十行內的分離腳本。推薦：他本人跑。

## 他的回答（12-14 晚）

「安裝前是否還有程式在用AOS_HOME，我覺得不需要做程式去確認，因爲AOS_HOME就像是普通的apt安裝後的結果，他是靜態的，我們不知道也不該知道他正在被誰用。四題都按照建議。我改過的出廠內容就是我想要的，幫我按照這套去改repo/aos/proto9」

- 安裝前不檢查有沒有程式在用 AOS_HOME（「靜態的」，像 apt 裝好的東西）。提案裡「印行程警告」那一步拿掉。
- 四題都照推薦：只走同一路徑重裝、`aos9-switch` 整套可刪；讀不懂舊樹就停、不做遷移；改名那次各起新樹；換版由他本人在普通殼裡跑。
- 家機手改過的出廠內容就是他要的：repo 照著改（排在 log／registry 那條線之後）。
