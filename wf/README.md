# wf/ 已經搬到 AGENTS/

2026-12-25 `wf/` 換成 [`AGENTS/`](../AGENTS/index.md)。這裡的連結只是讓還寫著舊路徑的程式與 agent 照樣找得到東西。**不要在這裡新增檔案**；新的東西寫進 `AGENTS/`。

## 最常用的十個舊路徑

| 舊 | 新 |
| --- | --- |
| `wf/workflows/common/user.md` | `AGENTS/user.md` |
| `wf/HANDOFF.md` | `AGENTS/handoff.md` |
| `wf/progress.json` | `AGENTS/progress.json` |
| `wf/inbox/` | `AGENTS/inbox/` |
| `wf/WORKFLOWS.md` | `AGENTS/skills/index.md` |
| `wf/tools/commit-request` | `AGENTS/tools/commit-request` |
| `wf/tools/scratch` | `AGENTS/tools/scratch` |
| `wf/tools/end-check` | `AGENTS/tools/end-check` |
| `wf/tools/progress-view` | `AGENTS/tools/progress-view` |
| `wf/workflows/dev-env/07-換版.md` | `AGENTS/skills/upgrade-install/SKILL.md` |

其他連結（`source/`、`progress/`、`tools/`、`workflows/` 裡的）名字照舊，指到 `AGENTS/` 裡同一份東西。

讀寫走舊路徑都通，**交件要寫新路徑**：`--files wf/HANDOFF.md` 這種單檔連結會被退回 `Unchanged`（改動其實在 `AGENTS/handoff.md`），照新路徑再交一次就好。

## 這個資料夾什麼時候拿掉

1. `AGENTS/tools/repo-check --wf-left` 列出本機還指著 `wf/` 的地方（repo 內與 repo 外）。
2. 兩台機器各在轉換之後跑到 0，各在進度 `chores` 類那一條填日期。
3. 兩格都有日期後，下一次交件拿掉 `wf/`。最早星期一。
