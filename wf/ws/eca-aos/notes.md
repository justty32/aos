頂層 agent `alt`（公司 WSL）自己的筆記：正在做什麼、還開著什麼、決定了什麼；壓縮後先讀這份。

# alt 筆記

← [地盤 README](../README.md)｜規矩：[AGENTS.md](../../../AGENTS.md)、[user.md](../../workflows/common/user.md)

## 我是誰、在哪

- 我是 `~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`（eca，帳號 `~/.claude-alt`，工作夾 `~/repo/aos`，公司 WSL；12-16 起，原本的 `~/aos9` 已不在）。12-16 同一個 kernel 底下只有我；root 底下另有 `guanyu`（底下 `ops`）。
- 我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable；蒐集雜活可用 fsm 的 gpt astra——使用者 12-15 中午：本地 litellm proxy 開了、gpt 訂閱回來了）。我親手做的只有筆記、HANDOFF、progress、交件。
- 到點叫自己：`aos req "$AOS_AGENT_SELF" agent timer add --name N --at HH:MM -- "$AOS_HOME/bin/aos" req "$AOS_AGENT_SELF" agent say --from "$AOS_AGENT_SELF" '<話>' </dev/null`（一定要 `</dev/null`；不丟長的背景 sleep）。
- 12-14 以前的流水帳在 git 歷史（`git log -p -- wf/ws/eca-aos/notes.md`）。

## 現況（2026-12-15 16:15，公司 WSL）

**全部以 [`wf/HANDOFF.md`](../../HANDOFF.md) 最上面那條為準**（下班前交接：換版後依序要做的 4 件、等他回的、各線現況、今天學到的）；待辦在 [`wf/progress.json`](../../progress.json)。

- 今天各線的夾都在 `thinking/2026-12/15/`（日索引 `README.md`）；wca 的紀錄在 `wf/ws/cmain/p9-wca-1214/` 23～34。
- 只在公司這台的暫存：`~/.aos/scratch/home-ref-1215/step1.patch`（換版後交）、`eca-agy-1215/`（原始碼夾樣板與探針）、`experiments-tidy-1215/tidy.patch`（待審）。
- 交件：`wf/tools/commit-request submit --line <線> --files … --msg-file … </dev/null`；檔名有中文時用 `git -c core.quotepath=false ls-files -m -o --exclude-standard -- <夾>` 取清單，zsh 用 `${=F}` 展開。
- 續派同一隻子 agent 用 SendMessage（給 agentId），它保留脈絡。
- 外面的模型：gpt astra 走本機 proxy（`chatgpt-gpt-astra-high` 就是思考 high）；Argon 用 Windows 側的 `agy`（WSL 可直接跑那個路徑，材料從 stdin 送）。
- 12-15 的流水帳在 git 歷史（`git log -p -- wf/ws/eca-aos/notes.md`）與濃縮版原話的「12-15 公司，下午」。
