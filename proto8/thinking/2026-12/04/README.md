# proto8 討論紀錄：2026-12-04

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [aos底下與元表-1204](aos底下與元表-1204.md) | 早（公司）：使用者想法八段原話：物件分兩種（純 aos 的成員直接在物件上，如 `xxx/yyy/procs_ctl`；普通資料夾在 `.aos/` 放偏移量，類比 C++ vtable）；物件＝Lua table、`.aos`＝元表、`.aos/.meta`＝Lua 元表行為；循址→樹→基礎操作→介面→宣稱與信任；aos＝akatosh 操作系統，主要概念 aos proc（ctl／state）與 aos kernel（namespace）；agent 介面＝pseudo code 暴露給 aoslua 的介面；read/write/exec↔get/set/call。**裁定**：`.aos/decl` 當 meta 宣告檔；查找先 `X/.aos/<介面>`、再物件、最後 `.meta/index`；純 aos 物件擺 `.aos/agent` 允許不要求；`ctl`／`state` 歸 aos proc；舊「`decl/xxx` 在＝有」丟棄；過去的東西會整個重寫 |
| [物件與元表架構-1204](物件與元表架構-1204.md) | fable 擬（【擬】為主）：七層（循址、樹與物件、基礎操作、介面｜aos proc、aos kernel、agent）；兩種物件只差成員放哪，連結就是文字偏移表；查找 ①～④；`decl` 骨架（實現哪些介面、成員簽章、支援哪些操作）；第 6 段補充：三個操作是語意、11-26 八個是細分，`.meta` 八項歸類 |
| [物件與元表待定-1204](物件與元表待定-1204.md) | 大題 5、小【擬】11；題 1～3 已裁照推薦、題 4 前半已裁（舊 decl 丟棄）；開著：題 5（三個 vs 八個並存，推薦兩邊都留）、題 4 後半、小【擬】 |
| [對照1203-1204](對照1203-1204.md) | 今天的架構改到 12-03 規劃與 18 題的哪幾處：12 題不動、2 題只動寫法、第 2、3、6、8 題被碰到（已由第 7 段裁掉）；第 6 段只碰 11-26「基本操作就這八個」 |
| [外面怎麼做-1204](外面怎麼做-1204.md) | fable 調查：Plan 9／Linux proc、9P、cgroup v2、OCI、systemd、MCP、A2A、宣告檔（.h、.d.ts、LuaLS、OpenAPI、WIT）、Lua 元表／vtable／QueryInterface／Go interface；read/write/exec 正好對 `__index`／`__newindex`／`__call`。寫時不知今天裁定 |
| [三介面方向-1204](三介面方向-1204.md) | fable 擬 proc、kernel、agent 各 2～3 個方向與推薦（純 aos 物件 `X/.aos/kernel -> ..`；kernel `decl/ns` Plan 9 式可重放；agent 補 meta 宣告檔）；它的「Lua 式查找」已被題 1 甲定掉；開著：namespace 升必須？宣告檔寫法 |
