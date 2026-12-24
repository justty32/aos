hr10-llm-peer-1224：港口可以不讓對面知道某些 agent（也不替它們送信），llm kernel 可以不重起就重讀模型名單；第 10 列其他幾條今天沒人撞到，照任務書只記不做；測試寫好、還沒跑。

# hr10-llm-peer-1224

← [12-24](../README.md)｜從 [hardrules-1224](../hardrules-1224/README.md) 施工計畫第 10 列（A16、B12、B17）來

## 他的話

「乙 十條照順序全做」；「四條線現在派，測試交給 Duet」；「以後都不要寫死，就用預設」。任務書：只做今天真有人被卡到的。

## 做成什麼

- **港口：`include`、`exclude`**（寫在港口的 `peer/conf.json`）。以前港口把樹上每一隻有信箱的 agent 都公布給對面，沒得挑。列在 `exclude` 的那一隻和它底下全部：不上清單、對面寄來的信退回、它寄過去的信也不送（在這邊就回失敗信，說是哪個檔擋的）。
- 同一個 hub 上每台機器只有一份清單、大家都讀得到，所以**同一個 hub 的港口合起來算**：一個港口拿掉，其他共用那個 hub 的港口也拿掉。
- 別的港口的 `conf.json` 壞了、看不出它拿掉誰：`sync` 停下、退 2、說哪個檔，不公布也不送。`status` 多一行 `agents shown: <n> of <m>`。
- **`llm reload`**：以前很多 agent 共用的一條線，換一個模型就要拿掉 llm 再裝回來，排隊的全斷。現在重讀 `conf.json` 的模型、preset、金鑰檔，一通都不斷；已經進來的照進來時的名單送。有一項讀不進就整份不換，說原因、退 1。

細節：[spec/other/peer/main.md](../../../../proto9/spec/other/peer/main.md)「Agents left out」、[tool/peer/docs/01](../../../../proto9/tool/peer/docs/01-setup.md)、[spec/llm/kernel/impl/reload.md](../../../../proto9/spec/llm/kernel/impl/reload.md)。

## 現有的東西有什麼不同

- 沒寫那兩個鍵、不打 `llm reload`：行為照舊，只有 `status` 與 `llm help` 各多一行；金鑰檔或變數不在時，log 不再印出它的名字，只說是哪個模型。
- 舊的安裝看不懂那兩個鍵，**不會說**，照樣全部公布：要換版之後才算數。
- 已經公布過的名字留在 hub 的 git 歷史裡，拿不掉。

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
| 拿掉算在整個 hub | 同 hub 的港口合起來算 | 替那個港口另開一個 hub | 港口的 `peer/conf.json` |
| 拿掉的 agent 也寄不出去 | 兩個方向都不送（回信本來就回不來） | 不列進 `exclude` | 同上 |
| 港口自己的 agent | 拿不掉（失敗信要有地方收回信） | 還不能設 | `spec/other/peer/main.md` |
| 名單裡的 `limit` | 不跟著重讀，只說一聲（上限他還在想） | 重起才換 | `llm reload` 的輸出 |
| 會讓上限表壞掉的名單 | 不換（表裡點名的模型不見了，整條線會全擋） | 先改 `limits.json` | 同上 |

## 用讀的查過

每個改到的函式都看過誰在叫；兩份冷審（沒看過施工的人）各走一遍程式與測試。語法檢查過。**什麼都沒跑過。**

冷審抓到、已修（修完的那幾處只有我自己再讀過）：

- 港口自己的 agent 被拿掉後，別人沒辦法回它的信；兩個港口之間的報告會悄悄不見。現在合起來算的港口都拿不掉自己。
- 對面港口寄的報告遇到拿掉的 agent、或別的港口設定檔壞了，原本只寫 log；現在跟港口的 agent 說一次。
- 退信會把這台的檔案路徑帶到第三台機器；現在只告訴這台的寄件人。
- `llm reload` 被擋下時，名單新點名的金鑰變數還留在環境裡；現在一樣拿掉。金鑰填錯欄位時，原因不再把那個字印出來（起動時的 log 也是）。

## For Duet

`proto9/test/run <home> --only peer-served llm-reload`（兩支都是新的），再跑整套。

| Test | What it must show | A failure most likely means |
|---|---|---|
| `peer-served` | `exclude`/`include` change the published list; a second port on the same hub counts, one on another hub does not; a broken conf of a neighbour port stops with the lock free; letters in and out of a left-out agent come back as failure letters | `letters-in` / `letters-out`: the test's hand-made letter or plain-folder mailbox is not what `mailput` / `mailspool` take (test, not program). `list` checks: `peerserve.py` |
| `llm-reload` | A new model answers after `llm reload`; a running and a waiting call whose model was removed are still answered, with the key they came in with; a bad list changes nothing; no key in any output | Queue checks: timing of the held model. Removed-model checks: `llmkpart.call` keeping its records. Key checks: `llmksend.redact` |

Most at risk from this change: `peer-link`, `peer-setup-kernel`, `fit` (peer status, llm kernel), `llm-from`, `llm-limit-calls`, `llm-stat`, `hook-robust`, `audit-misc` (p-llm, p-imagegen). `llm-*` failing together: `llmkconf.load` was split in two.
Real port worth one try on a scratch tree: two ports on one local bare hub, `exclude` on one, `sync` both, look at `tree/<machine>.json`.
