eca-kernel 的程式：一台電腦同時開幾個寫程式的 CLI（claude、codex、pi、agy）由它給名額、量它們的 cpu 與記憶體；`eca-run` 是每次起 CLI 前面套的那支。

# lib/agent/eca/kernel

← [lib/agent/eca](../README.md)｜規範：[spec/agent/eca/kernel/](../../../../spec/agent/eca/kernel/readme.md)｜當初的 [規劃](../../../../../thinking/2026-12/19/eca-kernel-1219/plan.md) 與 [細節](../../../../../thinking/2026-12/19/eca-kernel-1219/detail.md)

## 入口

- `eca-kernel`：原始碼夾 `src/eca-kernel` 的 `.exec`，由 `kernel exec --name eca-kernel $AOS_HOME/src/eca-kernel` 起成一隻 proc（根 K），收 `K eca-kernel take|adopt|queue|status|readings <format>|limit ls|set|move_to|drop|help`。它是 `proclib.Proc` 帶一塊 `EcaPart`，照 llm kernel 的形狀。一個名額＝一條開著的 `take`：給了回一行 `slot <號碼> <key>`，連線斷了就還。K 不起、不殺、不碰任何 CLI。`readings` 的型別快照在 `ecakstat.py`。裝好在 `bin/aos-eca-kernel`。
- `eca-run`：`aos-eca-run [--eca-kernel <K>] [--nowait] [--how turn|screen] [--adopt <號碼> <key>] <cli> -- <指令…>`。K 取自 eca 的 llm 行（`eca-llm <cli> --eca-kernel <K> …`），`eca-llm` 與畫面把它以 `--eca-kernel`（K 的根，絕對路徑）交給它；沒有 `--eca-kernel` 就不問、不算，只把 CLI 放進有記憶體上限的 scope（清單自己的 `mem`，沒有就 8G）；有就向 K 拿名額，拿到才把 CLI 起成子行程（能的話放進自己的 systemd scope，帶記憶體上限：預設 8G，`limits.json` 可改，`ecakmem.py`；所有 eca 合起來也可以設一個，`ecaktotal.py`），返回碼照傳；CLI 與它底下的程式因記憶體被殺的次數由 `ecakmemkill.py` 記。自己的碼：75（K 說現在不行）、125（K 連不上 30 秒、被表擋、被 drop、叫錯或自己出錯）、126／127（指令跑不起來／找不到）。裝好在 `bin/aos-eca-run`。
- `eca-mem-hook`：`eca-mem-hook X`，掛在 Claude Code 上（不是人打的）：底下的程式一再因為記憶體被殺時，跟 agent 說一次。

## 其餘各段

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-modules](docs/01-modules.md) | 各模組一句話、誰用誰 |
| [docs/02-choices](docs/02-choices.md) | 自己定的（照慣例）、`X/eca/slot` 的格式、K 的檔 |
| [docs/03-by-hand](docs/03-by-hand.md) | 怎麼手動試 |
