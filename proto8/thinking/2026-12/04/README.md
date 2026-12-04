# proto8 討論紀錄：2026-12-04

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [aos底下與元表-1204](aos底下與元表-1204.md) | 早（公司）：使用者想法十一段原話：物件分兩種（純 aos 的成員直接在物件上，如 `xxx/yyy/procs_ctl`；普通資料夾在 `.aos/` 放偏移量，類比 C++ vtable）；物件＝Lua table、`.aos`＝元表、`.aos/.meta`＝Lua 元表行為；循址→樹→基礎操作→介面→宣稱與信任；aos＝akatosh 操作系統，主要概念 aos proc（ctl／state）與 aos kernel（namespace）；agent 介面＝pseudo code 暴露給 aoslua 的介面；read/write/exec↔get/set/call；第 9～11 段：原始碼是一棵 aoslua 樹、運行期的 proc 也是一棵；aoslua 的 call＝類似 fork，用自己頭上的 kernel、自己所處的環境起另一個 proc（目標是檔案＝exec、資料夾看 `.aos/.meta/call` 或 exec〔使用者打了問號〕、其他隨意）。**裁定**：`.aos/decl` 當 meta 宣告檔；查找先 `X/.aos/<介面>`、再物件、最後 `.meta/index`；純 aos 物件擺 `.aos/agent` 允許不要求；`ctl`／`state` 歸 aos proc；舊「`decl/xxx` 在＝有」丟棄；過去的東西會整個重寫 |
| [物件與元表架構-1204](物件與元表架構-1204.md) | fable 擬（【擬】為主）：七層（循址、樹與物件、基礎操作、介面｜aos proc、aos kernel、agent）；兩種物件只差成員放哪，連結就是文字偏移表；查找 ①～④；`decl` 骨架（實現哪些介面、成員簽章、支援哪些操作）；第 6 段補充：三個操作是語意、11-26 八個是細分，`.meta` 八項歸類 |
| [物件與元表待定-1204](物件與元表待定-1204.md) | 大題 5、小【擬】11；題 1～3 已裁照推薦、題 4 前半已裁（舊 decl 丟棄）；開著：題 5（三個 vs 八個並存，推薦兩邊都留）、題 4 後半、小【擬】 |
| [對照1203-1204](對照1203-1204.md) | 今天的架構改到 12-03 規劃與 18 題的哪幾處：12 題不動、2 題只動寫法、第 2、3、6、8 題被碰到（已由第 7 段裁掉）；第 6 段只碰 11-26「基本操作就這八個」 |
| [外面怎麼做-1204](外面怎麼做-1204.md) | fable 調查：Plan 9／Linux proc、9P、cgroup v2、OCI、systemd、MCP、A2A、宣告檔（.h、.d.ts、LuaLS、OpenAPI、WIT）、Lua 元表／vtable／QueryInterface／Go interface；read/write/exec 正好對 `__index`／`__newindex`／`__call`。寫時不知今天裁定 |
| [三介面方向-1204](三介面方向-1204.md) | fable 擬 proc、kernel、agent 各 2～3 個方向與推薦（純 aos 物件 `X/.aos/kernel -> ..`；kernel `decl/ns` Plan 9 式可重放；agent 補 meta 宣告檔）；它的「Lua 式查找」已被題 1 甲定掉；開著：namespace 升必須？宣告檔寫法 |
| [kernel與proc重想-1204](kernel與proc重想-1204.md) | fable 擬（依第 9～11 段，第 2 版，全【擬】）：起東西＝對那個東西 call，kernel 與環境沿「誰 call 誰」繼承、沒有「指定」這一步；最小的 call 不用 kernel 配合（Linux fork 本來就給）；換 kernel＝call 那個 kernel 的 `exec`；root＝呼叫者在 aos 外面的那次 call；名冊多不多一格看有沒有經 kernel 的成員；有格的 proc 樹分兩半（開格的一方答 `.aos/proc`、`src`、`status`，自己答 `ctl`、`state`）；root→k1→alice 完整例子、成員表、跟 Lua 對照、小試驗結果 |
| [kernel與proc待定-1204](kernel與proc待定-1204.md) | 大題 4、小【擬】27：題 1 甲**定**（直接 call 出來的算呼叫者的一部分，名冊不多一格）、題 2 甲**定**（資料夾被 call 只看 `.aos/.meta/call`）、題 3 延後沒裁（停或繼續、再起、搬走都是後續；第一版只要能起、能 kill）、題 4 **定乙**（kernel 必須的只有 `exec`，其餘全部可選）；`procs_ctl add`＝將具有 aos proc 介面的東西納入管理；使用者：kill 後就直接沒了、不需要 `forget`；開著：小【擬】等照第 12～15 段重整 |
| [kernel與proc第一版-1204](kernel與proc第一版-1204.md) | fable 擬（第 3 版，照第 12～15 段瘦身，【擬】為主）：第一版只有兩個動作——起（call，或 call kernel 的 `exec`）與 kill；kernel 必須只有 `exec`（定），可選 `procs/`、`procs_ctl` 的 `kill` 與 `add`、放進裡面的入口；名冊只有活著的，以 `.aos/proc` 走不走得進去為準，沒有 `forget`、死掉的格、`status`；結束碼只回給起它的那次 call；`add`＝名冊放一個連結，kill 靠 `.aos/proc` 的 PID；proc 介面剩 `.aos/proc`、`ctl`、`state`；第 2 版→第 3 版對照表、小試驗結果 |
| [kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md) | 題 A 甲**定**（名冊只有活著的；kill、自己結束、當掉都當場沒了；沒有 `forget`、名冊不記結束碼與死因；取代 11-26「forget 才消失」、11-25 死因留表）、題 B 甲**定**（被 `add` 就是同意被 kill，服從程度延後）；開著：小【擬】15 條（第 1 條＝直接 call 出來想被管的自己擺夾再 `add`，使用者沒單獨回）；27 條舊小【擬】逐條去向 |
| [agent介面pseudo-1204](agent介面pseudo-1204.md) | fable 擬：使用者過去的 pseudo code 逐字（11-06 `func agent(llm, prompts, tools)`、10-27 `one_round`）；整理成 aoslua 主迴圈（一圈四選一：做工具、收話、問模型、睡），逐行標 get／set／call 與對象；起動、收尾、壓縮、被打斷、工具失敗、模型不回、插話、兩人同時說話怎麼進這段迴圈；小試驗八步 |
| [agent介面簽章-1204](agent介面簽章-1204.md) | fable 擬：從 pseudo code 提取的簽章——對外 12 個（原始碼夾被 call、`say`、`ask`、`listen`、活著的夾被 call、`prompts`、`tools`、`llm`＋從 aos proc 來的 `state`、`ctl`、`.aos/proc`、`.aos/decl`）、依賴 10 個；同一組簽章寫成三種宣告檔（一份 JSON、LuaLS `---@meta` 式、一行一個簽章），格式未定 |
| [agent介面規劃-1204](agent介面規劃-1204.md) | fable 擬：原始碼樹與跑起來的樹同形（`llm`、`prompts`、`tools`）；跟 kernel 只在起那一下相接；第一版對外六樣（入口、`say`、`ask`、`state`、`.aos/proc`、一份宣告檔），停＝kill。開著、都沒裁：題 1 插話與兩人同時說話（推薦照 pseudo code 的順序）、題 2 `prompts` 怎麼露給別人（對上 12-02「預設什麼檔都不寫」）、題 3 call 一個 agent 的夾是什麼意思（推薦原始碼夾＝起一隻、活著的夾＝`ask`）；小【擬】19 |
| [kernel被kill之後-1204](kernel被kill之後-1204.md) | opus 擬（附實測，實驗 proto9/experiments/kernel-kill-1204）：原型發現的三個規格問題的選項，都沒裁。題 ② kill 一個 kernel 底下的怎麼辦：甲跟著死（推薦；圈法 cgroup 生在裡面或 PID namespace，是 kernel 實作的自由）／乙被上層收養（`AOS_SELF` 會斷、撞名、root 沒有上層）／丙不管（活著卻不在名冊）。題 ① 殭屍：規則加一句「而且不是殭屍」（推薦）。題 ③ kernel 死後寫 `procs_ctl` 會卡住：改成 call 的小程式（推薦，會改 11-25「一行一道，寫進去不等」）或維持具名管道＋先看 `.aos/proc`＋上層刪格 |
| [依cwd找-1204](依cwd找-1204.md) | opus 擬（附實測，原型 proto9/experiments/agent-first-1204）：使用者第 19、20 段「相關資訊就留在aos那邊，跑的時候依據cwd」「可以學./.claude，留一些東西」的最小做法與邊緣狀況——同一個 cwd 多隻、cwd 編名三種各有壞法（斜線換 - 會撞、百分比編碼遇中文超過 255、雜湊看不懂）、連結進來的 cwd、子資料夾、kill -9 殘留與 PID 重用、cwd 改名或刪掉；大題 3（只記活著的還是也存硬碟接著跑；`./.aos/` 可以留哪一類；經 kernel 起的要不要也記），都沒裁。頂端 eca-aos 註：照第 23 段 KISS 收成「不另外記帳、掃 `P/.aos/proc/cwd`」【擬】 |
