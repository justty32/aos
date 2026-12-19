# proto8 討論紀錄：2026-12-19

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [think-1219](think-1219/README.md) | fable、astra 各自想 12-18 沒裁的 .decl 與 portable／updatable 大小介面：都只攤選項（fable 八題、astra 四題）；argon 兩輪回空白沒留下；沒裁 |
| [agy-slash-1219](agy-slash-1219.md) | agy 的 slash 指令：ACP 上能用 /usage、/compact、/goal；/status 沒有、/clear 在 ACP 上不清；/compact 的摘要不在回覆裡、在 brain/<sid>/…/transcript.jsonl 的 CHECKPOINT；自動 compact 只能用環境變數 AGY_CLI_AUTO_COMPACT_OVERRIDE 設；aos 壓 agy 的三個選項，沒裁 |
| [tg-line-1219](tg-line-1219.md) | Telegram 專線做了：平常接管家、/connect 直接接一隻 agent、/over 回管家，管家改成 fsm 並拿到 shell；晚上改成使用者節點底下的 proc tg，整套搬進 ~/repo/aos-private/tg（aos 刪掉），活樹已換、他手機試過 OK、舊狀態夾已刪；其餘題還沒問 |
| [eca-kernel-1219](eca-kernel-1219/plan.md) | eca-kernel 初版規劃（fable）與細節；他傍晚裁兩題（cpu/mem 先只量、閒著的畫面先不自動收）並點頭開工。第 1～7 步當晚做完交了（kernel 本體、aos-eca-run、eca 這邊、規範、手冊、安裝；暫存樹驗過、獨立審過），連同插話做法 A；都還沒裝，第 8 步上活樹等他說。進度看 eca-kernel、eca-interject |
| [decl-v1-1219](decl-v1-1219/README.md) | .decl 第一版施工：fable-3 搬法前五步做完交了（.iface 退場、include 與操作鍵、頭三份介面檔、--check 當連結器、timer 當第一份完整介面），暫存樹驗過、還沒裝；timer 要守的規範只少 6%，賺的是簽名只剩一份；第 6～8 步等他點頭 |
| [token-cost-1219](token-cost-1219/README.md) | 為什麼任務耗 token：貴在 agent 跑太長、fable 帶隊等人、opus 寫碼，不在程式；不建議重寫，前四條建議估一天少四成；附建樹（常駐有工位、藍圖臨時起）與固化工具草案；他裁：fable 規劃完離場、先只做工作台檔、spec-zh 英文為正、大檔動到才拆；固化先做 scratch、codemap、end-check、測試進 repo（當晚做完，1f36051b2），共用小工具排明天 |
| [spec-zh-1219](spec-zh-1219.md) | spec-zh 改成英文為正、haiku 產中文：只改英文，中文用 wf/tools/spec-zh 產、記在 .gen；10 頁抽驗新翻意思錯 0，收 8 頁、2 頁留手寫；haiku 一頁約 $0.004；他先選換 sonnet，後改「上 fsm sol」：工具預設直接叫 sol、提示加白話，名詞表先不管；常駐 fsm spec-translator（sol、無工具、ns 關住、128M）起在活樹，gen --via 用它 |
| [eca-interject-test-1219](eca-interject-test-1219.md) | eca 中途插話 haiku 實測：claude -p stream-json 寫入的話在下一個工具邊界併進同一輪；帶 uuid、不帶 priority；now 會丟掉前一輪回答 |
| [layers-1219](layers-1219/README.md) | 他晚上口述的 aos 三層（檔案系統當語言、proc／kernel 層層疊、aos 的 gcc／gdb）整理，請 fable、astra 去想 |
