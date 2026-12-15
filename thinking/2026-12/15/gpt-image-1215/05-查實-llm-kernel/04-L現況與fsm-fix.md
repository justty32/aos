這份是 05 查實的第5、6點：出廠 `src/llm` 與起一隻 L 的步驟、金鑰從哪來、順手看到的毛病；fsm-fix 的修正在 L 那條路上有沒有生效；以及實測怎麼重現。

← [05 入口](../05-查實-llm-kernel.md)

## 5. L 的現況

- **出廠**（`proto9/install/install:116-126`）：`src/llm/.exec → ../../lib/agent-1207/llm-kernel`，`src/llm/llm/conf.json` 只登記一個模型 `fake`（`llm: ["../../../lib/agent-1207/fake-llm"]`、`flags: []`、`media: ["image"]`），`presets: []`，沒有金鑰。註解說「put your own models and key files in a copy of this folder outside AOS_HOME」。公司活樹 `~/aos9/home/src/llm/llm/conf.json` 的形狀同出廠（只看鍵名：一個模型、零個 preset）；root 底下沒有 L。
- home 規範沒有專講 `src/llm` 的條文（第4、9條只說 `src/` 放原始碼夾；第13條金鑰與每台設定不放 `$AOS_HOME`）。
- **起一隻 L 的步驟（實測）**：
  1. 在 `$AOS_HOME` 外建夾 S：`S/.exec` 連到 `$AOS_HOME/lib/agent-1207/llm-kernel`（或 `bin/llm-kernel`）；
  2. 寫 `S/llm/conf.json`（形狀見 [01](01-寫法與模型名一處.md)）；
  3. `aos req <根> kernel exec --name <L 名> --cwd <夾> S`。
  起在樹的哪裡沒有規範或慣例條文；proto8 那代是 `~/aos-home/llm`。實測放在 root 的 `kernel/procs/L1`。
- **金鑰從哪來**（第6～10條；`llmkconf.py:68-93`）：模型的 `key_file`（0600、不在 L 的根底下，否則那個模型不登記）或 `key_env`（L 自己的 env，讀完拿掉）；接另一支 llm 時用 `key_to_env`（預設 `LLM_API_KEY`）傳給它。**走本機 LiteLLM proxy 不用金鑰**（litellm 不送 Authorization；`openai` 模型沒給金鑰就不帶 header）。
- **順手看到的（只記）**：
  - L 打 URL 的那條，連線逾時跟答覆逾時是同一個 `timeout`（預設 300 秒，`llmkbase.py:8`、`llmksend.py:67`）：fsm-try 毛病 7（錯的埠等很久）在 L 這條會等到 300 秒。沒實測。
  - conf 的模型沒寫 `flags` 時預設五個旗標都收（`llmkconf.py:62`），但 `litellm` 不認 `--top-p`、`--top-k`（`llm/litellm:111-119`）：接 litellm 的模型若沒限 flags，帶這兩個會在 litellm 回 2、L 轉成 1。讀碼推的。
  - conf 只在起時讀（`llm-kernel:241-242`），改了要 `kernel kill`＋`start`。
  - ns 起的 L2，它的根底下也被建了 `agent/mail/…`（kernel 的 mail_guard 對每隻 ns 的 proc 都做），L 不是 agent。只記。
  - 沒加 `--log` 起的 L 沒有 `L/log`，conf 裡哪個模型或 preset 沒登記進去要從 stderr 看；這次沒用 `--log`，沒看到 log 行。

## 6. fsm-fix 在 L 那條路有沒有生效

fsm-fix 改的地方（`09675ef5e`、`7c137f670`）：

| 修正 | 寫在哪 | L 自己打 URL（`llmksend.ask_openai`） | L 接 litellm |
|---|---|---|---|
| HTTP 200 的錯誤物件 | `llm/litellm:175-179` | **沒有**：落到「not a chat completions reply」（`llmksend.py:97-102`），fsm-try 毛病 3 原樣 | 有（litellm 的字原樣轉回、前 20 行） |
| 連線 10 秒上限 | `llm/litellm:11,26-43` | **沒有**（`http.client` 的 timeout＝模型的 timeout） | 有 |
| 一次列出所有壞圖的則與 `history rm` 順序 | `oailib.MediaError.every`（共用）＋`llm/litellm:142-149`（印字） | **只報第一則**（`llmksend.py:54` 用 `e.n`、`e.why`；實測 a4） | 有（實測 a5 的字） |
| 帶圖失敗時說是哪幾則、代理冷卻約 5 秒 | `llm/litellm:46-55` `media_note` | **沒有** | 有 |
| 收圖時讀檔頭擋壞圖 | `agentmedia.py`（agent 那側） | 有（在 agent 收下時就擋，跟哪條路無關） | 有 |
| compact_auto、timerproc | agent 那側 | 跟 L 無關 | 跟 L 無關 |

截斷（fsm-try 毛病 4）：`oailib.from_reply` 兩條路都不看 `finish_reason`，一樣。

## 實測怎麼重現

暫存區 `~/.aos/scratch/llmk-check-1215/`：`src/`（HEAD archive）、`home/`（從它裝）、`e.sh`（清掉 `AOS*`、設 `AOS_HOME`、PATH 去掉 `/aos9/`）、`L1src/`（無 ns）、`L2src/`（ns：`ro home`）、`L3src/`（ns：加一隻 agent 的 media）、`asrc/`（照 fsm-try 抄 eca-claude、`agent/llm` 指 L1 的 `text`）、`t-img.sh <agent> <L> <preset>`、`req.json`（fake 測 ns 用）、`img/a.png`。
模型呼叫 5 次：a1 純文字 1、a2 1、a3 1、a6 2；其餘都在送出前被擋（0 次）。最後 `aos-shutdown` 停樹，`pgrep -af llmk-check-1215` 無殘留。

## 沒查完

- `aos req` 的根能不能寫相對路徑、從哪算。
- 各擺法會進 `$AOS_HOME` 的確切檔數。
- L 打 URL 那條在錯的埠上實際等多久、proxy 回 HTTP 200 錯誤物件時 L 的實際字（只讀碼）。
