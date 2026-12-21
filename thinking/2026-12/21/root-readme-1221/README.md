根 README 改寫成門面（新人卡點 K2）：照他 12-14 的話改用英文，先說 aos 是什麼，再列三樣組成（概念、界面與規範、一套基礎實作），接著是安裝與起動、repo 地圖、授權；開發史搬到 wf/readme-history.md。

# root-readme-1221：根 README 改成門面

← [12-21](../README.md)｜卡點出處 [newcomer-r4-1221](../newcomer-r4-1221/README.md)（第 1 站、K2）

依據：他 12-21「根目錄直接開始改。」（alt 轉派）；線 root-readme-1221。

## 他的話（形狀照這些定）

- 12-14 第 698 段：路人「並先閱讀README.md……然後知道這個aos體系的理念，還有組成(概念,界面與規範,一套基礎實作)，發現這更像是一個讓你DIY自己的agent框架的工具包，于是我照着README.md中接下來所說的去安裝。」
- 12-14 第 699～704 段：README 接著講安裝到哪、設 `AOS_HOME`、`aos-boot` 起第一個 kernel、`kernel exec` 起 eca-claude、`agent ask` 問它。
- 12-14 晚回路人走查第 5 題（門面語言）：「5.只寫英文，然後可以仿照常見的那種，添加不同語言的連結。」出處 [路人試用aos-1214](../../14/路人試用aos-1214/README.md)。
- 新人站表第 1 站的過關條件：三句裡講得出「概念、界面與規範、一套基礎實作」。

派工單寫「語言照現在（繁中），慣例另有規定就照慣例」。他 12-14 對門面 README 的話是只寫英文，所以改用英文。
其他語言的連結還沒加，因為這次只能多開一個檔，那個名額給了開發史。

## 新的結構

1. What it is：資料夾就是程式，用 Unix 路徑找到，用法只有讀、寫、執行三種。這是讓你自己組 agent 框架的工具包：照同一套界面做的零件可以互換，規範沒寫的就是允許。也說了裝好會得到什麼。
2. Three parts：Concepts、Interfaces and specs、A base implementation 三條，各自連到 `spec/concept.md`、`proto9/spec/`、handbook、`proto9/lib`、`tool`、`src`、`install`。
3. Install and start：一段 sh，內容是 install、export、`aos-boot`、`kernel exec` eca-claude、`ask`、`aos-shutdown`。下面註明出廠的 llm 是假的、eca-claude 要先裝 Claude Code，手上只有 OpenAI 相容端點的話連到 docs/02。
4. 後面依序是 Repo map（只列現在還在的夾）、License（事實不變）、History（兩三句，連到 `wf/readme-history.md`）。

`wf/readme-history.md` 收的是舊 README 裡的開發史，原句搬過去，只改了相對連結：proto9 現況、proto8 的建置與安裝、aos-v1 封存（c97d6ade8）、舊佈局表、舊文件表、授權。

## 怎麼做的、怎麼驗

- sol3 寫（sol7 留給 small-fix-2）。用 goal set 加上 say 交代任務；opus 逐行審過 diff，退回一次改了四處：自由那句改照原話的意思（規範沒寫的就是允許）；handbook 註明是寫給 agent 的；「從 repo 根」改成「在 clone 裡」；`--cwd` 原本指向 repo，改成 `~/aos/work`，免得新人的 Claude Code 被 `CLAUDE.md` 帶進我們內部的開場規矩。sol3 沒有動別的檔。
- 兩檔的相對連結全部逐一檢查，都找得到。`wf/tools/end-check` 也跑過。
- 大小：README 約 3.2 KB，開發史約 3.4 KB。

## 還沒做的

- 其他語言的連結，例如另做一份 `README.zh-TW.md`，要另開一次。
- 開發史放在 `wf/`；之後拆成 aos、aos-private 兩個 repo 時，它跟著 `wf/` 走，門面的那條連結要改。
- 這版 README 還沒讓新人走過第 1 站驗證。
