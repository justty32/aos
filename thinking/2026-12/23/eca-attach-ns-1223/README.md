關進盒子的 eca 怎麼用 `aos call … eca open -a` 接上：對到一個固定檔 `P/.sock`，畫面從它轉過來；三方一致，有施工計畫，一題要他裁（做好之前今天先不先直接接）。

# eca-attach-ns-1223

← [12-23](../README.md)｜前一條 [ns-eca-1223](../ns-eca-1223/README.md)｜試驗 [一](trial.md)、[二](trial-2.md)、[讀程式的結果](code.md)、[小樣](relay.py)

他的話：「我必須要可以用aos call eca open -a來接上」「去想個辦法做mapping」「mapping到特定檔案」。P＝那隻 agent 的根。沒改 `proto9/`。

## 結論

1. **壞的有兩處。** 一是 `/tmp`：盒子裡是自己的，外面找不到畫面。二是 `aos call`：打 `aos call P eca open -a`，**每一隻**跑著的 eca 都被拒（「answers both ways」，退出碼 2），跟盒子無關，是規範寫的。在 P 裡打 `aos call eca open -a` 只有第一個問題（讀程式，沒試）。
2. **對到的那個檔用 `P/.sock`。** 每隻 agent 都有，盒子裡外同一個路徑，路徑多長都行。agent 在盒子裡自己接上畫面，外面的指令只搬字和按鍵，像 ssh，不靠 `/tmp`。
3. **不把畫面的 tmux socket 直接對到固定檔當長久做法。** `P/eca/screen.sock` 試過，接得上；但 tmux 會把人的終端機整個交給盒子裡那端，裡面還能叫外面這端用他的帳號跑指令。

## 今天的情形（真的試，haiku，`rest: hidden`）

| 從外面打 | 沒關 | 關著 |
|---|---|---|
| `aos call P eca open -a` | 被拒 | 沒單獨試，同一條規則 |
| `aos exec P eca open -a` | 接上 | 畫面開了，接不上（`no sessions`） |
| `aos req P eca open`、`eca close`、`agent ask` | 好 | 好 |
| `open`、`peek status` 印的 `tmux -L …` | 對 | **錯**，照打接不上 |
| `aos-eca-usage P`（讀程式，沒試） | 好 | 讀不到畫面 |

**什麼時候 `/tmp` 是自己的**：清單有 `fs`，且 `rest` 不是 `open`（沒寫就是 `hidden`）。這時在外面是 `P/ns/tmp`，每次起來清空。只限量的清單、`rest: open`：共用外面的，今天就接得上。`rest: open` 又 `hide` 了 `/tmp`：沒有 `/tmp` 可用，畫面開不起來；換 socket 位置後 `open` 說成功，幾秒內畫面就沒了，任何接法都救不了。

## 各種做法

| 做法 | 接得上 | 裡面若有惡意 |
|---|---|---|
| **轉接，經 `P/.sock`（選這個）** | 小樣：顯示、打字、改大小、`Ctrl-] d` 都好；一個按鍵 0.55 毫秒（直接接 0.33） | 指令只跑在盒子裡；拿不到人的終端機 |
| 固定檔 `P/eca/screen.sock`，外面直接接 | 好；印的那行照打也通。過 107 字要先 `cd` 再用短名 | `detach-client -E`、`lock-client` 在外面跑指令（試過，唯讀接也擋不住）；終端機被交進去；socket 換成連結會接到別的畫面 |
| 直接接 `P/ns/tmp/tmux-<uid>/<名>`（或 kernel 綁一個外面的夾，沒試） | 好，不用重起 agent | 同上 |
| 先綁單一 socket 檔 | **不行**：tmux 說 `Device or resource busy` | |
| 外面放連結讓 `tmux -L` 找到 | 好；目標不在時 tmux 會把連結換掉 | 同上 |
| 外面的 tmux 再包一個空盒子 | 好 | 指令落在空盒，終端機仍交進去 |
| 進到盒子裡接 | `nsenter` 被拒；先進它上一層的 user namespace 就進得去，沒試接畫面 | 終端機仍交進去 |
| tmux 留在外面，只關 CLI | 沒試；工程大得多 | 較安全 |

**另一個洞**：盒子裡改 `P/meta.json` 或 `P/eca/meta.json`，外面打 `aos exec P eca …` 就跑它的程式；`P/.sock` 換成連結，話會送到別隻。兩樣都試過成立。所以下面第 1、2 步要一起進。

「只有 `rest: hidden` 加 `net: off` 才真的關住」不變：轉接沒替盒子多開出路。

## 施工計畫（給正規實作線）

1. **不跑盒子裡給的程式**（`lib/base/aos_mt.py` 的 `attached`、`exec_target` 之前，`aos_ops`、`aos_call` 共用）：P 或上面任一層實例有 `ns/list.json`，就算關著；`eca` 一律用安裝裡的 `eca-attach`，P 直接傳給它；不跑 P 裡 `.exec`、`meta.json`、`.aosm` 指的程式（kernel 裝的信箱那支除外）；`.sock` 必須是真的 socket。別看 `ns/tmp` 在不在（清單拿掉後它還留著）。從 `~/aos/mnt` 進來先換成 `@real` 再查（掛載裡的 `.sock` 是連結）。
2. **`aos call`**（`lib/base/cmd/aos_call.py`）：`X/<字>/.exec` 和 `X/.sock` 都在、X 自己沒有 exec 時，走 exec 那邊。這種程式照規範把其他字原樣轉成請求，不算猜。X 自己有 exec 又收請求的，照舊拒絕。
3. **印的字**：`ecascreen.attach_cmd`、`end_cmd` 改印 `aos call P eca open -a`、`aos req P eca close`；呼叫處在 [code.md](code.md) 第 1 節。
4. **轉接**：agent 加請求 `eca tty <列> <欄> <TERM>`，開一個 pty，在裡面跑原本的 `tmux -L … attach`；輸入帶兩種記錄：字、新大小。`eca-attach` 先送 `eca open`，再設 raw、搬字、傳大小；自己認 `Ctrl-] d`；結束時還原終端機、等 0.2 秒、丟掉殘留輸入。回覆裡的控制字元不照印。舊 agent 不認得 `eca tty` 就說要重起。
5. **`aos-eca-usage`** 改問 agent。沒有 `/tmp` 可寫時，`open` 用一句話拒絕。

規範：`agent/eca/main-screen.md`（`open`、`open -a`、`peek`）、`agent/eca/impl/main.md`、`base/call.md`（Words that need the caller's side）、`base/cmd/req.md`、`proc/ns/main-detail.md`。

測試：① `aos call`、`aos exec`、P 裡的 `aos call eca …` 都走同一支；X 自己有 exec 又收請求仍拒絕；② 沒關、`hidden`＋`net: off`、`ro` 各接一次，打字、離開、終端機還原；③ 改大小；④ `detach-client -E`、`lock-client` 在外面沒留下檔；⑤ 按鍵被改掉，`Ctrl-] d` 仍離得開；⑥ 換 `meta.json`、`.exec`、`.sock` 連結都不生效，外層盒子裡的那隻也一樣；⑦ 很深的路徑、從掛載進來；⑧ agent 停掉，終端機還原。既有的 `check-main-screen`、`p-eca-kept.sh`、`p-eca-stay2.sh` 跟著改。

真的驗：暫存樹起一隻清單二的 eca，打 `aos call P eca open -a`；再試中文、貼大段、滑鼠、在自己的 tmux 裡接（小樣都沒試）。

轉接和印的字要 agent 重起一次才有；第 1、2 步裝好就生效。

## 今天能先放的最小改動

第 1～3 步：沒關的 eca 用 `aos call` 就接得上，也堵掉「跑它的程式」那個洞。關著的還接不上。要今天也接得上，加約 15 行：關著時直接接 `P/ns/tmp/tmux-<uid>/<名>`（名字由 P 算，不信回覆；是連結就拒絕），不用重起 agent；轉接做好就拿掉。洞見下題。

## 沒定的點

- **一（固定）**：`P/.sock`；`eca tty` 的記錄格式；第 1、2 步的規則。
- **二（開放）**：無。
- **三（還不用）**：離開鍵 `Ctrl-] d`、等 0.2 秒、不濾跳脫字元。
- **四（給他）**：一題。前三類不行：拿今天的方便換他帳號的風險，沒有預設能替他決定。

> 正式的接法要先做好、agent 重起一次。這之前，關著的 agent 今天要不要先直接接？
>
> - [ ] **甲（推薦）先直接接，印一行警告。** 今天就能用同一個指令。你接著的時候，那隻若有惡意，能用你的帳號在盒子外跑指令，離開後也可能還看得到你的終端機。
> - [ ] **乙 先不接。** 指令用一句話說還不行，等正式的做好。

盒子現在防的是出錯和用量，所以推薦甲。fable 贊成甲，astra 主張乙，argon 說該問你。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 沒關的 eca 要不要也轉接 | 都轉接（fable 主張照舊直接接） | 還不能設 | 第 4 步 |
| 跳脫字元 | 不濾：畫面仍能寫剪貼簿、畫假提示，像 ssh | 還不能設 | `eca-attach` |

沒試：關著時的 `--wait`、別的帳號、呼叫端自己也關著、盒子裡再有盒子、從 `~/aos/mnt` 接、關起來之前就開著的畫面。「離開後還看得到終端機」是推論：試到的是接著時盒子裡握有它，正常離開就放掉。
