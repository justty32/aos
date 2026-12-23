`aos call P eca open -a` 對每隻 eca 都接得上，關進盒子的也行：畫面經那隻自己的 `.sock` 轉接（甲段 7c68e7615，乙段同本檔一起交）。

# eca-attach-build-1223

照 [計畫](../eca-attach-ns-1223/README.md) 五步做完。他的原話：「我必須要可以用aos call eca open -a來接上」；裁了「甲 經 agent 的 .sock 轉接」「乙 先不接」（轉接做好前不先開臨時的接法）。

## 做了什麼

- **甲段**：`X/<字>/.exec` 有掛程式，`aos call` 就跑它，X 正在收請求也一樣。關著的 agent（它或上層實例有 kernel 寫的 `ns/list.json`）夾裡給的程式、連結、mapping，外面一律不跑、不跟；只跑安裝裡的 `eca-attach` 和信箱程式。socket 開了再驗一次是不是它自己夾裡那個。判斷都在 `lib/base/aos_box.py`。
- **乙段**：新請求 `eca tty`（`agentecatty.py`）：agent 在自己那邊開 pty 接 tmux，只有位元組過請求。呼叫端（`ecatty.py`）自己認 Ctrl-] d，不靠對面，所以對面留不住人。`aos-eca-usage` 改成請 agent 自己量（`eca quota`），關著的也量得到。
- 規範：`agent/eca/screen-relay.md`（新）、`main-screen.md`、`eca-usage.md`、`base/call.md`、`base/cmd`、`base/req`。

## 換版時

- 裝好就生效：呼叫端的一切（`aos call` 的規則、不跑盒子裡的程式、轉接的這一頭）。
- 要那隻 agent 重起一次：`eca tty`、`eca quota`，和印出來的字。沒重起時：沒關的照舊直接接上；關著的只印一行說要重起，什麼都不開；`aos-eca-usage` 退 1，說要重起。

## 真的試過（haiku，暫存樹，2026-12-23）

- 關著（rest hidden）、關著又斷網、沒關，三隻都從外面用 `aos call P eca open -a` 接上，Ctrl-] d 離開退 0，`stty` 前後一樣。
- 關著那隻：打中文有回、縮放跟著變、貼 1500 行（56 KB）CLI 認成 1500 行；滑鼠位元組不弄亂畫面，也不擋離開鍵；在自己的 tmux 裡接得上。
- 關著那隻的 `aos-eca-usage` 讀到真的額度。
- 沒試：在 Windows Terminal 上由人親手按；滑鼠真的拖曳；codex、pi 的畫面。

## 發現、沒修

- Claude Code 現在在寬畫面的輸入框右邊畫一隻蝸牛，`aos-eca-usage` 會當成框裡不是空的而拒絕（什麼都不打）。畫面縮到 74 欄就讀得到。讀法是舊的，這條線沒動。
- `kill -9` 呼叫端的話，終端機會留在 raw 模式。
- 畫面的控制碼不過濾（跟 ssh 一樣）：盒子裡的能寫剪貼簿、畫假的提示。

## 自己選了什麼（沒問他，都能改）

| 選了什麼 | 別的選法 | 改哪裡 |
|---|---|---|
| 沒關的 eca 也走轉接，只有一條路 | 沒關的照舊直接接 tmux | `eca-attach` 的 `RELAY_ALL` |
| 請求叫 `eca tty`、`eca quota` | 別的名字 | `agenteca.py`、規範兩頁 |
| `aos call` 兩邊都有時跑掛著的程式；原地改字，不開新版號。12-18 他定過「兩邊都有就報錯」，現在只剩 X 自己有程式又收請求時才報 | 只給 `eca` 開例外 | `spec/base/call.md`、`aos_call.py` |
| 有任何 `ns/list.json` 都算關著，只限記憶體的也算 | 只看有沒有關檔案 | `aos_box.py` |
| 關著的舊 agent 一律不接，叫人重起 | 共用 `/tmp` 的先直接接 | `eca-attach` |
| 外面經關著的 kernel 夾、再跟連結去找別處的實例，現在不通 | 給白名單 | `aos_box.py` |
| 額度量到一半沒收到回話退 4（可能已打了字） | 退 1 | `eca-usage` |
| `aos-eca-usage -t` 最多 120 秒 | 不設上限 | `ecaquota.py`、`eca-usage` |
| 那邊不認得的 TERM 當成 `xterm-256color` | 拒絕 | `ecascreen.py` |
| 送出最多積 8 MiB、收進最多積 256 KiB、等回話 20 秒 | 別的數字 | `ecatty.py` |

## 怎麼驗

`proto9/test/run <home> --only eca-relay ns-box stub-view ns-sock base-fixes mail mail-pointer eca-clear eca-kernel-line fit-test`，加 `test/misc` 的 `eca`、`eca-kept`、`eca-stay2`、`p9ft-sock`。兩段都先給沒看過的 opus 當壞人審過，找到的補了才交。乙段補的：畫面叫終端機改送 8 位元控制碼就擋得住 Ctrl-] d、回話灌爆記憶體、量額度的人走了鎖還留著、離開前打的字會掉、不認得的 TERM 接不上。補完沒有再請人審一次。沒跑完的：`fit` 的整張交叉表和全套。
