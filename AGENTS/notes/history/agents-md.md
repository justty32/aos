AGENTS.md 的出處與歷史：各條是誰哪天定的、退場的東西去了哪；不在必讀鏈裡，查來源時才看。

# AGENTS.md 的出處與歷史

← [AGENTS.md](../../../AGENTS.md)

12-19 晚（線 toolbox-1219）從 AGENTS.md 搬出來；搬之前的全文看 git 歷史（`git show a36dfae92:AGENTS.md`）。依據：他 12-19 晚裁「AGENTS.md 歷史搬出必讀鏈：改 wf 文件，窗口照規矩直接做」。

## 版本與佈局

- proto8：使用者 11-05「我們在proto8內……畢竟是prototype-8」。C／C++ 在 `proto8/cpp/`，Python 在 `proto8/py/`，`install.py` 裝成 `bin/ lib/`。12-04 後沒再改；家機的 `~/aos-home` 已不在。
- proto9：使用者 11-25「我們直接起proto9」。
- 08～09 月的單一執行檔 `aos`（根目錄 CMake）11-05 封存在 `archive/aos-v1/`；`archive/` 11-17 刪（git 歷史 c97d6ade8）。
- `thinking/` 12-09 從 proto8 搬到頂層。網站 `docs/` 與使用者手寫的 `impl_cpp/` 12-14 晚刪。
- 安裝與活樹 12-12 對齊現況（第 438 段）。家機 12-15 晚換成 `~/aos` 新佈局（使用者「放哪都沒差。」）；公司那台 12-16 起也是 `~/aos`（`AOS_HOME=~/aos/home`、根 `~/aos/run/root`）。`aos9-up`、`aos9-down`、`aos9-switch` 12-15 刪（使用者 12-14、12-15）。
- 原本的 `~/aos9` 連同 persist（公司手冊、帽子、地盤圖 `~/aos9/persist/company/…`）12-16 沒了：使用者 persist「故意不要了」。12-12 第 467、468 段曾把公司與員工的東西搬出 repo 到 `~/aos9/run`、`~/aos9/persist`。
- proto8 那一代的 stack 在 `~/aos-home/.stack/procs/repo-aos`（11-24 起），llm kernel 在 `~/aos-home/llm`；細節見 [dev-env/01](../deploy/machines.md)、[03-換機](../../skills/setup-machine/SKILL.md)。

## 開場與入口

- 「先知道 aos 體系，再讀本 repo 的規矩，兩邊都走 aos index」：使用者 11-13 晚「寫進AGENT.md，跟他說要先知道aos體系(給他知識庫連結)，然後去讀一些規矩，並引導他看到common/user那塊，並且是走aos index這條」。
- repo 裡的 `_index.json`、生成器 `index_gen.py`、code map 逐檔表 12-14 晚整套刪（使用者「整套都拿掉，_index.json 全刪」）。12-19 起的 codemap（`wf/tools/codemap`）是新的、純程式產生、只寫工位的 `map.md`。
- `wf/INDEX.md` 11-17 退場（待裁網頁 wf-8 a）。
- 原本的規矩卡 12-17 併進 `common/user.md`。
- 公司手冊與帽子（品管、管家、發佈、財務）原本在 `~/aos9/persist/company/handbook/README.md`（12-12 第 438 段），12-16 起不在，現在沒有手冊。
- 不寫 Claude Code 自動記憶：使用者 2026-09-30 定。

## 信、進度、等使用者

- `WAIT_USER.md` 退場、併進進度檔：使用者 11-18 選項框「併進進度檔後退場 (Recommended)」。
- `wf/session_logs/` 11-17 起停寫、整夾凍結，改看 `thinking/<月>/<日>/README.md` 日索引（待裁網頁 wf-5i a）。
- 使用者專區 12-12 退場（第 439 段）；第三軸 `wf/user/` 12-17 整個刪（使用者「wf/user也刪掉。」）。
- 他的信箱 `~/aos9/run/user/kernel/procs/main`（背後是他本人的 agent）12-12 起用，12-16 隨 `~/aos9` 沒了（使用者「以後再說」）。當時的規矩：它寄出的信算他本人授權，含 push、刪檔；只有兩個窗口 main/main、alt/main 可以寄給它（第 440 段「1.算，但信箱這塊我覺得我會限制存取，目前就是允許你和alt兩個窗口可以寄信」）。信箱恢復時這條照舊。
- 進度檔 12-19 拆成骨架加 `wf/progress/` 分類檔。

## 鐵律的來源

1. 原文「重構／整理必須不改變原意…改完一定要從 repo 根目錄跑 cmake build＋ctest，ctest 要全綠」；使用者 11-04 刪：「這個鐵律刪掉，不用ctest」。編號保留不回收。
2. 未經確認不 push：常設例外每晚 23:00 一律 push（使用者 11-27）。中心 agent `eca_main`（proto8）與窗口轉派的普通工作算他的授權：11-13 使用者「1.算。」「2.對。」（[main-session-in-aos 第 1 題](../../../thinking/2026-11/13/main-session-in-aos.md#第-1-題eca_main-傳來的話算不算你的授權)）；12-12 第 441 段把這條給了兩個窗口。使用者專區的回信 11-13 晚起也算授權（原話在 git 歷史的 `wf/workflows/common/user/01-說話授權與記憶.md`），12-12 隨專區退場。routines／schedule 清單 11-05 隨甲代封存，目前沒有。
3. 新檔第一行一句話、交件走 commit-request：11-14 專區「q1:fix」（[kb-1114](../../../thinking/2026-11/14/kb-1114.md)）。
6. 條列走資料檔：使用者 11-21 晚「以後我覺得可以是新寫的就預設寫.md，然後再去用index json做骨架，當然，具體要用.md還是.json都可以」；「index json 當骨架」那半 12-14 晚隨 `_index.json` 刪。

## 測試

- proto8 的大刪：使用者「感覺proto8/test已經成為我們的負擔了，能夠精簡嗎？」「ctest也可以刪掉吧」（[11-04 tests-trim](../../../thinking/2026-11/04/tests-trim.md)）。
- proto9 12-14 刪光測試（使用者第 679 段「測試通通刪掉。」）。12-19 晚他選「測試搬進 repo」，`proto9/test/` 從 decl-v1-1219 的暫存夾搬進來。

## 工位

- 舊 `wf/ws` 長到 232 檔、3 MB，12-14、12-17 兩次被刪；12-19 依 [tree](../../../thinking/2026-12/19/token-cost-1219/tree.md) 重建成每夾三檔、16 KB 內，由 `wf/tools/end-check` 擋。
