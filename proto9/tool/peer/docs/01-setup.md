`aos-peer-setup` 架一個港口：用法、五件事、重跑與退出碼。

← [README](../README.md)

## 架一個港口

港口是一隻 eca（N 是它的根基，`<放港口的夾>/<對面機器名>` 是連到它的連結）。一行架好，做過的步驟會跳過，可以重跑：

```sh
AOS_HOME=~/aos/home aos-peer-setup manjaro --self comp-wsl --root ~/aos/run/root --ports ~/aos/peer \
    --repo git@github.com:justty32/aos-hub.git --window <窗口的根基>          # 路徑都要寫成絕對路徑
aos exec ~/aos/peer/manjaro/peer sync                                          # 第一班
aos exec ~/aos/peer/manjaro/peer expose add <agent 的根>                       # 要給對面看的，一隻一行；新港口一隻都不給
```

`--eca-kernel <K>` 指定 eca kernel 的根（絕對路徑）；重跑時不給這個選項，就沿用正在跑的 agent 的 llm 行裡的 K；那一行讀不到就什麼都不改、退 1。

`--under <kernel>`（預設 `--root`）指定 agent 起在哪個 kernel 底下：根，或根底下正在跑的 kernel（真實路徑）；`--name <proc>`（預設 `peer-<機器名>`）是它的 proc 名。例如再加 `--under ~/aos/run/root/kernel/procs/peer --name comp-duet`。用它們架的港口，重跑要給一樣的兩個；不然它什麼都還沒起就停（退 1），印出該給哪兩個（連結拿掉了也會在樹裡找到那隻；連結指到的夾不在了，它會叫你先刪掉連結）。

它做五件事，都不寫進 `$AOS_HOME`；用到的檔都從 `$AOS_HOME/lib/peer/` 拿（跑 repo 裡那支 `peer-setup` 也一樣），不連進 repo，做出來的夾也不含連進安裝的連結：

1. 在 `<放港口的夾>/.src/eca-peer-<機器名>` 組出那隻 eca 的原始碼夾：安裝裡 `lib/peer/eca-peer/` 的檔，加上跑安裝程式的小程式（`.exec` 一支小程式加 `meta.json` 的 mapping，四支信與時間的工具、`mail_notify` 各一支小程式；都經 `$AOS_HOME` 找到安裝裡的檔，不是連結）。
2. 在根的 kernel 底下起 `peer-<機器名>`（`--under`、`--name` 可改，見上；工作夾 `<放港口的夾>/.work/<機器名>`）。`--env NAME=VALUE` 會交給 `kernel exec`，例如選 CLI 用哪個帳號。
3. 建連結 `<放港口的夾>/<機器名>`。
4. 建 `N/peer`（`.exec` 是跑 `$AOS_HOME/lib/peer/peer` 的小程式加 `meta.json` 的 mapping，沒有連結；原本是舊的連結就換成小程式、說出來；`.exec` 若是夾，原樣留著、說出來、退 1；`conf.json`，`expose` 是空的）與 `N/root`。已經有的 `conf.json` 不改。
5. 加定時器 `peer-clock`（預設 30 分鐘，`--every` 改，`--no-timer` 不加）。

`conf.json` 的鍵與預設值在規範的 `impl.md`「Settings」。換版（刪掉 home 重裝）之後重跑一次：舊的連結換成小程式（會說）；安裝裡要的檔不在了它也會說。`AOS_HOME` 沒設、不是絕對路徑（例如 `.`、`home`）或含空白，或安裝裡沒有 `lib/peer/`（舊版）、`lib/peer/peer` 不能執行，它什麼都不動、退 2。重跑時那隻 agent 在、可是沒在跑（`stopped`、`sleeping`），它不往下做，印出要先下的那一行 `kernel start`、退 1。門牌的 `.exec`（一支小程式加 `agent/mail/meta.json` 的 mapping，用安裝的 `aos_mt.place_stub` 寫）每次 `sync` 都對一次：不一樣（舊的連結、安裝換了路徑）就重寫，是夾的不動、說出來。拿掉門牌時這兩個檔一起拿掉（`meta.json` 裡還有別的東西就留著）。

## 讓對面看得到哪些 agent

想給對面看的才登記；沒登記的，對面看不到、信兩個方向都不送（回失敗信）。登記就是 `N/peer/conf.json` 裡的一個鍵 `expose`，放這個港口要給的 agent 的根，絕對路徑：

```json
"expose": ["/home/me/aos/run/root/kernel/procs/user", "/home/me/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt"]
```

手改檔案，或用指令（只改這個鍵）：

```sh
aos exec ~/aos/peer/manjaro/peer expose add <agent 的根>      # 拿掉用 expose rm；看現在有哪些用 expose ls
```

- 新架的港口是空的，一隻都不給。程式不會去找樹上有哪些 agent。
- 一項只指那一隻，不含它底下的。下一次 `sync` 起生效。
- 登記了但那裡沒有 agent 或沒有信箱：不公布，`sync` 的那一行與 `status` 的 `exposed:` 會說是哪個、為什麼，其他照走。
- hub 上每台機器只有一份清單，所以同一個 hub 的港口（放港口的夾裡 `self`、`root`、`repo`、`branch` 都一樣）公布出去的是大家登記的合起來；信還是各送各的：只送自己登記的。其中一個的 `conf.json` 壞了，清單先不動，並跟港口那隻 agent 說一次。
- 這些港口自己的 agent 一定在清單上：它們寄失敗信，要有地方收回信。
- 拿掉之後，已經公布過的名字還留在 hub 的 git 歷史裡。
