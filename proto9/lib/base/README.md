`base/`：各夾共用的 Python 模組，一檔一件事；`aos_path` 讓入口找得到它們。

# proto9/lib/base

← [proto9/lib](../README.md)（入口怎麼找模組在那份）

| 模組 | 放什麼 |
|---|---|
| `aos_path` | 每個夾、每支程式在哪（`DIRS`、`PROGS`） |
| `aos_lib` | 把下面各模組的名字集中轉出，`import aos_lib as L` |
| `aos_args` | 一次呼叫的字 |
| `aos_help` | `help` 的回答 |
| `aos_data` | 讀原始碼夾與 tooldef |
| `aos_mt` | metatable 的找法 |
| `aos_box` | 關進 namespace 的實例：哪些路徑在裡面、外面可以跑什麼、連哪個 socket；只限 mem、cpu 的清單不算關（`limits_only`、`record_shuts`） |
| `aos_boxof` | 一個行程在哪隻 proc 的盒子裡：看它的 mount namespace 與 user namespace，不看它自己寫的環境變數（`Boxes`、`boxed_in`） |
| `aos_cgcap` | 這個行程頭上有沒有 mem、cpu 上限的 cgroup（`capped`）：有的話，它起的東西不另開 scope；不 import aos 的東西 |
| `aos_log` | proc 的 log：一行的格式、修剪、開檔 |
| `aos_logfind` | 找 X 的 log、加一行、看尾巴 |
| `aos_sdrun` | 給 `systemd-run` 的字，讓指令參數裡的 `$` 原樣傳下去（254 起才給）；不 import aos 的東西 |
| `aos_time` | aos 寫的 UTC 時間：2026-12-07T14:46:38Z |
| `aos_file` | 寫整個檔：同夾暫存檔再改名；JSON 照這樣讀寫 |
| `aos_json` | 讀外面來的 JSON：巢狀超過 100 層就不收（`loads`、`load`）；`copy` 抄一份 JSON 值；不 import aos 的東西 |
| `aos_pic` | 一個檔是不是能送的圖：看開頭幾個位元組認 png、jpeg、gif、webp，讀寬高，大小與像素上限；`load` 對開起來的那個檔檢查並讀出，不解碼；不 import aos 的東西 |
| `aos_real` | 穿過替身夾（裡面有 `@real` 連結）的路徑換成真的路徑 |
| `aos_use` | kernel 的 `readings`：格式名與 `meta.json` 的鍵（各只寫在這）、一行快照、參數檢查 |
| `aos_limit` | eca、llm 兩個 kernel 共用的上限表：`limits.json` 的讀、檢查、`ls`、`set`，`num` |
| `aos_stat` | 成本型別的運算：add、sub、merge、compare、scalar、convert、diff |
| `aos_stat_type` | 成本型別的底層：常數、`OpError` 與 `Broken`、`type.json` 的讀與檢查；`aos_stat` 轉出同名 |
| `aos_stat_claim` | 評估取用 part、match、limit_reading；宣稱檔的路徑 claim_path |
| `aos_stat_fit` | 型別夾合不合成本概念：comparable、addable、subtractable、scalar、reaches；值合不合型別 value_fits |
| `aospath`、`aoslib` | 舊名轉接，只給 aos 外的程式 |

底下的夾：[cmd/](cmd/README.md)（`aos` 指令）、[req/](req/README.md)（發請求與收請求）、`ext/`、`spec/`，見上一層的表。
