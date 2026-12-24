hr10-llm-peer-1224：港口只公布登記在它設定檔 `expose` 裡的 agent，不再檢索整棵樹，llm kernel 可以不重起就重讀模型名單；第 10 列其他幾條今天沒人撞到，照任務書只記不做；測試寫好、還沒跑。

# hr10-llm-peer-1224

← [12-24](../README.md)｜從 [hardrules-1224](../hardrules-1224/README.md) 施工計畫第 10 列（A16、B12、B17）來

## 他的話

「乙 十條照順序全做」；「四條線現在派，測試交給 Duet」；「以後都不要寫死，就用預設」。任務書：只做今天真有人被卡到的。

港口的做法他當天改掉（先做的 `include`／`exclude` 已拿掉）：「港口把每個有信箱的agent都公布給對面？……應該要是想要的才去註冊給港口，港口那邊就很簡單，一個設定檔，裡面放著這台要暴露的各信箱地址。」

## 做成什麼

- **港口：`expose`**（在港口的 `peer/conf.json`）：一串 agent 的根，寫了誰，對面才看得到誰；沒寫或空的就一隻都不給。沒登記的，兩個方向的信都回失敗信。整棵樹的檢索（`agents_of`）刪了，沒有別的地方要用它。
- 登記就是改那個檔，或 `aos exec <港口>/peer expose add|rm <agent 的根>`、`expose ls`（只改那一個鍵）。登記了但沒有 agent 或信箱的：不公布，`sync` 說是哪個，其他照走。
- **同一個 hub 的港口**（這裡是 `duet` 與 `manjaro`）：hub 每台機器只有一份清單，所以公布的是兩邊登記的合起來；信各送各的，只送自己登記的。
- **`llm reload`**：以前很多 agent 共用的一條線，換一個模型就要拿掉 llm 再裝回來，排隊的全斷。現在重讀 `conf.json` 的模型、preset、金鑰檔，一通都不斷；已經進來的照進來時的名單送。有一項讀不進就整份不換，說原因、退 1。

細節：[spec/other/peer/main.md](../../../../proto9/spec/other/peer/main.md)「Agents shown」、[tool/peer/docs/01](../../../../proto9/tool/peer/docs/01-setup.md)、[spec/llm/kernel/impl/reload.md](../../../../proto9/spec/llm/kernel/impl/reload.md)。

## 現有的東西有什麼不同

- **港口換版後一隻都不給**，要登記才有（見下一段）。`status` 多一行 `exposed:`。
- 不打 `llm reload`：行為照舊，`llm help` 多一行；金鑰檔或變數不在時，log 不再印出它的名字，只說是哪個模型。
- 已經公布過的名字留在 hub 的 git 歷史裡，拿不掉。

## For the window at the swap

換版後，三個活港口的 `conf.json` 都沒有 `expose`，**第一次 `sync` 就把清單清到只剩港口自己**，信兩個方向都退。要不斷信，在換版後、下一次 `sync` 前（定時器半小時一次）先寫好；先寫進去也行，舊版不看這個鍵。

到今天為止三個港口公布的是同一份 41 個位址；名單不放進 repo（這個 repo 是公開的），窗口有一份在本機，換版前拿給他挑。

`a/b` 寫進 `expose` 是 `<根>/kernel/procs/a/kernel/procs/b`。

## 沒做（留著寫死，誰會撞到）

- **B12 後半**，重跑 `peer-setup` 會把港口 agent 的模型與提示蓋回我們的：今天沒有港口改過那一行，沒東西可蓋。撞到的是換了港口模型、之後又重跑的人；重跑後再 `agent llm set` 一次。
- **A16 前半**，webchat 自取的功能名起不來：今天的設定只用內建的名字。撞到的是要加「傳檔」這類自己功能的人。
- **A16 後半**，`--top-p`／`--top-k` 給我們自己的 `openai-text` 一定失敗：今天沒有名單這樣登記，也沒有 agent 用這兩個旗標。畫圖那個模型沒寫 `flags`，會說收這兩個、其實不收；名單裡寫 `"flags"` 就對了。
- **B17 L1、L2**，只會一種登入標頭、不理 `HTTPS_PROXY`：今天的上游都用得了。撞到的是直接接 Azure 之類或只能走代理出去的人；前面擺 litellm。
- **B17 L3、L4**，只送得出認得的參數、經 llm kernel 只有五個旗標：今天只用 `--effort`。撞到的是要 JSON 格式輸出、又走共用線的 agent；寫進名單的 `"llm"` 那行。
- **B17 L11、L12**，webchat 的 hook 看不到內文、等的人走了答案就沒了：今天沒有掛 hook，那隻也停著。撞到的是要掃機密的人、要問很久的腳本；後者把 `-t` 給大。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、改 |
|---|---|---|---|
| 同 hub 的港口 | 清單合起來，信只送自己登記的 | 替那個港口另開一個 hub | `spec/other/peer/main.md` |
| 別的港口設定檔壞了 | 清單先不動，跟港口的 agent 說一次；信照送 | 修好那個檔 | 同上 |
| 一項指誰 | 只有那一隻，不含底下 | 一隻一行 | 港口的 `peer/conf.json` |
| 港口自己的 agent | 一定在（失敗信要有地方收回信） | 還不能設 | `spec/other/peer/main.md` |
| 名單裡的 `limit` | 不跟著重讀，只說一聲（上限他還在想） | 重起才換 | `llm reload` 的輸出 |
| 會讓上限表壞掉的名單 | 不換（表裡點名的模型不見了，整條線會全擋） | 先改 `limits.json` | 同上 |

## 用讀的查過

每個改到的函式都看過誰在叫；兩份冷審（沒看過施工的人）各走一遍程式與測試。語法檢查過。**什麼都沒跑過。**

冷審抓到、已修（修完的那幾處只有我自己再讀過）：

- 港口：`root` 經過連結時，港口自己的 agent 會上不了清單；港口自己寫的信送不出去時只寫 log，現在也跟港口的 agent 說一次；設定檔壞掉的港口，它的 agent 先不算在一定給的裡面。
- `llm reload` 被擋下時，名單新點名的金鑰變數還留在環境裡；現在一樣拿掉。金鑰填錯欄位時，原因不再把那個字印出來（起動時的 log 也是）。

## For Duet

`proto9/test/run <home> --only peer-served peer-setup-kernel llm-reload`（`peer-setup-kernel` 加了 `expose` 的檢查，另兩支是新的），再跑整套。

| Test | What it must show | A failure most likely means |
|---|---|---|
| `peer-served` | Only listed agents are published, no tree walk; a listed one that is not there is skipped; two ports on one hub publish both lists; a broken conf of another port leaves the list alone; letters in and out of an agent not shown come back as failure letters; `expose add/ls/rm` | `letters-in` / `letters-out`: the test's hand-made letter or plain-folder mailbox is not what `mailput` / `mailspool` take (test, not program). The rest: `peerexpose.py` |
| `llm-reload` | A new model answers after `llm reload`; a running and a waiting call whose model was removed are still answered, with the key they came in with; a bad list changes nothing; no key in any output | Queue checks: timing of the held model. Removed-model checks: `llmkpart.call` keeping its records. Key checks: `llmksend.redact` |

Most at risk from this change: `peer-link`, `peer-setup-kernel`, `fit` (peer status, llm kernel), `llm-from`, `llm-limit-calls`, `llm-stat`, `hook-robust`, `audit-misc` (p-llm, p-imagegen). `llm-*` failing together: `llmkconf.load` was split in two.
Real port worth one try on a scratch tree: two ports on one local bare hub, `expose add` one agent on each, `sync` both, look at `tree/<machine>.json`.
