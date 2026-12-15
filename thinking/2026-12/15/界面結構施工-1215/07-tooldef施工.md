這份是界面結構加做的那一筆（tooldef 做成第一個三位一體的介面的夾：tooldef.md → tooldef/README.md、加 .exec 與 tooldef.json、出處表搬進夾）的施工紀錄：動了哪些檔、.exec 比 demo 改了什麼、驗的結果、自己判斷的、沒做的（12-15，線 iface-struct-1215）。

# tooldef 施工

← [入口](README.md)｜上一份 [06-施工紀錄](06-施工紀錄.md)

依據：窗口 12-15 早用選項框問「要不要加做一筆：把 tooldef 做成第一個三位一體的界面夾（tooldef.md → tooldef/README.md ＋ .exec，./tooldef ./tooldef 答 ok）？」，使用者選「做」（審查推薦；demo 先修、工具名用 tooldef、不取新名字）。做法照 [05](05-審查.md)「範圍那題」。條文一字不改、版號不升；新名字 0（`tooldef.json` 是 tooldef 第1條自己定的檔名，`tooldef` 是規範的名字）。

## 動了哪些檔

| 類 | 檔 |
|---|---|
| 搬 2 | `S/tooldef.md` → `S/tooldef/README.md`（只補第一行「這夾現在有…」與第二段一行導航）；`S/map/tooldef.md` → `S/tooldef/map.md`（第一行的字 `tooldef.md` 改 `tooldef`） |
| 新增 2 | `S/tooldef/.exec`（204 行，可執行）；`S/tooldef/tooldef.json`（name `tooldef`） |
| 改 7 | `S/README.md`（第 1 行、半頁開頭一句、樹那行 `tooldef/`、版號表那列的字 `tooldef/`（版號沒動）、出處那句）；`S/map/README.md`（第 1 行、表那列）；`proto9/tool/README.md`、`tool/lualib/README.md`、`tool/quotes/README.md`、`experiments/agent-1207/README.md`、`experiments/agent-1207/docs/各輪紀錄.md`（各一個連結） |

`S`＝`proto9/spec/aos`。做法同前兩筆：暫存複本 `git init`、`mv`、`fix_moved_links.py` 先看（9 個檔，沒有 `thinking/`），`--apply` 後還原 `map/history/tooldef.md`（凍結，照建議 1），手改，驗完只抄這些檔回 repo。speccheck 不用改：代號照舊是 `tooldef`，夾裡的 `map.md` 上一筆已經認了。

## .exec 比 demo 改了什麼

- **找執行入口照基礎通用規範・操作第5條全套**：demo 只認 `X/.exec`；現在先看 X 的 meta 的 `"mapping"` `".exec"`（meta 是 `.aosm` 的 `"meta"` 指的那份，否則 `meta.json`），再照 `AOS_MTPP` 每一段試 `X/<p>exec`、`X/<p>/exec`，最後 `X/.exec`；算數的是普通檔（連結跟到底）有執行權。`AOS_MTPP` 有被拒的段答 `error:`。`"mapping"` 那段是 aos 指令線正在寫進第5條的（基礎通用規範 0.6.0，還沒交）；照它現在的字做。
- **工具名 `tooldef`**，描述從程式裡搬到 `tooldef.json`（夾的描述只認這個檔）；不再認 `X tooldef` 那個參數，所以一個參數一律是 target，不用再要求「target 帶 `/`」。
- **答法照介面檢查程式第2、3條**：第一行一定是答案；不合時一行一個原因、`<target>: <原因>`，有幾個列幾個（demo 只說第一個）；判不了 `error:`、返回碼 2；等 `X tooldef` 最多 3 秒；任何例外都轉成 `error:`，不往 stderr 印。
- 跑 `X tooldef` 用絕對路徑（不會去 PATH 找）、stdin 空、stderr 丟掉、env 拿掉 `AOS_OBJ`、`AOS_OP`（操作第6條）；描述最多讀 1 MiB。

## 驗的結果（`unset AOS_*`）

1. **自己量自己**：`./.exec .`、`.exec <夾>`、stdin `{"target": "."}`、`aos exec ./proto9/spec/aos/tooldef ./proto9/spec/aos/tooldef`（repo 現在的 `proto9/aos/aos`，含 aos 指令線沒交的改動）都答 `ok`、返回碼 0。
2. **真工具**：`proto9/tool/base/` 十支（index_view、json_get、json_ls、list_dir、mail_ls、mail_send、mail_show、now、read_file、write_file）都 `ok`；檔案型的 `experiments/agent-1207/tools/echo`、`tools/fail`、`builtin/goal_done`，與 `tool/quotes/` 的 quotes_find、quotes_get、quotes_append 都 `ok`。不是工具的 `tool/p9ft`（夾）答兩個原因、`speccheck`（檔）答「the stdout of 'tooldef' is not JSON」，返回碼 1。
3. **demo 會判錯、現在判對的**：把 now 的 `.exec` 搬到 `.aos/exec`、`AOS_MTPP=.aos/`；把它搬到 `bin/run`、`meta.json` 寫 `{"mapping": {".exec": "bin/run"}}`。兩個 `aos which exec` 都找得到，現在答 `ok`；demo 答 `no executable .exec`。
4. **故意弄壞的**：`.exec` 拿掉執行權 → `no exec metatable (…)`；`tooldef.json` 的 name 改 `bad name!`、刪 `inputSchema` → 兩行各說一個；沒執行權的純文字檔 → `not executable …`；不在 → `not there`；`X tooldef` 睡 10 秒 → `error: waited 3 seconds …`、返回碼 2；`AOS_MTPP=/abs` → `error: AOS_MTPP: "/abs" is refused …`；兩個參數、stdin 不是 JSON → `error: usage: …`。
5. **speccheck**：HEAD 複本搬前搬後都是 6 errors、81 warnings，只差路徑與「1634 → 1638 citations、306 → 308 files」（`.exec` 與 `tooldef.json` 被掃到，引的條都合）。repo 工作樹（含別條線沒交的改動）是 14 errors、87 warnings，把我這幾個檔換回 HEAD 再跑也是一樣，差的不是這筆。
6. **連結**：`S/` 底下斷的 85 → 88，多的 3 個全在凍結的 `map/history/tooldef.md`（照建議 1 不碰）。

## 會跟著裝進去的

`proto9/install/install` 把整份 `spec/aos` 抄成 `$AOS_HOME/doc/spec`，所以裝出去會多 `doc/spec/tooldef/.exec`（可執行）與 `doc/spec/tooldef/tooldef.json`，`tooldef.md` 變成 `doc/spec/tooldef/README.md`；`doc/spec/tooldef/map.md` 要等 aos-mount 線代改的那一行進去才會被刪。這次沒碰 `proto9/install/`，沒建 `$AOS_HOME/iface/`。

## 自己判斷的

- 認 `"mapping"`：任務書要「條文承認的每一種」，`"mapping"` 還在工作樹、沒交；不認的話 aos 指令找得到的工具會被判不合，所以照工作樹的字先認。若那條最後改了字，這支跟著改。
- `X tooldef` 的返回碼不看（第1條只說 stdout 是那份 json）；跑不起來算不合，等太久算判不了。
- 版號表那列只把連結的字 `tooldef.md` 改成 `tooldef/`（同表其他有夾的列），版號與需要沒動。

## 沒做的

`proto9/install/`、`$AOS_HOME/iface/`（使用者 12-15 早：「AOS_HOME裡面不要塞太多東西，塞之前要給我確認。」）；`map/history/tooldef.md`；`.iface`（三位一體，檢查器就是實作，不另放）。
