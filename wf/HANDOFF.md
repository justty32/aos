# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-06 下午（家機，main-alt，Fable 5.2）——使用者改寫 v0.1（12:43 版）、定了 `.aosm`／`.aosme`／`tool/`，基礎實作四刀做完前三刀

**狀態**：使用者在家機終端機前，說「你整理收拾一下，我要compact。然後換新的賬號繼續。」（換帳號是他自己要換）。今天的 commit 都在本地沒推（約 36 個領先 origin），照常 23:00 一起推。活樹（`~/aos-home`、`proto8/`）沒起、沒碰。

**沒有子 agent 在跑。** 第 2 刀（線 `base-check-1206`）已在 compact 前交件：`0be0ca76e`（`iface-check` 235 行、`iface-ls` 152 行、`iface_lib.py` 140 行；iface-check 198 項、iface-ls 30 項、py 106、schema-check 33、iface-dir 77、iface-modules 51、try-1205 81，都是它回報的，頂層沒重跑）。

**session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-06 下午（家機，main-alt，Fable 5.2）——使用者改寫 v0.1（12:43 版）、定了 `.aosm`／`.aosme`／`tool/`，基礎實作四刀做完前三刀

**狀態**：使用者在家機終端機前，說「你整理收拾一下，我要compact。然後換新的賬號繼續。」（換帳號是他自己要換）。今天的 commit 都在本地沒推（約 36 個領先 origin），照常 23:00 一起推。活樹（`~/aos-home`、`proto8/`）沒起、沒碰。

**還在跑／可能被打斷的線**：`base-check-1206`（opus，基礎實作第 2 刀）。寫這條時工作樹有它**還沒交**的東西：改了 `proto9/py/iface-check`、`tests/iface-check.sh`、`tests/iface-check.out.txt`，新增 `proto9/py/iface-ls`、`iface_lib.py`、`tests/iface-ls.sh`、`tests/iface-ls.out.txt`。compact／換帳號後**先看** `git log --oneline -5` 與 `git status --short`：有它的 commit 就是做完了；沒有、工作樹還停在半路，就重派一條線接手（任務書照下面「第 2 刀」），它佔著的檔用 `wf/tools/commit-request release --line base-check-1206 --all` 放掉。不要自己動那些檔。

**session 內授權**：早上的照舊（照 v0.1 重想、舊的可打掉重來；「你說的那些都是實作上的抉擇，總之只要符合我這套規範就好」＝實作層的【擬】不拿去問他）。下午新增：「頂層規範幫我派人去清」；「我說的這些原話，有空幫我補進user-advice那個檔案，我之後整理」（＝可以往 `proto9/user-advice/20261206-aos核心規範.md` **檔尾分隔線下面**逐字附他的原話，本文不動、檔仍不交）；兩次「可以派fable去思考」；「都按照推薦。A.description。D.如果資料夾內有.aosme，那就代表他必須有.aosm，其餘一些特殊的設定就放.aosm中。E.我們這套是用來徹底替代proto8的，所以可以用AOS_HOME。開始做吧」。全派 opus（規劃 fable、一句話小修 sonnet），只動 `proto9/`（例外：根目錄 `spec/README.md` 第 1 條已清，他沒反對）。push 只有 23:00 那次。

**設計與原話**：全在 [照v0.1重想-1206](../proto8/thinking/2026-12/06/照v0.1重想-1206.md)（每一輪都有逐字原話與裁定）；fable 兩輪報告 [第一輪](../proto8/thinking/2026-12/06/基礎實作怎麼做-fable報告-1206.md)、[第二輪](../proto8/thinking/2026-12/06/基礎實作怎麼做-fable報告2-1206.md)。最高依據是他親手寫的 `proto9/user-advice/20261206-aos核心規範.md`（12:43 重寫過；[spec/iface.md](../proto9/spec/iface.md) §1、§1.1 已逐字收）。

已定：
- 入口（當介面用，規則 4）：`A/.aos/.iface` → `A/.aos/.exec` → `A/.iface` → `A/.exec`；第一個找到的不是可執行檔＝這條失敗（回 2），不退去規則 5。被執行時：`A/.aos/.exec` → `A/.exec`（「A/.exec也認吧，但就只有A/.exec」）。
- 讀的順序：`.aosm` → `.aos`（必須是資料夾）→ `.aos/.meta`。`.aosm` 不算佈局要求（「.aosm不算要求」）。
- `.aosm` 第一版＝一夾一份 JSON 物件，程式只解析、列出，不改變判斷；介紹的鍵叫 `description`。介面夾裡有 `.aosme`＝target 那層必須有 `.aosm`；其餘特殊設定以後放 `.aosm`（格式未定，**不要替他設計**）。
- 純文字葉子只是描述（給 AI 或人讀）；實作讀法【擬】＝有沒有執行權限說了算，要跑規則 2 明講 `--with=程式`。
- 工具住 `$AOS_HOME/tool/`；proto9 自己的 home 是 `proto9/home/`（`tool` 連到 `../py`）。頂層讀法：活樹照舊不寫，他沒說現在就換。
- AI 把範例完善成介面＝原地改，先 commit 他的原樣；第一遍拿方式 2、跑起來的 agent 那個夾，`state` 葉子順便用方式 1。
- 頂層規範那五題（根目錄 spec 第 2 條順序、proto9 spec 第 11 條基本操作八個、第 13 條 `K/.aos/kernel`、第 15 條 `K/.aos/kernel/decl/cmd`、名字與說明）：「不能說錯...我之後v0.2會將其考慮納入，晚點吧，現在先放着」——不追問、不動。

**下午做完的**：`.aosm` 讀法 `2c1afece2`、`d43cff567`；清 `proto9/spec/README.md` `17bff7340`、根目錄 `spec/README.md` 第 1 條 `729f71305`；跟上 12:43 版 `1a63cb7cf`（iface-check 149 項、py 106 項）；示範組修成 77 項 `3d5ed81ca`、`94c1b436f`；**基礎實作第 1 刀** 工具路徑改 `tool/`＋`proto9/home/` `a9788f2e7`；**第 3 刀** 夾具執行器 `proto9/py/iface-test`（40 項）`db8b2877d`。測試數字都是各線回報的，頂層沒重跑。

**基礎實作還沒完的**：
- 第 2 刀已交（見上）。它擬的讀法與「可能跟原話對不上」的六點，已口頭報給使用者的只有一部分，新 session 可視需要再提：忘了 `chmod +x` 的檢查腳本會悄悄變成描述（只有 `iface-ls` 看得出）；`.aosme` 只在比佈局的那層有效；「target 要有 `.exec`／`.iface`」仍寫不出來；樹裡放腳本對應 target 的資料夾會判種類不合。
- **下一步先做**——補字：`iface-test` 要寫進 `proto9/py/README.md`（加一節）與 `proto9/spec/iface.md` §6 末尾；現成句子在線 `base-fixture-1206` 的回報裡（大意：`iface-test [--one-sided] [--show] [--run=no] [--wait=秒] [--with=程式] 介面A 夾具`；夾具＝只放 `ok/`、`bad/`、`why/` 的資料夾或造出這三夾的可執行腳本；每案例 PASS／FAIL／ERROR；判不了算 ERROR 不算反例通過；結束碼 0／1／2；測試 `tests/iface-test.sh` 40 項、示範夾具 `tests/iface-test-demo/`）。派 sonnet 補。
- **第 4 刀**（還沒派）：方式 2 走第一遍＋作業說明（要寫死「範例裡不用 `chmod +x` 表達要求」「範例裡別放叫 `.exec`／`.iface` 的描述檔」）。頂層跟他說過：先由線照一個真的 agent 夾擬一份範例與描述給他看，他改過再交給 AI 完善；他想自己從頭造會說。

**還開著、等他**：
- 試玩教學頁（`proto9/docs/pages/try-1205/try.html`）線上與桌面那兩份還是舊的，要不要重傳沒裁。
- decl 殘跡沒清：`spec/concept.md` 第 42、44 行；aos-daemon 程式還在擺 `.aos/decl/…`（`proto9/cpp/aos-daemon/src/daemon.cpp:1295`、`entry.cpp:533`）。
- `proto9/README.md` 第 21 行附近與幾份舊實驗 README 還用「spec 第一節」當 decl 改名的出處（內容過時、連結沒壞）。
- 承前：試玩組 try-1205 等他玩完回饋；新 fsm agent 要不要取代 `proto9/py/agent`；`ctl_split` 的 O_APPEND 測試偶爾失敗；家機 `~/.aos/scratch` 26 GB（清之前再確認）；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
