relay-patches-1224：Duet 冷審 `eca open -a` 轉接的四份補丁都收進 main 了；按 Ctrl-] 平常不會變慢；打 `/exit` 離開，關進盒子和沒關的 eca 都乾淨。

# relay-patches-1224

接 [eca-attach-build-1223](../../23/eca-attach-build-1223/README.md)。依據他的原話：「甲 經 agent 的 .sock 轉接 (Recommended)」；12-23 16:50「喔，我最喜歡的就是不使用ctrl+],d，而是直接/exit退出。哈哈」。成本、上限、帳本、注意力都沒動。

## 四份補丁（改動的作者是 Duet）

| commit | 做什麼 | 新測試：舊程式 → 新程式 |
|---|---|---|
| 8e477dc09 | 關著的 agent 把自己的 `eca` 夾搬走，`aos call P eca open -a` 退 126，不改當請求送 | ns-box 22 項不過 → 227 過 |
| 3b9d815dd | 畫面一直叫終端機回話，也離得開；多認幾種回答 | eca-relay 10 項不過 → 145 過 |
| a594d7eb2 | 回覆上限 `maxout` 走 `.in`/`.out` 也算 | 2 項不過 → 147 過 |
| 5eefd1f80 | 寫 `.in` 守時限和取消 | 2 項不過 → 152 過 |

## 第二份改了什麼

Duet 的做法是每按一次 Ctrl-] 就停畫面 2 秒，`Ctrl-] [` 每次都慢。改成平常不停：10 秒內兩次 `Ctrl-] d` 落空（d 在 Ctrl-] 後 2 秒內到，但 Ctrl-] 已被別的字取消），下一個 Ctrl-] 才停 2 秒。只有一個常數 `HOLD`（`ecatty.py`）。

- 正常畫面：按鍵到看到回顯最慢 21 毫秒（假畫面，含測試自己的誤差）；真的 CLI 上的數字見下。
- 壞畫面：插樁量是第 3 到 4 次 `Ctrl-] d` 離開；測試印 4 到 5 次（離開要約 1 秒，會多按），上限 5（終端機在 0、50、300 毫秒外，和一直要回報標題）。只認回答、不停畫面的話，按 5 次都離不開，所以停是必要的。
- 剩下的：正常畫面裡，10 秒內兩次「Ctrl-] 加別的鍵，2 秒內又打了 d」，下一個 Ctrl-] 也會停 2 秒。打的字不會掉。

## 真的試過（haiku，暫存樹）

在 5eefd1f80 上跑，兩隻各一遍：關進盒子的（`rest: hidden`、`ps: own`、2G、200%）和沒關的，結果一樣。

- `/exit`：約 1 秒回到殼，退 0，`stty -a` 前後一樣，游標在、離開了 alternate screen、滑鼠回報關掉、殼能用、沒有 stack trace。印的是 `[the relay from … ended]`。agent 閒著、session id 沒變、畫面 closed、沒有留下行程；再 `open -a` 接回同一段對話，再 `/exit` 也一樣。沒有要修的。
- Ctrl-D 兩次、Ctrl-C 兩次、模型答到一半 `/exit`：一樣乾淨。答到一半 `/exit`，那段回答就沒了（CLI 自己停的）。
- 剛接上、CLI 還在啟動就打 `/exit` 加 Enter：字進了輸入框，那個 Enter 沒算，要再按一次。
- `Ctrl-] [`：5 到 7 毫秒進捲動模式；但 CLI 用整個畫面，tmux 沒有歷史可捲（`[0/0]`），看舊的要用滾輪，滾輪有動。
- `Ctrl-] d`：0.36 秒離開，中間夾滾輪也行；模型答到一半離開，回答照樣寫完。中文、200 行貼上都完整。
- 沒試：人在 Windows Terminal 親手按；真的 CLI 配壞畫面（壞畫面是照著演的）；codex、pi 的畫面。

## 家機那兩個 commit（69ba356ac、84e90d895）在這台（systemd 255）

沒有毛病，沒改。連同本線的測試在 5eefd1f80 上再跑：14 組 1108 過 0 不過，`p-srv-two` 17 過，`p-p9ft-sock` 21 過。真的 eca：關進盒子的 CLI 在 MemoryMax 2G、CPU 200% 的 scope 裡，問答一輪有回；參數裡的 `$HOME ${X} $$` 原樣到 CLI，proc 的 scope 和 eca CLI 自己的 scope 兩條路都看到。

## 沒修，留給窗口排

- 離開後有些模式沒設回：原點模式、定位點、文字和背景顏色、沒關的連結、游標形狀。
- tmux 開 `set-clipboard on` 時，盒子裡讀得到 tmux 的剪貼內容。
- `P/meta.json` 巢狀太深，`aos req`、`aos call` 會印 RecursionError。
- 直接 `aos req P …` 的回覆原樣上終端機，不過濾。
- `eca open` 那個請求沒有時限：關著的 agent 塞滿 `.in` 能讓人等到按 Ctrl-C。
- `eca/`（尾巴帶斜線）的寫法沒另外處理。
- **名單只有 mem／cpu、沒關檔案的 eca，上限管不到 CLI**：它的 CLI 被放進另一個 scope（`aos-eca.slice`），MemoryMax 是 infinity。跟本線無關，以前就這樣；`spec/proc/ns/impl.md` 寫過這個機制（裡面碰得到 session 就會另開 cgroup），但 eca 天天會碰到。關檔案的（如 navbot）沒這問題。屬於上限的事，沒動。
- 補丁 1：自己做的連結再指到連結（兩層以上）沒擋。
- 走 `.sock`、對面不讀、stdin 幾百 KB 時，寫那一下時限管不到。

## 自己選了什麼（沒問他，都能改）

| 選了什麼 | 類 | 改哪裡 |
|---|---|---|
| 兩次落空才停、10 秒內算、停 2 秒 | 3 | `ecatty.py` 的 `HOLD` |
| 停住時什麼鍵都不提早結束（Duet 版方向鍵可以） | 3 | `LeaveKeys` |

## 怎麼驗

`proto9/test/run <home> --only eca-relay ns-box base-fixes mail mail-pointer stub-view fit-test`。真 CLI 那幾項的腳本在 `~/aos/scratch/relay-patches-1224/partB-notes/`（`all.sh <commit>` 整套重跑），暫存，不進 repo。
