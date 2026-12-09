頂層 agent `eca-aos` 自己的筆記：正在做什麼、還開著什麼、決定了什麼；壓縮後先讀這份。

# eca-aos 筆記

← [地盤 README](README.md)｜規矩：[wf/ws](../README.md)、[AGENTS.md](../../../AGENTS.md)

## 我是誰、在哪

- `eca-aos`：範本 `proto8/templates/eca-claude`，工作區 `~/repo/aos`，stack `~/repo/aos/.stack/procs/eca-aos`，掛在子 daemon `repo-aos` 底下；用第二帳號（`CLAUDE_CONFIG_DIR=~/.claude-alt`）。
- 這台是公司 WSL（Ubuntu）。樹：根 `~/aos-home/.stack`（`_clock`、`_sweeper`、`llm`、`repo-aos`、`eca_main`），底下 `~/repo/aos/.stack`（`_clock`、`_sweeper`、`eca-aos`）。
- aos 工具只有 json、index、mailbox、math、peek、self_state、self_tools 這幾包；檔案與指令用 Claude Code 自己的。
- 這台沒有 `~/.aos/user/`（使用者專區沒建）：要問使用者的題目放 `wf/user`（使用者 11-23「沒有~/.aos/user，那就放wf/user。」，已抄進 `common/user.md` 與規矩卡）。
- 根 daemon 上的 `eca_main`（工作區 `~`）、`mine_arena`（子 daemon，工作區 `/mnt/c/code/mine/arena_cheater`，底下 agent `main`）是使用者自己開的，不是我的東西，不碰。
- （12-08 補）上面是 11-23 寫的；stack 11-24 起搬到 `~/aos-home/.stack/procs/repo-aos`（`AGENTS.md`「開發環境」），以它為準。

## 怎麼記（12-08 起）

- 這份只放：現況（下面一節，隨時改寫）＋今天的流水帳。
- 每天開工時把前一天的流水帳搬到 `notes/<日期>.md`（一天一檔、照原字、搬過去就不再改），這裡只留一列連結。
- 使用者的話逐字記；時間跑 `date` 看（以前的時間標常標錯）。

## 以前的（一天一檔）

- [2026-11-23](notes/2026-11-23.md)（61 KB）
- [2026-11-24](notes/2026-11-24.md)（34 KB）
- [2026-11-25](notes/2026-11-25.md)（60 KB）
- [2026-11-26](notes/2026-11-26.md)（33 KB）
- [2026-12-01](notes/2026-12-01.md)（12 KB）
- [2026-12-02](notes/2026-12-02.md)（35 KB）
- [2026-12-03](notes/2026-12-03.md)（9 KB）
- [2026-12-04](notes/2026-12-04.md)（39 KB）
- [2026-12-07](notes/2026-12-07.md)（50 KB）
- [2026-12-08](notes/2026-12-08.md)（42 KB）

## 現況（2026-12-09 08:35，公司 WSL）

- 這個 session 是使用者直接開的 Claude Code（Fable 5.2），**沒配 aos**：不用 aos 工具，子 agent 用 Claude Code 自己的（普通 opus、簡單與雜活 sonnet），派之前都叫它讀規矩卡；交件照舊 `commit-request`。使用者（逐字）：「我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。」
- 原話記到第 245 段（`proto9/spec/aos-原話.md`；第 240～245 段是今早的）。
- 規範今早改的：基礎通用規範 0.2.0（呼叫第9條整條改成建議）、llm kernel 0.3.0（忙閒搬到 `L llm status`）、proc 0.3.0（第19條：ctl、state 歸 proc，其他領域不往裡面加東西）。還在改：agent 第27條搬成擴充 `as-kernel`（eca 不列）；proc 定 state 第一行 running／stopping、第18條警告改成各領域自己的 status。
- 原型：基準綠（`0553217f3` 修 2.1、13.3；`run.sh` 連三次 1321／0，一輪約 172 秒）。第十四輪在跑（線 `proto-r14-1209`）。
- 接手 proto8：**不交接、整個打掉重來**（第 242 段）；`~/aos-home` 他自己動手刪、隨時會不見（第 243 段），我照舊不碰。計劃 `proto8/thinking/2026-12/09/proto9接手proto8計劃-1209.md`（`9c45b2f2a`）；查過刪之前不用抄東西、`commit-request` 不靠它。計劃第 3、5 步（最小工具包、`compact_reload.sh`）已開工。
- push：公司 17:00 前推一次（常設）。

12-08 下午與晚上的流水帳搬到 [notes/2026-12-08.md](notes/2026-12-08.md)（12-09 早搬）。

## 2026-12-09 的流水帳（公司 WSL，頂層；Claude Code 自己的子 agent，沒配 aos）

- 08:05（date 實測）開工。`git pull` 完，本機＝origin（昨晚 23:00 之後的幾筆也在遠端）。信箱空、`wf/user` 沒新的。派 sonnet 重跑驗證。
- 使用者：「1.派吧。2.這個就是今天要討論的」（1＝HANDOFF 列的今天要做的；2＝第27條歸 dlc 怎麼切）。派：改第9條（opus，線 `base-art9-1209`）、擬接手計劃（opus，線 `takeover-plan-1209`）、改評估報告（sonnet，`f75d12641`，profile 改成接他平常的 Chrome、月索引 12-08 補成 10）。
- 驗證回來有紅：`run.sh` 1319／2、1320／1（2.1 兩次都紅、13.3 一次），`install/test.sh` 52／0。派 opus 查（線 `proto-2.1-1209`）→ `0553217f3`：2.1 是測試搶在 `up` 那行之前去看（改成等條件）、13.3 是 `timerproc` 存檔沒上鎖（加鎖）；修完連三次 1321／0。另有一個沒處理的偶發 16.3「t1 skipped」（出現一次）。
- 第9條：`3dfb42128`（0.1.1，只動「只放」→「建議只放」）→ 使用者第 240 段「1.升到v0.2.0吧…剩下都按照建議。然後llm kernel會把東西丟到X/state，不是不行，但我會建議放到自己領域內。」→ `41502b6c8`（0.2.0，整條改成建議、layout-check 只提醒、各領域可以更嚴）。
- 第 241 段「1.喔等等，這個我誤會了。當我沒說。但我仍希望v0.1.x，在各領域都是最嚴格簡單的那版。而v0.0.x則是錯誤百出的初期概念構想。2.要」→ llm kernel 0.3.0（`a5dffec9c`）。「v0.1.x 最嚴格簡單」第 242 段說是「建議」，條文沒寫。
- 第 242 段「計畫四題：全都不帶，~/aos-home全部刪掉。這不算交接，而是整個打掉重來。」、第 243 段「…X/ctl和X/state，我擔心他會變成公共廁所...我希望目前的規範都說其他子領域的別碰。等以後我考慮清楚了再來開放。然後關於遷移計畫這塊，我預期就直接沒有aos-home了。我會自己動手刪。」→ 計劃改版（`9c45b2f2a`）；proc 0.3.0 第19條（`0621d9ce1`）。
- 第 244 段「第27條兩題 <- 對」（整條搬擴充、主線不留；沒帶擴充的走 `AOS_KERNEL` 平放）。第 245 段「都按照推薦，4也派吧」（state 用字歸 proc 定、proc 第18條、aos-home 以外的也清、工具包與 compact_reload 開工、擴充叫 `as-kernel`、eca 不列）。
- 08:3x 在跑的：規範夾 opus（第五輪 as-kernel → 第六輪 proc state 用字與第18條）、第十四輪原型 opus（`proto-r14-1209`；含 layout-check、`L llm status`、aos mcp、eca 真 CLI、`proto9/home` 連結退場、洞 162；16:00 前交完）、最小工具包 opus（`p9-tools-1209`，新夾 `proto9/tool/`）、`compact_reload.sh` opus（`compact-reload-p9-1209`）。筆記搬檔 sonnet 交了（`f966f9528`）。
- 還沒談：昨晚的「跑到一半多長出一個領域」（他提了再談）。規範那隻第五輪會列要問他的題（timer 第9條、帶不帶擴充是起時定死還是後來可加）。
- 08:40～09:45（compact 一次之後）：談「跑到一半多長出一個領域」——他說正規做法是在自己的資料夾裡新增程式，接著指出找法要預設從深的開始；派實測（多紅 77 項、加「檔最後才算」救回 70 項），他裁甲，基礎通用規範 0.3.0。同一段他還定了：使用者專區拿掉（人類當普通 agent）、eca 畫面開著時 llm 那條路擋掉＋a2a 擴充要做、原始碼夾撞名只加提醒、MaiGPT 開工、可以裝 `~/aos9`。交了：compact_reload 的 proto9 路、工具包、tooldef 介面檔、第十四輪、第 6 步、MaiGPT 最小版、規範第七～十輪；`~/aos9` 裝好沒起。原話檔記到第 255 段。**現況以 `wf/HANDOFF.md` 09:45 那條為準**（上面「現況 08:35」那節已經舊了）。
- 這段學到的：(1) 他說「你問的這些，我都不太懂」之後，改成一題一個具體例子、最多兩三個選項，他答得很快；抽象的選項表他不看。(2) 抽象爭不出來的（找法怎麼改）派一隻在乾淨複本上實測，拿「會踩到什麼」的實例給他，他一句話就裁了。(3) SendMessage 傳錯對象一次（同一批派出去的 id 搞混）；時間憑感覺寫錯四次——傳之前對 id、寫時間前跑 `date`。(4) Claude Code 的 Chrome 外掛不支援 WSL；要用就在 Windows 原生開 session，用 wf/inbox 信跟它講。
