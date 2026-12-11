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
- [2026-12-09](notes/2026-12-09.md)（41 KB）
- [2026-12-10](notes/2026-12-10.md)（15 KB；含 12-09 晚家機那段）
- [2026-12-11](notes/2026-12-11.md)（11 KB）

## 現況（2026-12-12 08:00，家機 Manjaro；細節以 `wf/HANDOFF.md` 最上面為準）

- 我是 `~/aos9` 裡的 `eca-claude`（Claude Code，Fable 5.2），工作夾 `~/repo/aos`；`~/aos9/home` → `home-20261211b`（有給圖的版本），他 12-12 早上起著在用。上面「我是誰、在哪」是公司那台 11-23 寫的，家機不適用。
- 在跑：線 `p9-extrm-impl-1212`（opus 帶 sonnet，`ext rm` 實作；圖紙 `wf/ws/eca-aos/p9-extrm-1211/`，進度檔 `wf/ws/eca-aos/p9-extrm-impl-1212/進度.md`）。講好：不 push、不動 `~/aos9`、不叫真模型、不加可帶名單。
- 原話記到第 423 段（`proto9/spec/aos-原話/第423段起.md`）；下一段是第 424 段，寫前先 `date` 與 `wc -c`。12-11 晚閒聊的四段原話還只在 `notes/2026-12-11.md`，編不編成第 424 段起等他說。
- 工作樹兩樣不是我弄的、交不交等他說：`proto9/experiments/agent-1207/ecalib.py`（12-11 21:50 改）、`proto9/experiments/pack-1129/`（沒進版控）。
- 等他一句話：上面兩樣；家機清理（`~/.aos/scratch` 9.1 GB、`~/aos-home.old-1122/`，刪檔要他本人說）。
- 等他談（不追問）：中途插話（第 376 段「必須有」）、tooldef、`~/aos9/run` cleanup hook、第 420 段幾件（可帶名單、`-p` 途中灌話、擴充與子領域）、namespace 七件事、洞那一頁另外 30 題、新洞 253、255～288。
- 12-14（一）在公司：重貼 Tampermonkey 0.3.4、手動刪那段測試對話、重起 41319 的 W 看 log（起之前先跟他講）。
- 帳：真 claude（haiku）10／100。push：每晚 23:00 常設；其餘先問。

## 2026-12-12 的流水帳（家機，aos 體系裡的 `eca-claude`）

- 07:51　他 `/clear` 後：「早上好，新的一天，這是在家裏。來看看有啥要做的」。沒有信、`wf/inbox` 空、本機與 `origin/main` 同步、沒有線在跑。我列了可開的（`ext rm`）、要他一句話的、等他談的；建議先開 `ext rm`。
- 07:58　他：「開吧。」→ 派線 `p9-extrm-impl-1212`（opus 帶隊）。同時把 12-09 晚～12-11 的流水帳搬進 `notes/2026-12-10.md`、`notes/2026-12-11.md`，現況一節改寫。
