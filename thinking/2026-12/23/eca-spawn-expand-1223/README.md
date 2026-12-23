eca-spawn-expand-1223：systemd-run 起 eca CLI 和 mem/cpu 限制的 scope 時，systemd 254 起加 --expand-environment=no，參數裡的 $ 原樣傳；eca-stat 在家機不再不過。

# eca-spawn-expand-1223

← [12-23](../README.md)｜發現的地方：`~/aos/scratch/reinstall-guard-1223/gate.md`「Test suite」

## 錯

systemd-run 會展開指令參數裡的 `$VAR`、`${VAR}`、`$$`。查本機 `man systemd-run` 與 `/usr/share/doc/systemd/NEWS`：

- 254 才有 `--expand-environment=`；254～257 的 `--scope` 預設不展開。
- 258 起 `--scope` 也預設展開。家機是 262，所以會改到參數。
- 254 以前沒有這個選項（給了會失敗），scope 也從不展開。

所以只在 254 以上加旗標，舊的 systemd（公司 WSL 可能是）照舊。

## 改了什麼

- 新模組 `proto9/lib/base/aos_sdrun.py`：問一次 `systemd-run --version`，254 以上給旗標，問不到或更舊就不給。
- `ecakspawn.start`（起 eca CLI）與 `nsbwrap.scope_prefix`（proc 的 mem/cpu scope，bwrap 的路徑會經過它）都加上。
- 規範 `spec/agent/eca/kernel/impl/run.md`、`spec/proc/ns/impl.md` 各補一句；`docs/02-choices.md` 同步。
- 測試 `test/eca/stat.py`：scope 夾具加旗標（原本讀到 `$` 當 pid）；新增 `spawn-dollar-literal`，直接叫 `ecakspawn.start` 起一支樁程式，看 `${HOME}`、`$HOME`、`$$`、`a$$b` 原樣到手。

## 怎麼驗（暫存安裝，沒碰活樹）

- 改前（HEAD 的程式、新測試）：`spawn-dollar-literal` 不過，前兩個變成家目錄路徑，後兩個變成 `$`、`a$b`。
- 改後：eca-stat 13 過；eca-kernel-line、eca-clear、eca-relay、ns-box（含 mem scope）、ns-widen、ns-proc 全過；audit-misc 1674 過 1 不過。
- 那 1 個是 eca-stay `after-end-line`，改前也一樣不過（gate.md 早記了），跟這條無關，沒修。
- `no_expand` 對假的 systemd-run（印 252、退 1、亂印、不存在）都給空的。

活樹要等下次換版才有這個修正。
