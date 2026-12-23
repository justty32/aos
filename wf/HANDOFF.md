# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 12:20（公司，中午）——alt（窗口）

寫的人：公司 alt。回覆繁中、白話、短、先講結論。每一步的細節與各線的代號在 `~/aos/scratch/alt-1223/state.md`，compact 後先讀它（最後一段是現況）。

### 他今天新定的規矩（都已寫進文件）
- **不訂死**：aos 給機制和一個能用的預設，選擇留給用的人；固定的只有格式與承諾。**問他之前先分四類**（`wf/workflows/dispatch/aos-teams/11-問他之前.md`）：能不訂死的不問，自己選、在線的 README 列出選了什麼。他確認「甲 對，就這樣做」。
- **真要問他**：選項框、可勾、描述短而白話、陌生的詞先解釋、每個選項一句後果。每問一題記一筆 `attention record ask`。
- **push 不問他**：duet 要用就推，不然他下班前推一次（user.md、AGENTS.md 已改）。
- 今天不用 sol；opus 帶隊、sonnet 做；fable 只走子 agent；重活走 `~/aos/scratch/alt-1223/heavy`（負載 5 以上會排隊，正常）。
- **我下指令不要在一行裡 `cd`、少用子殼**：那會讓他的畫面跳出權限詢問（bypass 也擋不掉）。用完整路徑、`git -C`。
- opus、sonnet 一律 5.6：兩個帳號 settings.json 的 env 加了別名對應（備份在 `~/aos/scratch/alt-1223/settings-before-56/`；CLI 別名跟上後要拿掉）。

### 活樹現況（公司 WSL，安裝仍是 1b5ec4bac）
- **門牌**：`~/aos/run/root/kernel/srv/{eca-kernel,api-proxy,api-local}` 已放，27 隻的 llm 行都走門牌；真的搬過一次 api-local 再搬回，llm 行改 0 行。
- **alt-backup**（repo-aos 底下）：帳號 `~/.claude-alt`、opus 5.6、可自己起當掉的 alt；試過一封信，休眠中。看門狗還沒接它（等換版）。
- butler、alt/rf-talk 用 `claude-opus-5-6`，translator 用 `claude-sonnet-5-6`。
- Windows：樹在 1b5ec4bac，`eca-opus` 上線（他接上過畫面）；comp-wsl 在做頁面腳本免重貼。
- ops 掛了一隻 `guanyu/forum`；他說不借 astra、argon 給它，用 fable。
- qwen4 的上游（同事的機器）連不上，不是我們的事。

### 今天交完、還沒裝的（origin/main = c88be6e45，之後 8 筆沒推）
看門狗 never 選項、eca 背景工作第一段與第二段前兩步、me／hu 七個修正與合併（`hu` 拿掉）、duet 的補丁與成本的洞、次數上限最多 N 次、aos-srv 與服務自己掛門牌、src 模型 5.6、上限規範改寫成預設、做事規矩第 11 頁。各線雜湊在 state.md。

### 還在跑
- **eca-bg-fix-1223** 第二段最後一步（他裁：背景工作結束後的話記進歷史並發事件）。
- **csv-decider-1223**：可換的判斷程式與假的信任額度，幫手做完，帶隊在審與交件（問他的那段已改中文）。
- **aos-c-1223**：aos-C 的正規規劃（三方），第 2 段做完。他補的話全部原話轉入：選題用 repo-aos 自己的開發（Python 元程式編譯器）、編譯器是從單一 agent 長出來的多 agent 網路、考慮他要 review／錢／時間／code clean／正確率、用文字表現狀況（含編譯出的 aos 樹、樹變回文字、可以是敘述不必是語法）、以介面為重點。
- **duet**：全套測試（4ade9a445 與 c88be6e45）還沒回；信 #585（還沒讀）說成本定義與上限表設計稿寫好、有三題要我定。讀它、照第 11 頁先分類再決定要不要問他。

### 接下來
1. 讀 duet #585 並回。
2. eca-bg-fix、csv-decider 交完 → 新的 opus 冷讀沒審過的 commit → 推（duet 要用）→ duet 全套 → 換版（`wf/workflows/dev-env/07-換版.md`）。
3. 換版後照各線的 runbook：`thinking/2026-12/23/` 底下 `watch-agents-1223`、`alt-backup-1223`（第 4、5 步）、`srv-self-1223`、`me-merge-1223`（他的 `~/.zshrc` 第 132 行 `alias hu` 要拿掉，先跟他說）；請大家重開畫面；看 aos-top 的 WATCH 欄。
4. 「不訂死」清單剩的：第 5 項注意力（量時間、問題格式；清單在 unfix-do 與 duet-apply 的報告）、第 7 項（300 秒可設、失敗要乾淨、hook 不見時可選）、第 6、8、9 項等 CSV 試驗的結果。兩處矛盾要收：aos-teams/07/01 的新名字照 user.md 要問；`spec/llm/kernel/main.md` 的先到先送改成預設。
5. 收工：repo-check、交接、原話階段總結、duet 夜班、下班前推。

### 等他的
- 沒有擋路的題。他去吃飯了。
- 換版時提醒他：`hu` 改打 `me`（對照表在 me-merge 的報告）、開著的畫面要重開。
- 活樹上真的把 alt 停一次來演練備援，要他點頭才做。
