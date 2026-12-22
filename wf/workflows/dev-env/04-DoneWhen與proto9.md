← [入口](../dev-env.md)｜涵蓋：Done when ／ proto9：裝、起停、換版（現在跑的）｜下一份 [05-流程proto8與指令表](05-流程proto8與指令表.md)

## Done when

- proto9：`install` 退 0（12-14 起沒有測試，使用者第 679 段），`aos-boot <根>` 印 `up:`（根見下）。
- proto8：照「流程」走完，[testing「proto8」](../testing/01-驗證表與proto9及proto8.md#proto8)的建置指令（`python3 install.py`）回傳 0，`proto8/bin/` 底下有 9 支 C++ 執行檔。
- 要使用者親自做的（帳號、授權、金鑰）各當場問，他不在就只記進度（見 [common/user.md](../common/user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。

## proto9：裝、起停、換版（現在跑的）

指令照 [proto9/install/README](../../../proto9/install/README.md)。proto9 是 Python 與 sh，不用建；用安裝程式整棵複製成一個 `$AOS_HOME`，裝完不靠 repo。下面用公司的路徑；`~/aos` 這個夾放哪都可以（使用者 12-15 晚（家機）：「放哪都沒差。」），家機是 `~/aos/home`、根 `~/aos/run`。

```sh
cd ~/repo/aos
proto9/install/install ~/aos/home     # 真的夾；目的夾要不存在或是空的，不然退 2、什麼都不動
export AOS_HOME="$HOME/aos/home"; export PATH="$AOS_HOME/bin:$PATH"   # 殼設定，自己加（安裝程式不碰）
aos-boot ~/aos/run/root          # 起最上層 kernel；在跑的 agent 下次起時叫醒
aos-shutdown ~/aos/run/root      # 停；agent 記成 sleeping
```

- 換版：`aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R`（一定裝回同一個路徑；退回＝拿舊 commit 再裝一次）。
- 換版前後的關卡（窗口做；12-20 晚 portable 弄壞「從掛載開 eca 畫面」、舊 aos-shutdown 又被 wl-copy 擋住，全套測試都綠，他自己撞到）：
  0. 窗口先另開一個**不在 aos 體系內**的 Claude Code session 在旁邊當保險（他 12-20 晚「以後換版，就是你另外開一個不在aos體系內的claude session」「讓他在旁邊作爲保險」）：tmux 起在 `~/aos` 外、`env -i` 只留 HOME、PATH、TERM（不帶任何 `AOS_*`，它起的 wl-copy 也就擋不住停樹），cwd `~/repo/aos`。它照下面 1～3 做驗、看換版、換完驗；樹或窗口起不來時由它救（照 next-reinstall 與本節），救不了就停下告訴他。**一次性**：換版前才開，換完驗好就收（tmux kill-session 它自己那個），不長期掛（他 12-20 晚「只在換版的時候臨時開。不要長期掛，他就是一次性的東西」）。他要從畫面複製那一行，就從它的畫面複製。窗口跟它用 Claude Code 的 session 間訊息（SendMessage 給它的 session）交流，他不必在場；換版時間由窗口抓空檔、先跟公司的 ops（guanyu/ops）約好（他 12-21「換版這塊，就直接開一個aos體系外的claude session，用claude message交流。這樣就不需要我在場了。抓個空閒，跟guanyu/ops約個時間，就直接換吧」）。
  1. 給他那一行之前，在 scratch 用要裝的 commit 起一棵樹，`aos-mount <根> <自己的掛載點>` 掛起來，**照他平常的用法從掛載裡實走**：`aos call eca peek status`（代替 `open -a`）、寄信、`agent ask`、`kernel ls`。改到路徑、連結、`.exec`、安裝佈局的，再跑 [testing/03 整套驗法](../testing/03-整套驗法.md) 與它「走一遍看不到的」那張表。全過才給。
  2. 想清楚那一行每段跑的是哪一版：`aos-shutdown` 是**舊版**，新版的修正幫不到它。舊版已知的洞先講怎麼避（例：舊版會被從畫面複製留下的 wl-copy 擋住 → 叫他用殼歷史或手打）。
  - 12-20 晚第一次照這樣換（保險 session 做，紀錄在 `~/aos/scratch/reinstall-guard-1220/`）學到的：
    - `env -i` 只用來驗（scratch）。**起活樹**（換版那行、救樹的 `aos-boot`）**用他平常的殼環境**，只拿掉 `AOS_*`（`AOS_HOME` 留）與 `CLAUDE*` 這類：每支 proc 都繼承 `aos-boot` 那刻的環境。那次用 `env -i` 起，PATH 沒有 `~/.local/bin`，`eca open` 報 claude is not on PATH，重起一次才好。
    - 不在他殼裡跑時，`aos-shutdown`、`aos-boot` 要寫明 `~/aos/run`：不帶根是 `~/aos/run/root`（家機沒有），他殼裡的 alias 才補上 `~/aos/run`。
    - 刪 `$AOS_HOME` 是刪檔。12-21 起：窗口給保險的第一句話就點明「你是我的下屬」，之後窗口叫它換就算他的授權，他不必到保險的畫面上打字（他 12-21 晚「我懶的打，你跟他說的第一句話，就直接點名他是你的下屬」）；換版本身仍要他在窗口說開工。
    - 驗 `open` 不能只看 `peek status`：還要 agent 行程找得到 claude 與 tmux（看那支 agent-src 行程 `/proc/<pid>/environ` 的 PATH）。
    - 掛載裡 `ls` 用 `/bin/ls`：他殼的 `ls` 是 `eza --git`，讀到 `.sock` 會卡住。
    - 12-22 公司換版（`~/aos/scratch/reinstall-guard-1222/`）學到的：保險 session 要跟窗口用**同一個** `CLAUDE_CONFIG_DIR`（公司窗口是 `~/.claude-alt`），不然兩邊列不到對方、SendMessage 不通；那次改成窗口用 `tmux -L <它的> send-keys` 打字進它畫面、它打字進窗口畫面。go 時 main 又多一筆，就叫它在 scratch 再快驗那筆、不過就退回已驗的那筆。
    - 公司 Windows 有排程 `aos-autostart`（comp-wsl 12-22 裝；登入、解鎖、醒來時把兩邊沒在跑的樹起來）：換版前先建 `C:\code\aos\autostart\pause`（WSL：`/mnt/c/code/aos/autostart/pause`），換完刪掉，免得停樹時被它起回舊版。
    - 保險 session 別從窗口的 shell 直接起：窗口是 eca，它的 shell 在 eca 名額的 cgroup 裡（`cat /proc/$$/cgroup` 看得到 `aos-eca-N-PID.scope`），從那起的樹整棵落進那個名額；窗口換過後那名額成了孤兒、要等空才還，活樹在就一直佔一個名額、帳也記在它頭上（12-22 換版就這樣，orphan-1222 發現）。起保險 session 前先 `systemd-run --user --scope --unit=aos-guard-<日期>` 包一層，換完看 kernel 的 `/proc/<pid>/cgroup` 不在 `aos-eca` 底下。
    - `~/aos/mnt` 換完重掛常因他的殼還在裡面而 busy：不強卸，等他離開再 `aos-unmount` 與 `aos-mount`。
  3. 換完當下就做 `progress-view next-reinstall` 的「換完看」，再告訴他換好了：驗換版是換版的一部分，不算正事，不留到明天。
- 跑起來的東西（kernel 的根、對話、信、log）就是活樹，在 `~/aos/run`，不在 `$AOS_HOME`；公司掛在哪、範本換版要重抄，原本寫在手冊第 0 節 `~/aos9/persist/company/handbook/README.md`（12-16 隨 persist 不在了）。
- 家機：12-15 晚換成新佈局，在 `~/aos`（home、run、mnt、mnt.ctl，12-17 起多 peer；活樹是 `run`：root kernel 底下 repo-aos、它底下 main；沒有 persist、user 信箱；各是什麼見 [aos-teams/06「現況」](../dispatch/aos-teams/06-公司WSL活樹與任務書硬規則/01-現況.md#現況)）。殼設定（`~/.zshrc`）設 `AOS_HOME`，`aos`、`aos-boot`、`aos-shutdown`、`aos-mount` 是 alias（後三個帶好 `~/aos/run`），沒把 `$AOS_HOME/bin` 放進 PATH。
- 公司那台：12-16 起也換成 `~/aos`（`AOS_HOME=~/aos/home`、根 `~/aos/run/root`；root 底下 repo-aos（底下 alt）、guanyu（底下 ops）；沒有 persist、user 信箱）；原本的 `~/aos9` 已不在，12-14 的舊樣子原本記在 `wf/ws/cmain/03-1214實況.md`（12-17 隨 `wf/ws` 刪了，看 git 歷史）。
