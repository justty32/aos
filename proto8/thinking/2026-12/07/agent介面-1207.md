# agent 介面（12-07 早上，公司；compact 之後）

← [2026-12-07](README.md)｜前一份：[呼叫格式-1207](呼叫格式-1207.md)（呼叫格式 v0.0.8 與 kernel／proc 規範；第 7 段是開場前補的設計原則）｜12-04 的材料：[agent介面pseudo-1204](../04/agent介面pseudo-1204.md)、[agent介面簽章-1204](../04/agent介面簽章-1204.md)、[agent介面規劃-1204](../04/agent介面規劃-1204.md)

使用者 12-07 compact 後「我們直接來討論agent介面」。**這份記原話與當場定的**；AI 擬的稿標明是 AI 擬的。

## 定了的

### agent 規範 v0.1.0（AI 擬；使用者「你寫的這塊我覺得OK，剩下一些細微之處實作的時候自然就能補足」）

```
aos agent規範v0.1.0（依呼叫格式v0.0.8，領域爲agent；本身是一個aos proc，有 ctl stop、state、src）：
    1.say：交一句話給它。話走stdin；人用的時候也可以直接寫在argv後面
      （X agent say 幫我看一下log，剩下的argv用空白接回一句話）。
      收下就回、不等做完；返回碼0表示收下，stdout最後一行爲這句話的id。
    2.ask：同say，但等到有回答；stdout爲回答。
    3.listen <id>：拿say那句話的回答，還沒有就等。（可選）
    啓動：kernel exec <S>，S爲agent的定義（原始碼）。
```

- **say／ask／listen 放在 agent 子領域**（第 2 段）：`X agent say …`、`X/agent/say …`、往 `X/agent/.sock` 寫 `say …`，照呼叫格式第 4 條都一樣；跟 kernel 規範同一個寫法。
- **範圍：甲**——v0.1.0 只管對話（say／ask／listen）；`llm`、`prompts`、`tools` 留到 v0.1.1 再疊上去，像 kernel 一版疊一版。

## 原話（逐字，按講的順序）

### 第 1 段

（eca-aos 把第 7 段補進 user-advice 後，擺了上面那版 agent v0.1.0，問第一題「v0.1.0 管到多大」：甲〔推薦〕只管對話，`llm`／`prompts`／`tools` 留到 v0.1.1；乙一開始就把三個參數做成子領域。另提 12-04 還開著兩題：插話時 ask 拿回誰的回答、執行 agent 的資料夾是什麼意思〔大半被呼叫格式答掉〕。他回：）

> 甲。你寫的這塊我覺得OK，剩下一些細微之處實作的時候自然就能補足。記下來吧。然後咱們繼續

### 第 2 段

（eca-aos 正在把第 1 段記下來時，他補：）

> 啊對，這是agent子領域的東西
