fixes-1224b：四個小毛病修好：從外面複製關進盒子的 agent 不再跟著連結讀到盒子外；暫存樹不再帶到 Claude 的變數；`eca watch` 能用了；放在自己底下的孩子跟著本尊有 log。

← [2026-12-24](../README.md)｜前兩條與第四條從 [hr5-self-fork-1224](../hr5-self-fork-1224/README.md)「還開著」來

## 他的話

「能多派就多派」；「那批小修現在先做」。

## 以前與現在

| | 以前 | 現在 |
|---|---|---|
| 從外面 `aos-fork K <關進盒子的> x` | 它把 `agent/save.json` 換成連到盒子外的連結，內容就進了孩子 | 打開的檔不在它自己的夾裡就拒絕（結束碼 1）；timer 清單、ext 清單、圖片、guard、Claude 記憶一樣查。沒關盒子的照舊跟連結 |
| `wf/tools/scratch` 的環境 | 只拿掉 `AOS_*`，其他全帶（Claude 的收信 socket 與 token 也在內） | 只帶列名的（`scratch_env.py` 的 `KEEP`，加 `LC_*`、`HEAVY_*`）；要多帶用 `SCRATCH_KEEP=名字,…` |
| 一輪正在跑時 `X eca watch` | `internal error: 'Out' object has no attribute 'flush'` | 跟到這一輪答完，印出新增的對話行 |
| `aos-fork <自己的根> . x` 的孩子 | 一律沒有 log | 本尊有 log，孩子就用同一個檔名；本尊沒有就沒有（kernel 的預設本來就是沒有） |

指令與選項都沒變。別條線若是靠「先 `export X=…` 再 `scratch run`」把自己的變數帶進去，現在要寫 `SCRATCH_KEEP=X`，或 `scratch run <env> -- env X=… 指令`。找過各線暫存夾裡的腳本，沒看到有人這樣用。

## 冷審抓到、補了的

- 複製 Claude 記憶夾時，它趁複製到一半把一個子夾換成連到外面的連結，外面的夾名會進孩子，連到 `/` 還可能讓 `aos-fork` 走不完。改成一層一層從打開的夾往下開，永遠不跟連結。
- 暫存樹：API key 與模型的變數（如 `ANTHROPIC_DEFAULT_*_MODEL`）也不帶了，已寫進 `scratch -h`；agent 拿的是 `up` 那時的環境，所以要在 `up` 就給 `SCRATCH_KEEP`。

## 還開著

- 本尊若用 `--log out.txt` 這種不叫 `log`、`log.*` 的名字，放在自己底下的孩子還是沒有 log：kernel 不說那個名字，照「找 log」的規矩也找不到。
- 圖片或記憶檔若大得離譜，`aos-fork` 會照樣抄完（本來就這樣）。
- `proto9/test/run` 自己仍只拿掉 `AOS_*`；經 `scratch run` 跑就是乾淨的。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪改 |
|---|---|---|---|
| 暫存環境帶哪些名字 | `KEEP` 那張表 | 叫的人 | `SCRATCH_KEEP`；表在 `wf/tools/scratch_env.py` |
| 本尊沒有 log 時 | 孩子也沒有 | 叫的人 | 自己 `kernel exec --log` |
| 工具測試放哪 | `wf/tools/test_scratch_env.py`（照旁邊幾支的放法，沒開 `test/` 夾） | 都行 | 搬檔 |

## 測試

`proto9/test/misc/p-fork-box.sh`、`p-eca-watch.sh` 是新的，`p-self-fork-own.sh` 加了 log 那幾條，`wf/tools/test_scratch_env.py` 測環境。各自在舊程式上都有該不過的。
