工具包每支工具做什麼、從哪來，以及參數與錯誤的共同規矩；從 tool/README 拆出來，內容逐字。

# proto9/tool：有哪幾支

← [proto9/tool](../README.md)

## 有哪幾支

| 工具 | 做什麼 | 從哪來 |
|---|---|---|
| `now` | 現在的 UTC 時間；`{"local": true}` 印本機時間帶時區與星期 | proto8 `peek_now_time` 改名 |
| `json_get` | `檔#/指標` 那一格的值，一行 JSON；太大印 `[too big]`；也讀 .md（標題當鍵）；檔超過 1 MiB 不讀、退 1 叫人改用 `read_file`（json_ls、index_view 同） | proto8 `json_get` |
| `json_ls` | 列 `檔#/指標` 底下的鍵或索引，一行一個；`long` 加型別大小、`depth` 往下幾層 | proto8 `json_ls` |
| `index_view` | 透過 index（`_index.json` 等）看一個夾或一格：一行「鍵 TAB 說明」 | proto8 `index_view` |
| `mail_send` | 寄信：`to`（對方 agent 的根，絕對路徑，可以帶空白）或 `re`（回信箱裡還在的哪一封）；那封讀完不在了用 `to`＋`re_id`（那封的 id，mail 第7條的退路："re" 放進 -j 的 JSON；12-10 第 360 段）；`title`（一行，不含 TAB 與其他控制字元，mail 0.7.0）、`text`、`keep`；`extra`（信的其他任何鍵，物件、可巢狀，照帶；不能有 id、from、at、to）；`topic`（哪一件事，短標記；用 `re` 回信不給就沿用那封的，mail 0.5.0；不含 TAB 與其他控制字元，0.6.0） | 新寫，接 `$AOS_AGENT_SELF agent mail send … -j` |
| `mail_ls` | 列自己的信（號碼、in/out、new/seen、對方、時間（沒有印 `-`）、標題，有 topic 的多一欄）；`new`、`all`、`n`、`topic`（只列這件事的）；空的印 `[no letters]` | 新寫，接 `agent mail ls` |
| `mail_show` | 看第 `n` 封；看完就沒，`keep` 留著 | 新寫，接 `agent mail show` |
| `read_file` | 原樣印一個文字檔；`start`（第幾行起）、`lines`（幾行）、`max_bytes`（預設 20000、最多 200000）；印不完最後一行 `[more] … next: "start": N` | 12-10 新寫（使用者第 359 段） |
| `list_dir` | 列一個夾：一行「名字 TAB file／folder／link／fifo… TAB 大小或連結指到哪」；`depth`（最多 10）、`offset`、`limit`（預設 200） | 12-10 新寫 |
| `write_file` | 寫檔，**只准寫在 cwd 底下，和另外給的夾**：被關起來的 agent 是它清單的 `rw`，或掛工具時寫（`agent tools add -- $AOS_HOME/tool/base/write_file /a /b`）；`mode`：`new`（預設，已經有就不寫）、`replace`、`append`；缺的夾自己建 | 12-10 新寫 |
| `shell` | 在 cwd（agent 的）跑一行 bash（`bash -c`，stdin 關著，自己一個行程組）：`command`、`timeout`（秒，預設 120、最多 290，超過拒絕：agent 自己給一支工具 300 秒）；印 stdout 接 stderr（照出來的順序），最後一行 `exit: <碼>` 或 `timeout after N s: …`（到時連它起的整組與底下各 session 的都停掉再殺，trap TERM 也沒用）；超過 16 KB 留頭 8 KB、尾 8 KB，中間一行說略了幾 bytes；環境只給 PATH、HOME、USER、LANG、LC_*、TERM、TMPDIR、AOS_HOME、AOS_AGENT_SELF、AOS_KERNEL、AOS_USER_KERNEL，其餘（token、key、別的 `AOS_*`、`ANTHROPIC_*`…）不傳，要多傳哪個，掛工具時寫名字（`agent tools add -- $AOS_HOME/tool/base/shell GH_TOKEN`，`agent tools get shell` 的 `argv` 看得到）；指令退 0 工具退 0，否則退 1；有程式因 agent 自己的 `mem` 上限被系統殺掉時，輸出裡有一行 `[note]` 說明（讀不到次數的箱子裡，指令以 137 結束時只說大概是）。agent 自己被關起來（`P/ns/list.json` 在）時，指令改在裡面再一層的箱子跑（`lib/proc/ns/nsinner.py`）：看得到 cwd 和清單 `ro`、`rw` 列的，`/tmp` 每次一個新的空夾；永遠看不到 agent 自己的實例；這些夾裡別的 proc 的夾（`kernel/`）與 sock 蓋掉，網路不給，清單寫了 `shell`（`{"net":"on","sock":[…]}`）才給；清單列了卻沒給的，輸出裡有一行 `[note]`；箱子做不起來就不跑；沒被關起來的 agent：**給了它就等於給了這個帳號在這台機器上能做的一切**（cwd 擋不住它寫哪裡）：只給信得過的 agent，或在它前面用 `before_tool` 的 `-b` hook 擺白名單 | 12-19 新寫（線 tg-line-1219，使用者「管家的工具配全配齊，包括shell」）；本體 `lib/aos_tool/shelltool.py`；**不連進任何原始碼夾** |

參數一律是 stdin 的一個 JSON 物件（tooldef 第2條），結果印 stdout；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。相對路徑照 cwd 算（agent 叫工具時 cwd 是 agent 的，agent 第28條）。路徑參數（`path`、index_view 的 `index`）開頭可以寫 `$AOS_HOME`、`$AOS_AGENT_SELF`、`$AOS_KERNEL`（或 `${…}` 寫法），後面接 `/`、`#` 或什麼都不接，工具換成環境裡那個變數的值；只換開頭那一段，別處的 `$` 照字面；那個變數沒設或是空的回 `VarUnset`。write_file 也換，換完照舊只准寫在可以寫的夾底下。三支 mail 靠 env 的 `AOS_AGENT_SELF` 知道自己是哪隻（agent 第17條：agent 叫工具時會給），要那隻 agent 在跑（mail 第4條）。
