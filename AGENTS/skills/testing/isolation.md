← [入口](SKILL.md)｜涵蓋：不碰跑著的樹 ／ 綠燈不等於有檢查 ／ 交接

## 不碰跑著的樹

兩台都有使用者在用的樹（活樹，都是 `~/aos/run`；公司那台 12-16 起），agent 的 Bash 帶著它的 `AOS_*`（[行程與環境](../../library/pitfalls/process-env.md#agent-的-bash-帶著活樹的-aos_跑測試或-aos-指令前先清清的寫法在-zsh-裡會靜靜失效)）；在這台跑任何測試、手跑任何 aos 指令：

- **先清環境，用 bash 腳本、不在 zsh 裡清**：把下面存成暫存夾裡的 `clean-env.sh`，一律 `bash clean-env.sh <指令…>` 跑（不 `source`）。zsh 的 `env -u $VARS`、在 zsh `source` bash 寫法的環境檔都等於沒清，檔會寫進活樹。

  ```bash
  #!/bin/bash
  [ -n "$BASH_VERSION" ] || { echo "not bash, refuse" >&2; exit 2; }
  for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
  if env | grep -q '^AOS_'; then echo "AOS_* still set, refuse" >&2; exit 2; fi
  exec "$@"
  ```

- **全套測試、要當基準的那次，在乾淨複本上跑**：`git archive <commit> | tar -x -C ~/aos/scratch/<線名-日期>/<子夾>`，不在共用的工作樹上跑——別線改到一半的檔會讓結果只反映當下的工作樹，測試寫錯環境時也不會碰到 repo 與活樹。
- **要起樹就起在 `~/aos/scratch/<線名-日期>/` 這個獨一無二的暫存夾**（使用者 11-15 裁「4.a」；不放 `~/code`，那是使用者自己的空間），tmux 用 `-S <暫存夾內 socket>`；收行程只收自己記下的（寫法在 [aos-teams/06](../dispatch/hard-rules.md#任務書必貼的硬規則) 第 4 條）。
- **跑完核對**：`pgrep -u "$USER" -af aos-daemon` 跟開工前一樣、活樹裡頂層那格 stack 的 `ls` 跟開工前一樣（proto8；proto9 看 `pgrep -u "$USER" -af "$HOME/aos/"` 跟開工前一樣，為什麼不寫 `~/aos/run` 見 [aos-teams/06](../dispatch/hard-rules.md#任務書必貼的硬規則) 第 9 條）；指令與輸出貼進回報。
- **測試程式自己也不寫 `pkill -f`**：收自己記下的 pid。

## 綠燈不等於有檢查

**一道檢查通過，可能是因為它根本沒在檢查。** 新增或修改一道檢查時，要證明它能變紅：先餵一個**應該被擋**的輸入，確認 exit ≠ 0；再餵正確的輸入，確認 exit = 0。**build 得過不等於跑起來是對的**；真模型、外部 CLI 的行為只有實跑看得出，這類當場問（他不在就只記進度；進度記在 [progress.json](../../progress.json)、標「等使用者」），不要自己宣稱通過。

## 交接

- build 過了回 [feature-dev](../feature-dev/SKILL.md) 接完剩下的步驟（文檔 → commit）。
- 同一個紅燈第二次撞到 → 記進 [AGENTS/library.md](../../library.md)。
