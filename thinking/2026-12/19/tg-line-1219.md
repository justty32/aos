12-19 線 tg-line-1219 的紀錄：把 Telegram 橋 `proto9/tool/tg` 做回來並加上專線（平常接管家、`/connect` 直接接一隻 agent、`/over` 回管家），管家改成 fsm，另寫 `shell`、`line_connect` 兩支工具；程式交了、暫存樹驗過，活樹還沒上。

# tg-line-1219：Telegram 專線

← [12-19](README.md)｜程式：[proto9/tool/tg](../../../proto9/tool/tg/README.md)｜上樹步驟：[setup.md](../../../proto9/tool/tg/setup.md)

## 他說的（12-19，家機，窗口 main 轉述）

> 我出門之後，可以用telegram跟你們通話。這臺家機的mnt/user有了吧，讓管家發信到telegram。你這邊如果額度沒了，那就讓fsm opus接手，讓他透過telegram跟我交流。一個機制在於管家可以幫我接通專線，也就是telegram這條渠道，我會跟管家說：幫我接通這個opus fsm，那接下來telegram內就是我和opus fsm的一對一，直到我說over，纔回到管家那邊。

做的途中他補了五句：

| 原話 | 照做成什麼 |
|---|---|
| 「管家那邊，用fsm claude opus」 | 管家是一隻 fsm，模型走 llm-proxy 的 anthropic-opus（API 金鑰，訂閱額度沒了照樣能跑）；原始碼夾放 `~/repo/aos-private/butler` |
| 「over改/over」 | 掛斷是 `/over`；只打 over 是普通的字 |
| 「做幾個指令：/list xxx，這個xxx可以是mnt/底下的東西」 | `/list [路徑]` 看 `~/aos/mnt` 底下；指令表一列一個，好加 |
| 「就第二種」「如果沒辦法的話就用~/aos/user/」 | 管家的 cwd 原本要用它自己的夾，試了不行（`write_file` 故意不准寫進自己的夾），改用 `~/aos/user` |
| 「管家的工具配全配齊，包括shell」 | 管家拿 `tool/base` 全部加 `line_connect`、`shell`；`shell` 是新寫的 |

## 做成什麼樣

```
手機 Telegram ⇄ tg serve（樹外一支常駐，狀態放 <使用者>/tg/）
  平常：打的字 → 使用者信箱寄給管家（topic tg）；管家的信 →【管家】
  接通：打的字 → 直接寄給那隻（前面加一段英文說明）；那隻的信 →【opus】馬上到
  /connect 名字、/over、/who、/list、/help：程式自己處理，不寫信、不叫模型
別人寄給使用者的信：mail_copy 抄給管家 → 管家寫條子 →【管家】
  管家沒看（沒在跑、沒抄到、五分鐘還沒讀）才原樣轉，標〔未經管家〕
```

- **線路的狀態在程式手上**（`<使用者>/tg/line.json`），不在模型裡。管家用工具 `line_connect` 接；使用者也可以自己打 `/connect opus`，管家不通時照樣能用。掛斷只有使用者能。
- **名字**：樹裡跑著的 agent 的短名（`repo-aos/opus`），說最後一段 `opus` 就行；對到好幾個會列出來問。
- **每一則都標線路**：【管家】、【opus】、〔未經管家〕、〔tg〕（程式自己的話）。接通與掛斷都會公告，寫明是誰接的。
- **接通時別人的信**：先擋下，每封只給一行〔待看〕加標題，`/over` 之後照順序補上（我定的；env 的 `AOS_TG_HELD=quiet` 可以改成一行都不給）。
- **接通時那隻的信不抄給管家**（`mail_copy` 加了 skip 清單），省掉管家白叫模型。
- **在 Telegram 用「回覆」回某一則**，就是回那封信的寄件人；回管家的條子就是回原信。
- 舊版的按鈕（`decide`、`--opt`）這一版沒有。

## 怎麼驗的（都在暫存樹，假的 Telegram API，沒叫真模型，沒碰活樹）

- `fake/test.sh`（假 API、假 aos）與 `fake/test-tree.sh`（真的暫存樹，節點都是 human）兩支，每項檢查都餵錯一次看它變紅。
- 管家那一側與 `tg-up` 另有一支從頭跑到尾的（假模型的 fsm 管家）：建節點、重跑不多做、睡醒與整棵重起之後工具、提示、hook、cwd 都還在。
- 一隻沒寫過這些的 opus 獨立審：把三邊合在一起跑了一遍他的整段故事，抓到三個會讓他斷線的（信箱那一輪出錯 serve 就死、接通的那隻停了字就無聲無息、`/list` 遇到卡住的掛載會卡死整支），都修了、各看過變紅再變綠。
- 權杖：假權杖不在任何狀態檔、log、輸出、子行程參數裡。

## 還沒做、要他知道的

- **活樹還沒上**：步驟在 [setup.md](../../../proto9/tool/tg/setup.md)，窗口做；聊天的號碼要他在機器人按一次 Start。
- **管家的提示沒跟真模型對過**：第一次上線那幾句話就是驗收。
- **信不驗寄件人**：樹裡任何一隻都能假冒「使用者從 Telegram 寄的」信給管家，而管家現在有 shell。提示寫了只認使用者的根、危險的事再問一次，但擋得住的只有提示。
- **沒換版之前**，橋、兩支新工具、抄信的 hook 跑的是 repo 工作樹裡的檔；換版後照 setup.md「換版之後」那三步換到安裝裡。
- 管家讀過抄本就算處理了：它讀完還沒寫條子就斷了的那封不會自己補送。
- `tg serve` 是樹外的常駐，機器重開要再起一次；要不要做成樹裡的一個節點跟著樹起停，沒做。

## 新名字（都是我取的，他沒看過）

指令 `/connect`、`/over`（他定的）、`/who`、`/list`（他定的）、`/help`；工具 `line_connect`、`shell`（他定的）；腳本 `tg-up`、`butler-src`；檔 `butler-system.md`、`setup.md`、`tg-words.json`、`letter-head.txt`；狀態夾 `<使用者>/tg/`；env 的鍵 `AOS_TG_MNT`、`AOS_TG_WAIT`、`AOS_TG_HELD`（`AOS_TG_TOKEN`、`AOS_TG_CHAT`、`AOS_TG_FROM`、`AOS_TG_TO` 是舊版就有的）；信的 topic `tg`；Telegram 上的標記【管家】〔未經管家〕〔待看〕〔tg〕。

## 12-19 傍晚：橋改成使用者節點底下的 proc（線 tg-proc-1219）

他說「我希望他是掛載mnt/user底下的aos proc」，回答了上面「樹外常駐還是樹裡的節點」那題：樹裡的節點。

- proc `tg` 在 `<使用者>/kernel/procs/tg`，由 `kernel exec --name tg --log log $AOS_HOME/src/tg` 起（`tg-up serve`）；`src/tg` 只有 `.exec` 連到 tg，照 llm kernel、kernel 的原始碼夾的樣子，裝的時候連到 `lib/tg/tg`。proc 的字用 `lib/proc/proclib.py`（同 llm kernel、webchat）。
- 要重建什麼：state 夾從 `<使用者>/tg/` 搬到 `<使用者>/kernel/procs/tg/tg/`，檔與格式不變。proc 第一次起、自己的夾還空、舊夾有 `seen.json`，就把舊的抄一次（不能先手動搬：`kernel exec --name` 遇到夾已存在會拒絕）；舊夾留著，確認沒事再問他刪。舊的樹外 serve 還在跑，proc 不起。
- 新名字：只有 proc 名 `tg`、原始碼夾 `src/tg`（同名）、proc 的字 `tg line`、`tg line names`（沿用指令的字）。拆檔多出的檔名（`tgstate.py`、`tgup-*.sh`、`butler-system-hands.md` 等）是 repo 裡的程式檔，見 `proto9/tool/tg/docs/03-files.md`。
- 同時照新的大小規矩（程式檔 300 行、8 KB；README 4 KB）把 `proto9/tool/tg` 全夾拆過，行為不變（兩支假 API 的測試全綠、butler-src 產出逐檔相同）。

## 12-19 晚：整套搬到 aos-private（線 tg-private-1219）

他說「相關原始碼丟到~/repo/aos-private」，選「整套 tg 程式搬過去」：橋、`tg-up`、`butler-src` 與管家的提示、工具 `line_connect`、假 API 的測試、說明，都在 `~/repo/aos-private/tg/`，aos 不再裝（沒有 `lib/tg`、`src/tg`、`bin/aos-tg`、`tool/base/line_connect`）。留在 aos 的是通用的：工具 `shell`、`mail_copy` 與它的略過名單、使用者節點。

- proc `tg` 的原始碼夾是 `~/repo/aos-private/tg/src/tg`（`.exec` 連到 `../../tg`，`.decl` 收在那個 repo），直接從那裡跑、不用裝；tg 從 `$AOS_HOME/lib` 拿 aos 的 proclib，所以換過去不必等重裝。
- 要重建什麼：state 不動。proc 的目標從 `$AOS_HOME/src/tg` 換成上面那一夾；管家原始碼夾的 `line_connect` 連到 `~/repo/aos-private/tg/tool/line_connect`（只換連結，管家的對話留著）。`shell` 照舊，裝進安裝之後再換。
- 說明與上樹步驟在 `~/repo/aos-private/tg/README.md`、`setup.md`。
