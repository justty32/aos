audit-tails-1220：他 12-20 傍晚五個裁決都做了（json_get 等 1 MiB 上限、compact 與回合一次一個、llm kernel 壞 tools 退 2、example 守 portable、webchat 自產 W/webchat/token），llm kernel outbox.json 讀不懂不起；另把 usage ledger 每個被拒輸入限 4096 bytes；還開著：分頁腳本要帶 token、N4、abstract socket、setsid 子行程、aospath .pyc、timer 輸出上限、webchat 內部 3、mail decl .exec、preset 說明欄。

# audit-tails-1220

依據：窗口派工（進度 audit-tails、llm-kernel-tails）；他 12-20 傍晚選項框全選推薦。opus 帶隊；example 那件給 sonnet，其餘時間緊（20:15 前交）自己做。

## 做了

| 項 | 改了什麼 | 前例／依據 |
|---|---|---|
| json_get、json_ls、index_view 大小上限 | `tool/lib/aostool/jsondoc.py` 的 `open_plain`：檔超過 1 MiB 退 1（FileBad），叫人用 `read_file`；tooldef 說明、`tool/docs/01-tools.md` 跟著改 | 1 MiB：mail 只讀 1 MiB 內的一般檔（`spec/agent/mail/main/main.md:37`、`mailspool.MAIL_MAX`），帳本、事件檔也是 1 MiB |
| eca 回合與 compact 排隊 | `lib/agent/compact/agentcompact.py`：先前已要求 pause（`ctl pause -t` 退 3）也照樣等到真的停在兩步之間；規範 `spec/agent/compact/main.md` 補一句 | 規範本來就說 compact 先 pause、等到停；稽核 01-agent-core M3、01-eca MED-1 |
| llm kernel 壞 tools 退 2 | `lib/llm/kernel/llmkpart.py`：`tools` 不是物件的清單就 2，同直接的 llm（`oaicli.py`） | 他的裁決 |
| example 守 portable | `proto9/example/` 四個原始碼夾：`.exec`、工具、mail_notify hook 改成照 `src/fsm-text` 的小程式，meta 加 mapping，llm 行寫 `$AOS_HOME/`，fsm 的 system.md 改成抄本；`install/docs/04` 那格跟著改 | `spec/proc/portable/main.md`「Links into the install」 |
| webchat token | `lib/webchat/wcconf.py` 的 `own_token`：沒給 `token_file` 時 W 第一次起在 `W/webchat/token` 做 0600、32 個 16 進位字，之後沿用；空的或讀不了就不起。`wcpage` 比對改用 `compare_digest`，沒 token 一律拒 | 檔名照 `W/webchat/port`（同夾、W 自己寫）；長度照 base/req 指標檔的 token |
| llm kernel outbox.json 讀不懂 | `llmktell.read`：在、讀不懂就 `prochook.Unreadable`，part 不起、點名那檔、不動它；`agentextllm` 不再把它說成 hooks.json；規範 `spec/llm/kernel/impl/notify.md` 補一句 | updatable：讀不懂就不起、點名、不動檔 |

| usage ledger 總量上限 | eca-steps-hook 裁到 4096 bytes 的那段（`shorten`、`dumps`）搬進 `ecastepsmask.fit`，`ecallmusage` 也用：被拒呼叫的每個 tool_input 至多 4096 bytes 的 JSON；hook 的行為不變；規範 `spec/agent/eca/ledger.md` 補一句 | steps 紀錄本來就是 4096（audit-fix-sec 說「沒搬」） |

測試：新 harness `audit-tails`（`proto9/test/base/audit-tails.sh`，已登記）：壞 tools、太深的 stdin、outbox.json、1 MiB、token、compact 等 pause。`webchat-http` 的假 W 補 token。

## 查過、已經好了

- `llmkpart.py` 的 RecursionError：`json.loads` 那裡已經接住（退 2），harness 也驗了。
- compact 頭兩次跑卡住（一直沒回；其中一次沒先 pause，走的是同 HEAD 的路），之後七次都過；原因沒找到，像舊有的偶發卡住。

## 沒做

- **分頁腳本要帶 token**（他要做或派）：aos-comp-wsl 的 `maigpt-page/` 要讀 `W/webchat/token` 放進 `X-Aos-Bridge`；換版後沒帶的分頁一律 403。
- **webchat 內部仍記 3**：出口已換 7；內部的 3 也存在 `sessions.json` 的紀錄裡，改了是改持久格式，不值得。
- **mail decl 仍查 .exec**：`spec/agent/mail/decl*` 被 decl-agent-1220 認領著。
- **preset 說明欄**：進度寫等 decl-v2 落地。
- 時間不夠、沒動：N4、abstract socket、ns-run 被 SIGKILL 的 setsid 子行程、aospath 自己的 .pyc、timer 目標輸出上限（要改共用的 `run_capture`）。
