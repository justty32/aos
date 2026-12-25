---
name: setup-machine
description: 每台電腦的殼設定、起樹停樹與常見錯誤
walked: 未查到
---

每台設定說明書：兩台的殼設定檔怎麼寫、公司那台的第二個 Claude 帳號、WSL 的 `WSL_INTEROP`、proto8 的殼設定與常見錯誤；proto9 怎麼裝、起停在 dev-env「proto9」。給使用者看，也給 agent 照做。

# 03 每台怎麼設、怎麼起樹

← [回入口](../../notes/deploy/index.md)｜上一份：[02-模型端點](../../notes/deploy/model-endpoints.md)

## 分檔目錄

> 超過 8 KB，按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

<!-- wf-nav -->
| 分檔 | 涵蓋的段 |
|---|---|
| [01-先講結論與殼設定檔](shell-config.md) | 先講結論 ／ 殼設定檔怎麼寫 |
| [02-起樹停樹與常見錯誤及權限站](start-stop.md) | 起樹、停樹 ／ 常見錯誤怎麼看、怎麼救（proto8） ／ 選用：權限站（proto8） ／ 出處 |

## 這台該有的鐘

每台在 `repo-aos` 底下有一隻 `chores`，沿用 `human` 範本：沒有殼、不叫模型（12-17 [chores-1217](../../../thinking/2026-12/17/chores-1217/README.md)）。頁寫在自己的根底下 `logs/timer/`，窗口只讀（12-20 [chores-home-1220](../../../thinking/2026-12/20/chores-home-1220/README.md)）；有發現（壞了、違規）才寄信給這台的窗口（12-20 [chores-quiet-1220](../../../thinking/2026-12/20/chores-quiet-1220/README.md)）。現在從自己的原始碼夾起，夾裡帶三個鐘和 `timer_failed` hook（12-21 [chores-move-1221](../../../thinking/2026-12/21/chores-move-1221/README.md)）；重裝或重建樹時，要起 `chores` 只用下面那一行 `exec`。

```sh
T=~/repo/aos/AGENTS/tools
K=~/aos/run/root/kernel/procs/repo-aos            # 家機：~/aos/run/kernel/procs/repo-aos
W=$K/kernel/procs/alt                             # 窗口；家機是 $K/kernel/procs/main
C=$K/kernel/procs/chores
$T/aos-clean req $K kernel exec --name chores --cwd ~/repo/aos --env AOS_CHORES_WINDOW=$W --env AOS_CHORES_TREE=$HOME/aos/run/root --env AOS_CHORES_OUT=$C/logs/timer ~/repo/aos-private/chores-wsl </dev/null
$T/aos-clean req $C agent status </dev/null       # 第一行 idle、沒有警告才往下
$T/aos-clean req $C agent timer ls </dev/null     # 三個鐘
```

- 家機：用 `AOS_CHORES_TREE=$HOME/aos/run`，夾用 `chores-home`（`wrapup` 22:30、不帶 `--url`，已寫在夾裡）。
- 鐘與 hook 在夾裡：`agent/timer/timers.json`、`agent/hooks/timer_failed/notify/mail-window`。改鐘就改 `timers.json`，再 `kernel kill chores`、`kernel start chores`；每次起來都照檔套用（見 [Timers from the source](../../../proto9/spec/agent/timer/main.md#timers-from-the-source)）。
- 頁的日期不是今天，就是鐘沒走（沒信不再代表什麼）。
- 結尾的 `</dev/null` 是給 `aos req` 自己的 stdin。
- 收回：`kernel rm --kill chores`（instance 連頁一起刪）。
- 臨時叫自己（窗口用）：`aos req "$AOS_AGENT_SELF" agent timer add --name N --at HH:MM -- "$AOS_HOME/bin/aos" req "$AOS_AGENT_SELF" agent say --from "$AOS_AGENT_SELF" '<話>' </dev/null`。
- 推用 `$T/push-main`：窗口在他授權後才叫，不掛鐘；遠端有多的時候工作樹要全乾淨才 rebase，不然停下來印擋著的檔。
- 交件用 `$T/hand-in <名>`（[aos-teams/10](../commit/request-files.md)）；清暫存先 `$T/scratch-sweep` 看，`--apply` 才刪。

<a id="起樹停樹"></a>
