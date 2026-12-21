# proto8 討論紀錄：2026-12-21

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [newcomer-r3-1221](newcomer-r3-1221/README.md) | 新人測試第三輪（釘 1ff934c05、全程 haiku）：K11 修好，兩隻全新 eca 照 ask 自己加 kernel 領域、在底下起 human，沒要人同意；剩 human 的固定句仍被當成沒回答。 |
| [ext-register-1221](ext-register-1221/README.md) | ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；4a 交成 ae91ff102；第 2 批（呼叫與 help 照 PLUG）、第 3 批（一輪、停、存、clear）、第 5 批（mail_gate 與 compact 照 PLUG）交了；4b 交了（ext 開關照 PLUG）；第 6 批（文件跟上 PLUG、Agent.DOMS，impl/main.md 補 plug 一句）也交了，sol2、sol3 寫，整條線做完。 |
| [sys-trim-1221](sys-trim-1221/README.md) | 系統提示減字：system.md 239→199 words、eca-claude-system.md 106→100，合計 299（04 的上限 200／100／300），意思一條不少，1ff934c05 那句（照請求或信加 kernel 領域、在底下起 agent 是平常的工作、不用誰同意）原意保留。 |
| [webchat-pageerr-1221](webchat-pageerr-1221/README.md) | webchat-pageerr-1221：MaiGPT 跳「請求出錯，請稍後重試。」卻被報成「too long?」——頁面腳本改成看得到頁面提示（寄 comp-wsl 0.3.13）；W 不再把頁面拒收的訊息記成已送出；gap 改從上一件做完起算、MaiGPT 設 5 秒（他裁）。 |
| [decl-wave2-1221](decl-wave2-1221/README.md) | 線 decl-wave2-1221 做 decl-all 第 2 波（各規範夾的 test/ 檢查）：計畫經 Argon 審、採納後分十二條子線施工；第 3 波只出計畫，等他決定做不做。 |
| [agent-clear-1221](agent-clear-1221/README.md) | agent-clear-1221：他 12-21 要 `agent clear`、`history rm --all`、範圍寫法（含負數）寫進說明、`agent listen` 不給 id；走正規流程（蒐集、fable 設計、Argon 審、施工）。 |
| [wca-sandbox-1221](wca-sandbox-1221/README.md) | wca-sandbox-1221：wca（test、新的 test-2）關進 ns 沙盒的三段做法：第一段（只有工具）暫存樹 13 條驗過、不用換版；第二段改 repo 檔走「複本進、檢查過出」；第三段 shell 在箱子裡再關一層（f518db5a7）、hook 改 python3 -I（06ae3fa7d），要換版；活樹指令交 alt。 |
| [audit-tails2-1221](audit-tails2-1221/README.md) | audit-tails2-1221：收 audit-tails 的小尾巴——timer 輸出上限、aospath 自己的 .pyc、ns-run 被 SIGKILL 時的 setsid 子行程、hide 改名失效（N4）、mail decl 不再把 .exec 當投遞都做了（等換版）；abstract socket 照規範不動，要不要再擋待他裁。 |
| [aosargs-1221](aosargs-1221/README.md) | 工具箱第 4 項收尾：真的在重寫 aosargs 的只有 oaicli 與 decl-check；aosargs.UsageError 加 why，oaicli 改用 aosargs.AP（輸出逐字不變，這段跟 image-gen-1221 的 oaicli 一起交）；decl-check 改了每次多 40～80 ms 載入，放回；其餘照留，理由逐檔記下。 |
| [blueprint-gaps-1221](blueprint-gaps-1221/README.md) | blueprint-gaps-1221：藍圖補上拆除（`aos-blueprint destroy`）、任務參數（`--var name=value`）、接線（信、目標、鐘）與測試；走正統規劃流程（sonnet 收、opus 匯總、fable 設計與審兩輪、Argon 審、opus 採納表）；sonnet 與 sol4 施工。 |
| [human-ack-1221](human-ack-1221/README.md) | human 的固定句改成明說「已收到，不是回答，這次呼叫已結束」；用新人第三輪的原問法重跑，eca 沒再等信，也沒自行切模式。 |
| [image-gen-1221](image-gen-1221/README.md) | image-gen-1221：補 llm-iface-3 缺的生圖兩步——llm 那側 `openai-image-gen`（Responses＋生圖工具）、agent 那側收圖與 `src/fsm-image-gen`；規範不動，假端點測大部分，真端點只畫幾張。 |
| [qwen4-eval-1221](qwen4-eval-1221/README.md) | qwen4-eval-1221：測公司區網 qwen4（llm-local）能做到哪、先調它當 fsm agent 的 system／tools／compact；做到一半他叫停（「那就先停下來，以同事的為主」），已測的寫在這，能力測與 sol 比較沒做。 |
| [preset-about-1221](preset-about-1221/README.md) | llm kernel 的 preset 多一句說明：conf.json 的 preset 可寫 "about"，llm presets 與 L/llm/presets 印成第四欄（沒寫就空著）；規範、decl、手冊、help 一起跟上。 |
| [compact-fix-1221](compact-fix-1221/README.md) | compact-fix-1221：他 12-21 說「派，照正規流程修 compact」；修 compact 的六件（總時限、自己叫自己卡死、compact 中 ctl resume 破獨佔、呼叫端逾時不是取消、wca 強制 compact 警告分三種、status 說到哪一段）＋ cut 改線性。 |
| [decl-loosen-1221](decl-loosen-1221/README.md) | 線 decl-loosen-1221：放寬 decl——刪 `aos decl --check`（指令、規範頁、手冊、help 列，不再裝 bin/aos-decl-check、bin/aos-inst），檢查器搬進 proto9/test/decl/checker/ 當內部工具；require 可帶 `"optional": true`，必要的全過就算符合，選用的不過只列出。 |
| [quotes-catchup-1221](quotes-catchup-1221/README.md) | 原話補錄：12-17～12-21 散在 thinking 裡、還沒進原話檔的深聊搬進 aos-原話，第 729～750 段（港口、流水線上的員工、12-18 晚 .decl 與 C .h、終極用途、為何 unix＋plan9、12-19 對 fable／astra 的回應、12-20 decl／信任／視角／招牌與框架、資源框架、12-21 decl 重點是說明）；決策與指令沒搬。 |
| [small-fix-1221](small-fix-1221/README.md) | 五件小修：工具輸出不再吃掉檔尾換行、image-gen 留下的文件、attention 兩處跟規範不合、ext 清單四鍵的散文、進度 toolbox 收掉。 |
| [resource-framework-1221](resource-framework-1221/README.md) | resource-framework-1221：kernel 管資源的通用框架（cost 介面、stat 介面、stat 怎麼 add／sub），sol 收料、fable／astra／argon 一起設計、審過，停在給他裁。 |
| [newcomer-r4-1221](newcomer-r4-1221/README.md) | 新人測試第四輪（釘 `0085c16a2`、全程 haiku）：第 1 站半過，其餘站都過，題丙認出 human 的固定句是自動確認；新卡點 5 條（K18～K22）。 |
| [status-pictures-1221](status-pictures-1221/README.md) | status-pictures-1221：點子 5 第 3 步——agent 真的生圖、看圖、修圖，量出生圖能做到哪，寫進手冊 pictures.md 一段；結論是文字仍為預設，生圖只當給人看的那一張。 |
| [root-readme-1221](root-readme-1221/README.md) | 根 README 改寫成門面（新人卡點 K2）：照他 12-14 的話改用英文，先說 aos 是什麼，再列三樣組成（概念、界面與規範、一套基礎實作），接著是安裝與起動、repo 地圖、授權；開發史搬到 wf/readme-history.md。 |
| [readme-zh-check-1221](readme-zh-check-1221/README.md) | 根 README 加繁中版 README.zh-TW.md，兩檔頂端加語言連結；新人第 1 站今天沒跑，留到明天。 |
| [small-fix-2-1221](small-fix-2-1221/README.md) | 新人第四輪卡點 K18～K21 修掉（K22 系統提示沒空間、留在手冊），llm 呼叫拒收沒有 "text" 的 history 訊息，spec-zh 的預設路徑兩台都能用。 |
| [decl-shell-1221](decl-shell-1221/README.md) | 線 decl-shell-1221：decl 改成預設 bash——一份 decl 可以是字串、陣列或物件；物件的 use／use-way／envs 都可不寫（預設 /usr/bin/bash、shell、不加），use-way 另收 stdin（原 inst 法）。 |
| [user-md-trim-1221](user-md-trim-1221/README.md) | 線 user-md-trim-1221：user.md 從 10272 精簡到 8055 位元組，sol 那條改成已移除；細節搬到 aos-teams/08。 |
| [sol-stale-1221](sol-stale-1221/README.md) | 線 sol-stale-1221：把 wf 與 AGENTS.md 裡還當成「現在要用 sol」的句子標成歷史或改成 opus 帶 sonnet，並修 AGENTS.md 的 spec-zh 說明與 HANDOFF 第 3 行的失效連結。 |
| [decl-exec-1221](decl-exec-1221/README.md) | 線 decl-exec-1221：decl 的位置可以放可執行檔——`Y/decl`（或 `Y/.decl`）是可執行檔就是一條必要的檢查；是資料夾就整棵往下走，`*.json` 照舊是 decl 檔、其他可執行檔各是一條檢查；`test/` 不變；要重裝才進活樹。 |
| [chores-move-1221](chores-move-1221/README.md) | chores-move-1221：chores 從 aos-private 的 chores-home、chores-wsl 起，帶三個鐘與 timer_failed hook，換版不用再貼；活樹由窗口換。 |
