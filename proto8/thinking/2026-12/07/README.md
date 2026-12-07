# proto8 討論紀錄：2026-12-07

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [呼叫格式-1207](呼叫格式-1207.md) | 早（公司）：使用者接著談 kernel 規範 v0.0.8，原話第 1～7 段。**他講的方向**：`.aosm` 保持至高、只當入口指路，`kernel/meta` 留著但現在不需要；統一的呼叫格式＝根基＋argv（子領域、子指令、參數與修正）＋stdin→stdout/err，自己執行或交給對方執行（第一行寫 argv），根基可以先提供子領域。**裁定**：返回碼只說「原則上0就是一切正常」；stderr、空白參數、env、cwd、`.in` 結束一律自己處理；sock 帶點；參數與修正以 argparse 為準。第 7 段補設計原則（函數參數弄成 json 當 stdin、頂層可當 argv；argv 顧人體工學），「隨意說說」。 |
| [規範草稿-v008-1207](規範草稿-v008-1207.md) | 早（公司）：照原話擬的草稿——呼叫格式 v0.0.8 八條，kernel v0.1.0～0.1.2、proc v0.1.0 疊在上面重寫；Argon 潤色（只改措辭）並指出八處歧義；列了跟使用者手寫原稿不一樣的七處（procs 位置、add 回 id、ls 一行一個、state 直接讀…）。**是草稿**，定稿由使用者自己整理進 user-advice。 |
| [agent介面-1207](agent介面-1207.md) | 早（公司，compact 後）：開始談 agent 介面。**定了**：agent 規範 v0.1.0（AI 擬、使用者說 OK）＝本身是 aos proc，加 say（話走 stdin 或接在 argv 後面，收下就回、印 id）、ask（等到回答）、listen <id>（可選），起＝kernel exec S；範圍選甲——llm／prompts／tools 留到 v0.1.1。**未決**：插話或同時說話時 ask 拿回誰的回答。 |
