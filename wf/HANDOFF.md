# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 中午（公司）——`alt` compact 前交接

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。只調度、跟使用者交流，事情交 agent（「老規矩，事情盡量交給agent做」「你就負責跟我交流」「可以派多個fable」）。回覆繁中、白話、短。

### session 內授權與規矩

- push：今天**還沒 push**，等他說。只有 `main`。
- 每份交件讓 argon 審（「每隻跑完後都讓argon去審」）；argon 的 agy 額度 12-17 上午用完（約 15:00 恢復），期間他選「派沒寫過的 opus 代審」。argon 已掛 compact_auto（新路徑）。
- 交件：agent 寫 `~/.aos/scratch/<名>.files`（`A|M|D 路徑`）與 `.msg`，alt 用 scratchpad 的 `plan-commit.sh`（只收 A/M）或手寫 `commit-request submit … --files … --rm …`（有 D 時，用 bash 跑 mapfile）。Co-Authored-By 一律 Claude Opus 5.5。
- 裝 `~/aos/home`：先 scratch 試裝、備份、再裝；**手冊要裝之前先提醒他**（「手冊啥時候裝就隨你，反正你要裝之前提醒我一下就好」）；系統提示第三點（`aos req <root> ext ls`）隨 alt 時機拿掉。
- 改他的 `~/.zshrc` 要他說（今天已說「好啊」加了 me 包裝，備份 `~/.aos/scratch/zshrc-backup-1217`）。
- 不改 `~/repo/aos-comp-wsl`：要改就寄信給 `comp-wsl` 那隻做（「repo-aos底下應該有aos-comp-wsl？讓他做事」）。
- 新名字由他定；agent 文件英文、中文只給他審。

### 今天交的（main，未 push）

轉正 5～10b 批、handbook 規劃與施工（`2f5dbf1a5`，proto9/install/handbook/ 15 頁英文，譯本在 thinking/…/handbook-1217/譯本/；**還沒裝進活樹**）、雜事腳本（`8931cee6c`，wf/tools 五支加 aos-clean）、aos-boot 建上層夾（`c302526a5`）、各規劃：chores、short-addr、exec-real、cost-llm、link-sandbox、unmount（八題已裁 `68044b282`）、ext-register（十四題已裁 `34fdfb8dd`：plug／PLUG、agent_state、agent_plug、eca_ext、eca_claude_compact，新模組用底線，現有檔名不改）、template-portable（藍圖，全裁全定 `a96ba6e9e`）、newcomer-user（小實驗三條路做完 `c143f3f40`）。

### 活樹

- `~/aos/home` 12-17 09:53 換成 `3748e492c`（備份 `~/.aos/scratch/home-backup-1217-0953`），舊名連結還在。除 alt、webchat、llm-proxy 外都重起；全部 save.json 的 llm／hook 已換新路徑（兩隻 alt 的 eca/.exec、mail/.exec 連結下次起來自己重做）。eli5-sol 換完又停著。
- 新起：`root/kernel/procs/user`（他本人，src/human，hu mode park；「直接幫我放~/aos/run/root/底下…root kernel底下的user。目前是誰都可以寄」）；`repo-aos/kernel/procs/chores`（src/human，鐘 morning 08:00、wrapup 16:30、scratch 每週，信寄 alt；他說之後也可擔警報、廣播）。
- 他的 zshrc：`: ${AOS_AGENT_SELF:=$HOME/aos/run/root/kernel/procs/user}`、`hu` alias、`me()` 包裝（名字他定 me）。
- comp-wsl 修好 win-mail/pump 與舊路徑（aos-comp-wsl `2b5119a`，未 push）。

### 還在跑的子 agent

- 藍圖施工 opus（proto9/blueprints/；他 12-17：「藍圖可以開工了。…基本上人不太會再去碰code了，所以藍圖這塊，初步的函數規劃先不用考慮人類(但取名、結構、架構啥的建議還是整齊一點…要考量AI的認知負擔)，後續有需要的話，再去依據這份初步的函數接口，去做一份人類能輕鬆寫的上層接口lib」）→ 交件 `blueprint-build`。
- 轉正第 11 批已交（`77ae12978`：install 不再做舊名連結、old-names.tsv 刪）。**裝活樹前問他**；裝後要重起兩隻 alt（.exec 連結重做）並關開 comp-wsl、ops、model-entry-se、control_sender 的 eca 畫面（a2a/settings.json 還指舊名）。家機換版前步驟在 mover 回報：pull 兩 repo、照 scan-11.md A 段換 save.json、改 ~/repo/aos-private/argon 的 .exec／mail_notify／agent/llm、換版後重開 eca 畫面、再掃一次。
- fable 規劃管家（user 變 kernel、底下 eca claude 篩信）→ `thinking/2026-12/17/user-butler-1217/`，交件 `user-butler-1217`。
- 每件交回：commit → 審（argon 或代審）→ 轉回作者改 → 有待裁就問他。

### 等他的

待裁：cost-llm 12 題、link-sandbox 15 題、short-addr 9 題加 exec-real 12 題（合問）；他說「待裁的我想想...」。管家規劃寫完給他看。

### 記著沒做的

after-promote-fixes（human-llm --help 出錯、eca-sleep 連結沒人做、約 20 處舊條號、steps/guard 檔頭）；aos help 的 compact／timer 參數少字、規範有 llm limit 程式沒有；ext-register 第 1 批可開工、unmount 可施工、exec-real 等裁；家機掃舊路徑與換版；webchat s1 forget；ns 擋路。
