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

## 現況（2026-12-08 16:50 收工）

- 交接看 [`wf/HANDOFF.md`](../../HANDOFF.md) 16:50 那條（收工時的樣子、明天照什麼順序做都在那裡）。
- 規範在 `proto9/spec/aos/`（tag `spec-1208`；之後改到 kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、compact 0.1.1、llm kernel 0.2.1、使用者專區 0.2.1、proc 0.2.1）；原話記在 `proto9/spec/aos-原話.md`（記到第 230 段）。
- 原型：十一、十二、拆檔、十三驗過（1305／36）；第十四輪切塊做：安裝程式第一版 `proto9/install/` 驗過（52／0）、llm-self＋洞 150 交了（`82ded6356`，驗的結果看 HANDOFF）、eca 與 `proto9/home` 退場明天。使用者每天 17:00 關機。
- 方向（第 225、226 段）：proto8 與 proto9 不並存，proto9 準備就緒後他自己拿掉 `~/aos-home`（我不動），愈快愈好；明天同時擬「裝一份真的、接手 proto8」的計劃，他說了才動手。push：看 HANDOFF。使用者 16:41 另外要了一條評估線（網頁聊天式的 AI 接 llm介面／agent介面），報告 `proto8/thinking/2026-12/08/網頁聊天接llm介面評估-1208.md`。

12-08 下午與晚上的流水帳搬到 [notes/2026-12-08.md](notes/2026-12-08.md)（12-09 早搬）。
