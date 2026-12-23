navbot-wf-1223：`~/repo/navbot` 有了自己的工作規矩（AGENTS.md 加 wf/ 七頁和一個 compact 後重讀的 hook），兩個 clone 裡沒放任何東西。

# navbot-wf-1223

← [12-23](../README.md)｜他的話：「然後引入wf/規矩，非侵入式，並且從你這邊的wf/弄一些他能用得上的東西丟過去」

「非侵入」照這樣理解：規矩只放在兩個 clone 的上一層夾，clone 裡不加、不改、不 commit。那一層自己是一個本地 git repo（第一個 commit `d218227`），沒有 remote，兩個 clone 列在它的 `.gitignore`。

原本放 `/mnt/c/code/mine/navbot`，他中途改口「不要開在/mnt/c啦。把它放回~/repo/navbot」，就搬過來了。

## 帶了什麼

| 那邊的檔 | 從這邊的哪裡來 |
|---|---|
| `AGENTS.md`、`CLAUDE.md` | AGENTS.md 的鐵律，加幾行「你在 aos 裡」 |
| `wf/user.md` | user.md：怎麼跟他說話、什麼先問、compact 與收工 |
| `wf/asking.md` | aos-teams/11 的四類與題目寫法 |
| `wf/dispatch.md` | user.md「派工的模型」、aos-teams/08 |
| `wf/HANDOFF.md`、`wf/progress.md` | 交接只留一條；進度改成簡單的 md |
| `.claude/settings.json`、`wf/tools/compact_reload.sh` | 同名 hook，改寫成只印交接與 user.md |
| `wf/repos.md`、`wf/git.md` | 新寫：兩個 repo 的地圖、git 規矩 |

## 沒帶的

- commit-request、scratch、proto9、spec、活樹細表、工位：那邊沒有這些東西。
- sol、qwen4、astra、argon、duet、wca：他沒說，`main` 不能用。
- 工具一個都沒抄。`codemap` 試跑過，對 C 檔只印出 `#include` 那行，沒用。
- 韌體要做什麼：一個字都沒寫，他自己跟 `main` 說。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 規矩那層是本地 git repo | 是，沒有 remote；`main` 可以自己 commit 規矩 | 他 | `AGENTS.md` |
| C 韌體 repo 的 push | 他說了才推（跟 aos 不同） | 他 | `wf/git.md` |
| C 韌體 repo 的 commit | 他交代的事做完就 commit，不另問 | 他 | `wf/git.md` |
| 上游 repo | 只讀 | 他 | `wf/git.md` |
| 燒錄、會讓舵機動的事 | 他說了才做 | 他 | `AGENTS.md` 第 4 條 |
| 裝工具鏈、很重的編譯 | 先說一聲 | 他 | `AGENTS.md` 第 4 條 |
| 暫存 | `scratch/`，不進 git | `main` | `.gitignore` |
| hook 時機 | compact 與 clear 後 | `main` | `.claude/settings.json` |

## 驗了什麼

- 照 settings.json 裡那行指令跑 hook：結束碼 0，印出交接與 user.md，約 2 KB。沒有在真的 Claude Code 裡 compact 過。
- 兩個 clone `git status` 乾淨，停在 `daa2fa6`（上游）與 `f01c467`（C 移植）。
- 上游的 Python 韌體只在一個 zip 裡，`unzip` 解不開；地圖裡的 Python 指令在暫存夾試過，解出 17 檔。
- 沒編譯、沒燒錄、沒試 push。
