工具包每支工具做什麼、從哪來，以及參數與錯誤的共同規矩；從 tool/README 拆出來，內容逐字。

# proto9/tool：有哪幾支

← [proto9/tool](../README.md)

## 有哪幾支

| 工具 | 做什麼 | 從哪來 |
|---|---|---|
| `now` | 現在的 UTC 時間；`{"local": true}` 印本機時間帶時區與星期 | proto8 `peek_now_time` 改名 |
| `json_get` | `檔#/指標` 那一格的值，一行 JSON；太大印 `[too big]`；也讀 .md（標題當鍵） | proto8 `json_get` |
| `json_ls` | 列 `檔#/指標` 底下的鍵或索引，一行一個；`long` 加型別大小、`depth` 往下幾層 | proto8 `json_ls` |
| `index_view` | 透過 index（`_index.json` 等）看一個夾或一格：一行「鍵 TAB 說明」 | proto8 `index_view` |
| `mail_send` | 寄信：`to`（對方 agent 的根，絕對路徑，可以帶空白）或 `re`（回信箱裡還在的哪一封）；那封讀完不在了用 `to`＋`re_id`（那封的 id，mail 第7條的退路："re" 放進 -j 的 JSON；12-10 第 360 段）；`status`、`title`（一行，不含 TAB 與其他控制字元，mail 0.7.0）、`text`、`keep`；`topic`（哪一件事，短標記；用 `re` 回信不給就沿用那封的，mail 0.5.0；不含 TAB 與其他控制字元，0.6.0） | 新寫，接 `$AOS_AGENT_SELF agent mail send … -j` |
| `mail_ls` | 列自己的信（號碼、in/out、new/seen、status、對方、時間、標題，有 topic 的多一欄）；`new`、`all`、`n`、`topic`（只列這件事的）；空的印 `[no letters]` | 新寫，接 `agent mail ls` |
| `mail_show` | 看第 `n` 封；看完就沒，`keep` 留著 | 新寫，接 `agent mail show` |
| `read_file` | 原樣印一個文字檔；`start`（第幾行起）、`lines`（幾行）、`max_bytes`（預設 20000、最多 200000）；印不完最後一行 `[more] … next: "start": N` | 12-10 新寫（使用者第 359 段） |
| `list_dir` | 列一個夾：一行「名字 TAB file／folder／link／fifo… TAB 大小或連結指到哪」；`depth`（最多 10）、`offset`、`limit`（預設 200） | 12-10 新寫 |
| `write_file` | 寫檔，**只准寫在 cwd 底下**；`mode`：`new`（預設，已經有就不寫）、`replace`、`append`；缺的夾自己建 | 12-10 新寫 |
| `aos_decl` | 讀一個物件的宣告（`.decl`），什麼都不叫：`object`（路徑）、`words`（只列這些字開頭的）；印的跟 `aos decl X 字…` 一字不差，宣告寫錯的每件後面多一行 `[warning] …`；沒宣告印一行 `[nothing declared] …`（還說可以問它的 help）、退 0；X 不在回 `NotFound` | 12-18 新寫（線 call-abi），接 `aos decl` |
| `aos_call` | 照宣告的一條叫一個物件：`object`、`key`（`aos_decl` 印的那個鍵）、`args`（名字 → 值，給有 `"args"`、每個參數都有 `"name"` 的條；`"args": []` 也算，就是不帶參數）或 `argv`（鍵後面原樣接的字，給沒寫 `"args"` 或參數沒名字的條）、`names`（鍵裡每個 `<…>` 依序填的字）、`stdin`；照規範「照宣告組出一次呼叫」組字，鍵是 exec 就 `aos exec`、是 req 就 `aos req`（不走 `aos call`）；結果是那次呼叫的 stdout 接 stderr、退碼照它；沒那一條、`needs` 有 `tty`、參數不合都拒絕、什麼都沒叫（拒絕時宣告的警告照樣附上）；限時 120 秒（到了連它起的整組行程一起收）。**給了它就等於給了這個帳號在整棵樹與這台機器上能跑的一切**（見 [03-add-to-agent](03-add-to-agent.md)） | 12-18 新寫（線 call-abi）；**不連進任何原始碼夾**，要給的人自己加（見 [03-add-to-agent](03-add-to-agent.md)） |
| `shell` | 在 cwd（agent 的）跑一行 bash（`bash -c`，stdin 關著，自己一個行程組）：`command`、`timeout`（秒，預設 120、最多 290，超過拒絕：agent 自己給一支工具 300 秒）；印 stdout 接 stderr（照出來的順序），最後一行 `exit: <碼>` 或 `timeout after N s: …`（到時連它起的整組與底下各 session 的都停掉再殺，trap TERM 也沒用）；超過 16 KB 留頭 8 KB、尾 8 KB，中間一行說略了幾 bytes；環境只給 PATH、HOME、USER、LANG、LC_*、TERM、TMPDIR、AOS_HOME、AOS_AGENT_SELF，其餘（token、key、`AOS_TG_*`、`ANTHROPIC_*`…）不傳；指令退 0 工具退 0，否則退 1。**給了它就等於給了這個帳號在這台機器上能做的一切**（cwd 擋不住它寫哪裡）：只給信得過的 agent，或在它前面用 `before_tool` 的 `-b` hook 擺白名單（跟 `aos_call` 一樣） | 12-19 新寫（線 tg-line-1219，使用者「管家的工具配全配齊，包括shell」）；本體 `lib/aostool/shelltool.py`；**不連進任何原始碼夾** |
| `line_connect` | 執事專用：替使用者在 Telegram 上接通一隻 agent，`name`（使用者說的名字，一行、1～80 字）；跑 `tg line connect <name> --by butler --user <使用者>`（state 夾由 tg 照使用者定，12-19 起是 proc 的 `<使用者>/kernel/procs/tg/tg`）（使用者＝`AOS_AGENT_SELF` 去掉最後的 `/kernel/procs/<名>`；`tg` 先找 `$AOS_HOME/lib/tg/tg`，再找 repo 的 `proto9/tool/tg/tg`），印它的輸出，它退 0 工具退 0，否則退 1；找不到 `tg` 回 `ProgramMissing`，自己不在 `…/kernel/procs/<名>` 回 `SelfBad`。掛斷（`/over`）只有使用者能，沒有工具 | 12-19 新寫（線 tg-line-1219）；程式在 [tg](../tg/README.md) |

參數一律是 stdin 的一個 JSON 物件（tooldef 第2條），結果印 stdout；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。相對路徑照 cwd 算（agent 叫工具時 cwd 是 agent 的，agent 第28條）。路徑參數（`path`、index_view 的 `index`）開頭可以寫 `$AOS_HOME`、`$AOS_AGENT_SELF`、`$AOS_KERNEL`（或 `${…}` 寫法），後面接 `/`、`#` 或什麼都不接，工具換成環境裡那個變數的值；只換開頭那一段，別處的 `$` 照字面；那個變數沒設或是空的回 `VarUnset`。write_file 也換，換完照舊只准寫在 cwd 底下。三支 mail 靠 env 的 `AOS_AGENT_SELF` 知道自己是哪隻（agent 第17條：agent 叫工具時會給），要那隻 agent 在跑（mail 第4條）。
