← [入口](index.md)｜涵蓋：二、聰明度分級（總分）、三、token 消耗速度、四、選人判準（按序看這七項）、五、方案與時間軸、六、context 管理、七、信箱——每個角色一格

## 二、聰明度分級（總分）

使用者定的總分表（S Fable；A Opus〔軟工〕、gpt-sol 系、`gpt-6.1-sol`、`gpt-6-astra`；C gpt-terra、Sonnet；D gpt-luna、Haiku…）在 [grades](grades.md)。**級別是使用者定的**，新增用途欄只加欄、不改級。gpt 系一般工作一律 sol（`gpt-6.1-sol`），astra 只派圖像、創意類（同級但價格約 sol 的 3 倍，原話見 grades）。

## 三、token 消耗速度

Claude 系列消耗與聰明度成正比、GPT 系列整體往下移兩級，所以 **gpt-sol 系（A 級腦、C 級價）是性價比之神、工人層主力**；表在 [grades](grades.md)。

## 四、選人判準（按序看這七項）

1. **任務難度／內容**——決定聰明度下限。
2. **使用者給的 headcount**——外生的上限，**不自己加碼**。
3. **token 消耗速度**——所以工人層大量用便宜模型，貴的留給真的需要的那幾件。
4. **溝通方便與否**——跨體系（GPT ↔ Claude）即使有 inbox 仍有成本，所以**領導層不建議 gpt-sol**。另外（使用者 11-07，長期）**gpt 系不參與軟體設計決策與架構規劃**，只照圖紙寫碼、寫文件、做雜活，見 [aos-teams](../../skills/dispatch/team-card.md)「gpt 系不做設計決策」；本專案寫程式與重要的施工也用 Claude，gpt 只打雜。
5. **管理上限**——**開太多領導不好管**；寧可少開領導、把量壓在工人層。
6. **時程**——用「產出速度 × 繞圈數 × 模型癖好」反推每段派誰、排多久，算法見 [speed](speed.md)。
7. **機器負擔**——codex、claude 這類 CLI agent 都是 nodejs 做的，跑在使用者自己也在用的機器上，**同時開的 CLI 程序數是外生上限**。量往隊員的子 agent 壓、不往程序數壓；頂層稍微監看負載，超門檻才叫各隊收斂。佔 CLI 程序的只有各位子與按件派的 eca、另開的 Claude；公司那台的全機上限與門檻見 [aos-teams/01](../deploy/company-wsl.md)。

## 五、方案與時間軸

隨帳單與錢包變動，替代表與連帶效果拆到 [plans](plans.md)。現況 Claude、GPT 兩套都在用；本專案 12-21 起 opus 帶 sonnet 做事（sol 已移除）。

## 六、context 管理

每層管自己下級的 context——管得好就是清雜訊，直接提升決策品質。五條規則見 [context](context.md)。

## 七、信箱——每個角色一格

角色分層之後通訊也跟著分層：每個 agent 一格，開團隊再配團隊一格（本專案同一棵 aos 樹裡的 agent 用 aos 信箱互寄，Claude 子 agent 用子 agent 通道，樹外才走 AGENTS/inbox）。

- **頂層**平時不掛醒鐘；只有要使用者裁的、失敗的、領導的完成回報、資源／鎖請求該吵醒它。
- **領導**對自己團隊送來的終局回報**全醒**；上呈時重寫標題、帶自己的判斷，不是原文轉貼。
- **工人**沒有醒鐘，**每完成一個工作步驟輪詢一次**，延遲上限就是一個工作步驟。
- **本專案**：回報寄任務書指定的對象；要使用者拍板的題目照 [aos-teams](../../skills/dispatch/team-card.md)「2. 問使用者」。標題怎麼寫見 [aos-teams](../../skills/dispatch/team-card.md)「回報、經驗、意見」。

同一棵 aos 樹裡的新信由 aos 信箱的 hook 通知，見 aos 知識庫 `aos/mailbox.md` 的 `check`。
