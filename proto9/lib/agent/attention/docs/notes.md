attention 這夾的設定檔、做法與試法（從 README 移來）。

## 設定檔

- `standard.json`：出廠的標準，不分語言、字樣英文。`standard.zh-hant.json`：給讀繁體中文的人的一份，抄到 `X/attention/standard.json` 用。**給使用者看的中文字樣都在這個檔，程式裡沒有。** 認得哪些語言是 `standard.json` 的 `langs`（出廠只有 `zh`），節點自己的檔可以加；要一個不認得的，整份檔算壞的。
- `limits.json`：出廠的上限表，每列都只記不擋。
- `hans-only.txt`：只有簡體才用的字。現在是手打的一小份，之後該換成從字元資料庫產生的（連同授權檔）。

## 這夾自己的做法

- 兩支 hook 不自己讀信箱：它們把事件交回 agent，由行程裡的 `Host` 讀，所以原信不會被標成讀過，也不必另外鎖。
- 每個呼叫都在同一把鎖裡做；`listen` 等的時候放開鎖。
- 一有變動就寫檔（`items/`、`state.json`），所以停了再起隊伍照舊。
- 執事在哪：`X/attention/conf.json` 的 `butler`；沒寫就看 `X/kernel/procs/butler` 在不在；寫 `null` 是沒有。
- 改到 agent 本體的只有幾行：`agent.py`（`PLUGGED`）、`agentext.py`（`PLUGS` 這個名單與它的四個掛點）、`agentcalls.py`（分派一行、`agent status` 多印 user-state）、`agenthelp.py`（一列與兩處名單）。

## 怎麼試

暫存樹（不碰活樹、不叫模型），12-17 試過的腳本在 `~/aos/scratch/butler-attn-1217/attn/`：`up.sh` 起樹，`t7.sh`～`t21e.sh` 照計畫 16 的二十一件逐件跑，`walk.sh` 是「沒帶這個擴充的 agent 一行不差」的 65 個呼叫。
