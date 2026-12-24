`aos-peer-setup` 架一個港口：用法、五件事、重跑與退出碼。

← [README](../README.md)

## 架一個港口

港口是一隻 eca（N 是它的根基，`<放港口的夾>/<對面機器名>` 是連到它的連結）。一行架好，做過的步驟會跳過，可以重跑：

```sh
AOS_HOME=~/aos/home aos-peer-setup manjaro --self comp-wsl --root ~/aos/run/root --ports ~/aos/peer \
    --repo git@github.com:justty32/aos-hub.git --window <窗口的根基>          # 路徑都要寫成絕對路徑
aos exec ~/aos/peer/manjaro/peer sync                                          # 第一班：公布這台的清單
```

`--eca-kernel <K>` 指定 eca kernel 的根（絕對路徑）；重跑時不給這個選項，就沿用正在跑的 agent 的 llm 行裡的 K；那一行讀不到就什麼都不改、退 1。

`--under <kernel>`（預設 `--root`）指定 agent 起在哪個 kernel 底下：根，或根底下正在跑的 kernel（真實路徑）；`--name <proc>`（預設 `peer-<機器名>`）是它的 proc 名。例如再加 `--under ~/aos/run/root/kernel/procs/peer --name comp-duet`。用它們架的港口，重跑要給一樣的兩個；不然它什麼都還沒起就停（退 1），印出該給哪兩個（連結拿掉了也會在樹裡找到那隻；連結指到的夾不在了，它會叫你先刪掉連結）。

它做五件事，都不寫進 `$AOS_HOME`；用到的檔都從 `$AOS_HOME/lib/peer/` 拿（跑 repo 裡那支 `peer-setup` 也一樣），不連進 repo，做出來的夾也不含連進安裝的連結：

1. 在 `<放港口的夾>/.src/eca-peer-<機器名>` 組出那隻 eca 的原始碼夾：安裝裡 `lib/peer/eca-peer/` 的檔，加上跑安裝程式的小程式（`.exec` 一支小程式加 `meta.json` 的 mapping，四支信與時間的工具、`mail_notify` 各一支小程式；都經 `$AOS_HOME` 找到安裝裡的檔，不是連結）。
2. 在根的 kernel 底下起 `peer-<機器名>`（`--under`、`--name` 可改，見上；工作夾 `<放港口的夾>/.work/<機器名>`）。`--env NAME=VALUE` 會交給 `kernel exec`，例如選 CLI 用哪個帳號。
3. 建連結 `<放港口的夾>/<機器名>`。
4. 建 `N/peer`（`.exec` 是跑 `$AOS_HOME/lib/peer/peer` 的小程式加 `meta.json` 的 mapping，沒有連結；原本是舊的連結就換成小程式、說出來；`.exec` 若是夾，原樣留著、說出來、退 1；`conf.json`）與 `N/root`。已經有的 `conf.json` 不改。
5. 加定時器 `peer-clock`（預設 30 分鐘，`--every` 改，`--no-timer` 不加）。

`conf.json` 的鍵與預設值在規範的 `impl.md`「Settings」。換版（刪掉 home 重裝）之後重跑一次：舊的連結換成小程式（會說）；安裝裡要的檔不在了它也會說。`AOS_HOME` 沒設、不是絕對路徑（例如 `.`、`home`）或含空白，或安裝裡沒有 `lib/peer/`（舊版）、`lib/peer/peer` 不能執行，它什麼都不動、退 2。重跑時那隻 agent 在、可是沒在跑（`stopped`、`sleeping`），它不往下做，印出要先下的那一行 `kernel start`、退 1。門牌的 `.exec`（一支小程式加 `agent/mail/meta.json` 的 mapping，用安裝的 `aos_mt.place_stub` 寫）每次 `sync` 都對一次：不一樣（舊的連結、安裝換了路徑）就重寫，是夾的不動、說出來。拿掉門牌時這兩個檔一起拿掉（`meta.json` 裡還有別的東西就留著）。

## 不讓對面知道某些 agent

不設就跟以前一樣：根底下有信箱的 agent 全部公布、信兩邊都送。要拿掉幾隻，改 `N/peer/conf.json`（沒有指令，手改）：

```json
"include": ["repo-aos"],
"exclude": ["user", "repo-aos/alt"]
```

- 每一項是從根算起的路徑，跟清單寫的一樣（`guanyu`、`repo-aos/main`；前後不加 `/`），指那一隻和它底下全部；`""` 是根，也就是全部。比對整個名字（`gu` 不算 `guanyu`）。
- 沒有 `include` 就是全部；`"include": []` 一隻都不給。`exclude` 贏過 `include`。
- 同一個 hub 上的清單每台機器只有一份，所以放港口的夾裡 `self`、`root`、`repo`、`branch` 都一樣的港口合起來算：任一個拿掉就是全部拿掉。要某個港口多給一些，替它另開一個 hub。其中一個的 `conf.json` 讀不了或寫錯，相關的港口 `sync` 什麼都不做、退 2，並跟港口那隻 agent 說一次。
- 合起來算的那幾個港口自己的 agent 拿不掉：它們寄失敗信、報告，要有地方收回信。
- 下一次 `sync` 起生效。**從一開始就不能公布的，要在第一次 `sync` 之前寫好**（`peer-setup` 之後、`sync` 之前；定時器也算 `sync`）；已經公布過的名字留在 hub 的 git 歷史裡。
- `status` 的 `agents shown: <n> of <m>` 看現在給幾隻。
