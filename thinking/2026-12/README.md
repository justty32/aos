# proto8 討論紀錄：2026-12

← [thinking](../README.md)

規矩見 [thinking/README](../README.md)。這個月的每天一份，一列一句：定了什麼、還有什麼未決。

| 日期 | 份數 | 一句話 |
|---|---|---|
| [2026-12-01](01/README.md) | 5 | 不要 inst 格式？（shebang 就好、aos-exec 只剩設變數），三個走法，未定；晚：全都選配、沒配漏給 Linux，三層（概念／規範／實作），放棄 inst 格式；晚：v1 規範草稿（核心 K1～K3＋參考 R0～R8，全【擬】） |
| [2026-12-02](02/README.md) | 2 | 早（公司）：用一個物件三種方式（寫入、執行、讀取並做事情）；個體底下分給你看的、給你用的（工具／投遞目標）；讀法與候選條文【擬】，沒寫進 spec；fsm agent 寫檔實測（一封信約 145 個檔案動作、閒著每拍 0 寫入）與常駐化三條路，未定 |
| [2026-12-03](03/README.md) | 4 | 早（公司）：使用者一晚上的想法（自身、周遭＝namespace、動態靜態、認知三分 decl／odecl／現實、鴨子型別、自由與要進主架構就得有介面），只記原話；午：fable 擬五層介面（agent、kernel、aos proc、元介面、介面的介面，全【擬】）、對過 11-25 草稿後修訂，待定 18 題；五頁 artifact |
| [2026-12-04](04/README.md) | 18 | 早（公司）：使用者想法五段只記原話（物件分純 aos／普通資料夾＋`.aos` 偏移量、`.aos`＝元表、循址→樹→基礎操作→介面、aos proc 與 aos kernel、agent 介面＝pseudo code 暴露給 aoslua）；裁定 `.aos/decl` 當 meta 宣告檔；fable 架構＋調查（外面怎麼做、三介面方向），裁定查找順序與 ctl／state 歸 aos proc；腦力激盪頁 Fdju6cypoXPkJM5srhHGaY；第 9～11 段（原始碼樹與 proc 樹、call＝類似 fork）與 fable 重想 kernel、proc 介面（大題 4 未裁）；裁定 kernel 與 proc 題 1 甲、題 2 甲、題 4 乙（必須只有 exec），fable 瘦身成第一版（起與 kill）；fable 規劃 agent 介面（pseudo code→簽章→規劃，大題 3 未裁）；午：使用者第 18～20 段（直接 call 不在資料夾留連結，選乙；學 Claude Code 資訊留在 aos 那邊依 cwd 找、資料夾裡可以像 ./.claude 留一些）；原型 agent-first-1204、實驗 kernel-kill-1204（三個規格問題的選項，未裁）；ops 報的 resume 空 result bug 修了（core 3dd6edaf2、範本 1456e74ec，等 install.py）；晚（家機）：fable 重新設計介面的寫法（保留字只剩 `.aos`、照查找順序只看在不在、`.aif`、名字不固定的另立介面、decl 就是物件自己寫的介面樹）；使用者第 30、31 段——12-03 的 schema 由樹取代、叫回「介面」（定）；普通資料夾的表不用帶編號的全名，表名由介面自己在 `.aos` 裡說；家機重看公司當天交的（四個原型重跑、重現的洞、跟原話對不上的、請公司做的八條），修了原型三個小毛病、resume 修法的洞、install.py 換 C++ 執行檔的做法 |
| [2026-12-05](05/README.md) | 4 | 早（家機）：使用者開始講「介面該用什麼方式表示」規範（第 1～4 段原話）；fable 擬末端檔案第一行＝檔案的 `.aos`；裁定第一行用 JSON、先 x 後 r；fable 第一行報告；續第 5～13 段：`.aif` 退休、`.aos/name`、`.aos` 名字照抄 JSON Schema、`.schema.json` 寫介面、要有 meta-schema；fable 兩份 JSON Schema 報告 |
| [2026-12-07](07/README.md) | 23 | 早（公司）：接著談 kernel 規範 v0.0.8，使用者講出統一的呼叫格式（根基＋argv＋stdin，自己執行或交給對方執行），細節一律「預設最簡單、要別的自己支援」，sock 帶點；擬了 v0.0.8 與疊上去的 kernel／proc 規範草稿、Argon 潤色，等使用者自己整理；草稿寫進 proto9/user-advice/20261207-aos呼叫格式.md 等他整理；12 題與 quad-1206 先放著，下一個談 agent 介面；compact 後開始談 agent 介面：v0.1.0 只管對話（say／ask／listen），llm／prompts／tools 留 v0.1.1；agent 介面 v0.1.0～v0.1.3（原始碼／執行中的本體兩份；history、llm、tools 一版一個）與 tooldef 介面 v0.1.0 定了，寫進 user-advice 草稿 |
| [2026-12-08](08/README.md) | 10 | 早（公司 WSL）：主線重整提案【擬】——照第 193～202 段定的版號做法（語意化版號、具名擴充、tag、規範用 git 管、每系列一檔只放現在的全文）擬規則七條、盤點 UA 76 版、建議只把 agent 執行中的本體拆出四個擴充；未決兩題（哪些拉成擴充、新全文要不要逐條標誰說的）；原型第十一輪的洞 100～114（agent-1207 照 spec-1208 底層改）；原型第十二輪的洞 115～133（timer、mail、用量、compact）；原型第十三輪的洞 134～152（llm kernel、使用者專區）；晚（家機）：閒聊 proto9 接手後的日常（找對象路徑太長、要照 agent 上下級直接尋址的掛載、專案樹建在限制資源與 namespace 的 kernel 上），只記原話 |
| [2026-12-09](09/README.md) | 11 | 早（公司 WSL）：proto9 接手 proto8 的計劃【擬】——準備就緒 13 項、11 步、aos mcp 照抄 proto8 的 aos-mcp；四題等使用者裁；跑到一半多長出一個領域：他定長領域幾種做法都可以、正規是自己夾裡新增程式；淺切法等他選；MaiGPT 網頁聊天最小版做法【擬】（Tampermonkey＋本機橋＋上限 1 的 llm kernel），五題等他；找法改deep實測；原型第十五輪洞 178～181；proto9 整夾整理盤點：留 10、進 archive 25、三題等使用者；proto9 整夾整理做完：901 檔搬進 proto9/archive/，留下的三支測試數字不變；規範夾 tidy 做完：每檔只留最後結果，spec 838 KB→463 KB；aoscall 介面做成原型、條文草稿等他看；審核 kernel 關卡的討論【純討論無決定】（擋在上一層前；拿掉一秒規則後像普通 kernel 卡著等判；隊伍或信兩種接法），四題使用者未答 |
