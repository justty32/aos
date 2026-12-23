attention 擴充的程式：在使用者前面排一條隊（收一筆、照標準退或記、算花多少、排順序、一批一批給、把答案送回去），與使用者打的 `me`。

# lib/agent/attention

← [lib](../../README.md)｜規範：[spec/agent/attention](../../../spec/agent/attention/readme.md)（實作在 [impl.md](../../../spec/agent/attention/impl.md)）｜計畫：[user-attention-1217](../../../../thinking/2026-12/17/user-attention-1217/README.md)｜執事那一側在 [butler/](../butler/README.md)

attention 是 X 這一級的擴充（`aos req X ext add attention`），跑在 agent 自己的行程裡：`agent.py` 的 `PLUGGED` 多一個 `attention_plug`。不問模型；同樣的輸入每次結果一樣。

## 入口

| 入口 | 誰叫 | 做什麼 |
|---|---|---|
| `me` | 使用者（裝好是 `$AOS_HOME/bin/aos-me`） | `me ls`、`answer`、`drop`、`later`、`afk`、`back`（`bak`）、`mail send`、`leave`（使用者設定了何時會關機離開：`me leave HH:MM`、`me leave clear`、不給字是看；交給執事的 `leave_set`；執事是 `X/attention/conf.json` 的 `"butler"`，寫成 null 就是沒有執事、`me leave` 說一句退 1，沒寫就是 `X/kernel/procs/butler`）；其他字交給 `agent` |
| `meweb` | 使用者節點的 `kernel exec` | 只在 `127.0.0.1` 提供網頁與 HTTP API；`/api/` 都要帶 `X-Aos-Me: <鑰匙>`（`W/meweb/token`，0600，第一次起時做、之後沿用）；`meweb status` 看帶鑰匙的網址，瀏覽器開過一次就記住，`meweb actions` 切換能否從網頁操作 |
| `meweb_page.py` | `meweb` 載入 | 網頁的 HTML、JavaScript 與 CSS |
| `mail_to_user` | 帶著 attention 時掛在 `new_mail` 上的通知 hook（sh） | 把事件交回 `X attention forward mail` |
| `talk_to_user` | 同上，掛在 `parked` 上 | 把事件交回 `X attention forward talk` |

兩支 hook 是 `ext add attention` 時掛、`ext rm` 時拿的，不寫在原始碼夾。

## 模組

- `attention_plug.py`：插件。`AttentionMixin`（`ext add`／`rm` 的效果、`X/attention/.sock`、`h_attention`）與 `PLUG`。
- `attention_core.py`：`Attention`（一條隊：鎖、分派各呼叫、每 15 秒掃一次的執行緒）。
- `attention_help.py`：各呼叫的說明列（`HELP`）。
- `attention_host.py`：`Host`，attention 要用到 agent 的那幾樣（從信箱寄信、看一封信不算讀、標成讀過、停著等的一輪、回那一輪）。隊伍本身不認得 `agent.Agent`。
- `attention_calls.py`：問的一方的呼叫：`ask`、`notify`、`check`、`record`、`listen`、`rm`、`get`、`ls`、`status`、`limit`、`readings`。
- `attention_user.py`：使用者這一側：`next`、`answer`、`drop`、`later`、過期，與把答案送回去的那封信。
- `attention_fwd.py`：照舊路來的：信、當面問的一輪、執事的條子（靠 `re` 對）、抄一份給執事、時間到了怎麼辦。
- `attention_item.py`：一筆的格式、退的規則、算花多少、算貴的 note。
- `attention_lang.py`：一欄算不算中文、有沒有簡體字（查 `hans-only.txt`）。
- `attention_queue.py`：順序、一批、各讀數怎麼量、通常多久回。
- `attention_limit.py`：上限表（照標準實作 limit 的格式）的讀、判、那一行 `over limit`。
- `attention_std.py`：標準的讀法（出廠那份加節點自己的，一鍵一鍵蓋）。
- `attention_store.py`：`X/attention/` 裡的檔：各筆、`state.json`、帳、清舊的。
- `attention_show.py`：把一批排成給使用者讀的樣子，字全部取自標準。
- `lib/llm/humandesk.py`：當面問的回與丟，跟 `hu` 共用。
- `lib/llm/userstate.py`（不在這夾）：`X/user-state.json` 的讀寫；`hu afk|back|bak` 與 `me` 都叫它。

## 設定檔、做法、怎麼試

見 [docs/notes.md](docs/notes.md)：`standard.json`、`standard.zh-hant.json`、`limits.json`、`hans-only.txt` 各是什麼；這夾自己的做法（hook 不讀信箱、一把鎖、一變動就寫檔、執事在哪、改到 agent 本體的幾行）；暫存樹怎麼試。
