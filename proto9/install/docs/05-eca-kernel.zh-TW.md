怎麼起 eca kernel：一台電腦一隻，起在 root kernel 底下，限制同時跑幾個寫程式的 CLI，並量它們的 cpu 與記憶體。

[English](05-eca-kernel.md) | 繁體中文

← [入口](../README.zh-TW.md)｜涵蓋：起 eca kernel｜上一份 [04-files-and-texts](04-files-and-texts.zh-TW.md)

## 起 eca kernel

規範在 [spec/agent/eca/kernel/](../../spec/agent/eca/kernel/readme.md)（裝好在 `spec/agent/eca/kernel/`）。起一次就好，之後跟著 root kernel 起停：

```sh
aos req ~/aos/run/root kernel exec --name eca-kernel "$AOS_HOME/src/eca-kernel"
echo '{"kernel/srv/eca-kernel": "kernel/procs/eca-kernel"}' > ~/aos/run/root/kernel/links.json; aos-link      # 它的固定連結，一次就好；檔已經在就改成把這一項加進去
K=~/aos/run/root/kernel/procs/eca-kernel
cat > $K/eca-kernel/limits.json <<'EOF'
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
EOF
aos req $K eca-kernel queue      # 第一行例如 running 0 waiting 0; claude 0/5; mem -; cpu -
```

之後根的 `kernel/srv/eca-kernel` 就指到它，`aos-boot` 每次照檔案放好；搬了家就改檔、再跑一次 `aos-link`（[spec/proc/kernel/link](../../spec/proc/kernel/link.md)）。

要被算的 eca，把 K 寫進它的 llm 行（不用環境變數，也不用重起 root kernel）：

```sh
aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel $K --model sonnet --dangerously-skip-permissions
```

這行會整行取代原本的 llm 行，所以 eca 原來帶的旗標要留著（出廠那行帶 `--dangerously-skip-permissions`）；eca-llm 自己的旗標（例如 `--eca-kernel`）要寫在 CLI 的旗標前面。

- 上面那份表：claude 同時最多 5 個，超過的排隊；所有名額合起來記憶體超過 40 GB 只記一行 log。沒有 `limits.json`＝不限，只量、只記帳。
- 改數字：`aos req $K eca-kernel limit ls` 看第幾條，`aos req $K eca-kernel limit set <第幾條> <最多>` 改，排隊的馬上重判。
- 帳本在 `$K/eca-kernel/ledger/<UTC 日期>`，一個名額還回來一行。
- llm 行沒寫 `--eca-kernel` 的 eca 照舊，不問、不算。
- llm 行帶著 `--eca-kernel` 的 eca：eca-llm 每次起 CLI 前面都套 `aos-eca-run`，滿了那一輪就排隊（`peek status` 的 `slot:` 行說在等），排隊的時間算在 llm 時限裡；`eca open` 先拿畫面的名額，滿了當場拒絕、帶 `--wait` 才等。規範見 [spec/agent/eca](../../spec/agent/eca/readme.md) 的 main、main-screen；agent 讀的在手冊 `doc/handbook/eca-kernel.md`。
- K 不殺、不壓任何 CLI，也不收回閒著的畫面的名額：畫面開滿放著，背景的 eca 會一直等，要有人 `eca close`。
- 手動試的步驟在 [lib/agent/eca/kernel/docs/03-by-hand](../../lib/agent/eca/kernel/docs/03-by-hand.md)。
