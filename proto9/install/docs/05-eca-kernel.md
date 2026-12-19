怎麼起 eca kernel：一台電腦一隻，起在 root kernel 底下，限制同時跑幾個寫程式的 CLI，並量它們的 cpu 與記憶體。

← [入口](../README.md)｜涵蓋：起 eca kernel｜上一份 [04-files-and-texts](04-files-and-texts.md)

## 起 eca kernel

規範在 [spec/agent/eca/kernel/](../../spec/agent/eca/kernel/readme.md)（裝好在 `iface/agent/eca/kernel/`）。起一次就好，之後跟著 root kernel 起停：

```sh
aos req ~/aos/run/root kernel exec --name eca-kernel "$AOS_HOME/src/eca-kernel"
K=~/aos/run/root/kernel/procs/eca-kernel
cat > $K/eca-kernel/limits.json <<'EOF'
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
EOF
aos req $K eca-kernel queue      # 第一行例如 running 0 waiting 0; claude 0/5; mem -; cpu -
```

整棵樹要帶 `AOS_ECA_KERNEL=<K 的根>`：寫進起 root kernel 那個殼的設定，再停、起一次 root kernel。kernel 拿到的是下指令那個殼的環境，之後起的 proc 一層一層都帶著。

```sh
export AOS_ECA_KERNEL=~/aos/run/root/kernel/procs/eca-kernel    # 寫進殼設定
aos-shutdown ~/aos/run/root && aos-boot ~/aos/run/root
```

- 上面那份表：claude 同時最多 5 個，超過的排隊；所有名額合起來記憶體超過 40 GB 只記一行 log。沒有 `limits.json`＝不限，只量、只記帳。
- 改數字：`aos req $K eca-kernel limit ls` 看第幾條，`aos req $K eca-kernel limit set <第幾條> <最多>` 改，排隊的馬上重判。
- 帳本在 `$K/eca-kernel/ledger/<UTC 日期>`，一個名額還回來一行。
- 沒帶 `AOS_ECA_KERNEL` 的 eca 照舊，不問、不算。
- 帶著 `AOS_ECA_KERNEL` 的 eca：eca-llm 每次起 CLI 前面都套 `aos-eca-run`，滿了那一輪就排隊（`peek status` 的 `slot:` 行說在等），排隊的時間算在 llm 時限裡；`eca open` 先拿畫面的名額，滿了當場拒絕、帶 `--wait` 才等。規範見 [spec/agent/eca](../../spec/agent/eca/readme.md) 的 main、main-screen；agent 讀的在手冊 `doc/handbook/eca-kernel.md`。
- K 不殺、不壓任何 CLI，也不收回閒著的畫面的名額：畫面開滿放著，背景的 eca 會一直等，要有人 `eca close`。
- 手動試的步驟在 [lib/agent/eca/kernel/docs/03-by-hand](../../lib/agent/eca/kernel/docs/03-by-hand.md)。
