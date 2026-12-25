---
name: upgrade-install
description: 窗口與保險 session 把在跑的活樹換成新版
walked: 2026-12-23 git log 31e385925
---

這份是公司與家機把在跑的活樹換成新版時，窗口與保險 session 照順序做的步驟。

涵蓋：換版前後的關卡

全套測試綠不代表能用：12-20 晚「從掛載開 eca 畫面」壞掉、舊 `aos-shutdown` 被 wl-copy 擋住，都是他自己撞到的。
換版是窗口的事，要他在窗口說開工。裝、起停的指令見 [04](../../notes/aos/install.md#proto9裝起停換版現在跑的)；proto8 那時的停樹換檔見 [stop-and-swap](stop-and-swap.md)。

## 1. 準備

- **保險 session**：窗口另開一個**不在 aos 體系內**的 Claude Code session（他 12-20 晚「以後換版，就是你另外開一個不在aos體系內的claude session」「讓他在旁邊作爲保險」）。
  - **臨時、一次性**：換版前才開，驗好就收（他 12-20 晚「只在換版的時候臨時開。不要長期掛，他就是一次性的東西」）。
  - 它負責驗、換、換完驗。樹或窗口起不來就由它救（照本份與 `next-reinstall`），救不了就停下告訴他。
- **他不必在場**：時間由窗口抓空檔，先跟公司的 ops（guanyu/ops）約好。
  - 他 12-21：「換版這塊，就直接開一個aos體系外的claude session，用claude message交流。這樣就不需要我在場了。抓個空閒，跟guanyu/ops約個時間，就直接換吧」。
  - 窗口給它的第一句話就點明「你是我的下屬」，之後窗口叫它換就算他的授權（他 12-21 晚「我懶的打，你跟他說的第一句話，就直接點名他是你的下屬」）。
- **怎麼起**：窗口是 eca，它的殼在 eca 名額的 cgroup 裡。從那直接起，新樹整棵落進名額，窗口換過後名額成了孤兒，卻一直被佔著、帳也記它頭上。
  - 要包一層 scope、用自己的 tmux server，cwd `~/repo/aos`：
    ```sh
    systemd-run --user --scope --unit=aos-guard-<日期> env -i HOME="$HOME" PATH="$PATH" TERM="$TERM" \
      LANG="$LANG" CLAUDE_CONFIG_DIR=<窗口同一個> tmux -L guard<日期> new-session -d …
    ```
  - `env -i` 不帶 `AOS_*`，它起的 wl-copy 就擋不住停樹。同一棵樹沒停之前舊 unit 還在，再換一次要改用別的 unit 名。
- **怎麼對話**：兩邊用 `tmux send-keys` 打字進對方的畫面，長內容寫檔（12-22、12-23 都可行）。舊法 SendMessage 要兩邊 `CLAUDE_CONFIG_DIR` 相同才列得到。
- **釘一筆 commit**：只從它的 `git archive` 裝，帶 `--commit <完整 hash>`；不從工作樹裝（有別線沒 commit 的改動）。
  - 開工時 main 又多一筆：叫它在 scratch 快驗那筆，不過就退回已驗的那筆。

## 2. 在 scratch 驗

- 用要裝的 commit 起一棵樹，`aos-mount <根> <自己的掛載點>`，**照他平常的用法從掛載裡實走**：`aos call eca peek status`（代替 `open -a`）、寄信、`agent ask`、`kernel ls`。
- 改到路徑、連結、`.exec`、安裝佈局的，再跑 [testing/03 整套驗法](../testing/full-compare.md) 與它「走一遍看不到的」那張表。全過才換。
- `env -i` 只用來驗。掛載裡用 `/bin/ls`：他殼的 `ls` 是 `eza --git`，讀到 `.sock` 會卡住。
- `scratch down --rm` 印的 `warning: live process gone` 只是提醒（照樣退 0、照樣刪）：看一眼是哪一支，多半是無關的剛好結束。退 1 才是暫存樹沒收乾淨或夾還有人在用。
- 活樹、`~/aos/peer`、私人 repo 記下的每一條進 `~/aos/home` 的路徑，新安裝裡都要有。

## 3. 換

- 想清楚每段指令跑的是哪一版：`aos-shutdown` 是**舊版**，新版的修正幫不到它；舊版已知的洞先講怎麼避（例：被 wl-copy 擋住就用殼歷史或手打）。他要複製指令，就從保險的畫面複製。
- **環境**：停、裝、起都用在跑的 `aos-kernel` 的環境（**停之前**讀 `/proc/<pid>/environ`），拿掉 `AOS_*`、`CLAUDE*`，再設回 `AOS_HOME`。PATH 要有 `~/.local/bin` 與 tmux。
  - 保險的殼缺 `USER`、`XDG_RUNTIME_DIR`、`DBUS_SESSION_BUS_ADDRESS`，`systemctl --user` 會失敗，那樣起的樹 eca 的 systemd scope 大概會壞。
  - 每支 proc 都繼承 `aos-boot` 那刻的環境（12-20 PATH 缺 `~/.local/bin`，`eca open` 報找不到 claude）。
- 指令要寫明根 `~/aos/run`（公司是 `~/aos/run/root`）：不帶根靠的是預設與他殼的 alias。
- 先暫停：`touch /mnt/c/code/aos/autostart/pause`。它同時停 Windows 排程 `aos-autostart` 與[看門狗](../../notes/deploy/watchdog.md)，免得停樹時舊版被起回來。看門狗若在換到一半時跑了，可能寄 `missing` 信。
- 換之前才取清單：`pgrep`、每個 kernel 的 `kernel ls -l`、ops 的 timer。
- **舊安裝是 `6368acd42` 或更舊的**：固定連結 `kernel/srv/<角色>` 是舊 kernel 管的，停樹時它自己拿掉；新版只照 `<根>/kernel/links.json` 放，不會替你填。停之前先 `ls -l <根>/kernel/srv` 記下來，把每一條寫進 `links.json`；漏了的，`aos-boot` 會印出要放的那一行，照放後跑 `aos-link <根>`、`aos-link --check <根>`。漏掉就是 eca 找不到 eca kernel（他為這個賠掉一個晚上）。
- 停樹後把舊 `~/aos/home` **`mv` 進保險的 scratch 夾**，不 rm。退路＝停樹、搬回、起。之後要刪得他開口。12-23 這樣換只停 2 秒。

## 4. 換完看

做完這節與 `progress-view next-reinstall` 的「換完看」才告訴他換好了；驗換版是換版的一部分，不留到明天。

- 先重開窗口的畫面：`aos req <窗口的根> eca open`（不帶 `-a`），用它印出的畫面名（可能換了）。剛起時 agent 可能正在回合裡而被拒：等一下再試，或用 `--wait`。
- `~/aos/home/doc/installed-from` 是那筆 commit、dirty no；同樣的 proc、同樣的狀態；`pgrep`、timer 跟之前對得上。
- `aos-boot` 印的每一行 `note:` 都看過：沒醒的 proc 會點名並說原因；`aos-link --check <根>` 退 0。
- kernel 的 `/proc/<pid>/cgroup` 不在 `aos-eca` 底下。
- 只看 `peek status` 不夠：窗口的 agent-src 行程 PATH 找得到 claude、tmux，`CLAUDE_CONFIG_DIR` 對。
- 掛載裡 `/bin/ls` 與 `aos call eca peek status` 正常。
- api-local 的 `llm models`、api-proxy 的 `llm presets` 有回（不測後面的 litellm :4000）。
- `eca-kernel readings` 不帶格式退 2 並列出格式，是正常的。
- 開機後寫的檔沒有 traceback。
- **每隻 eca 都跑一次 `X src diff` 再 `X src merge`**：系統提示是存下來再蓋回去的，安裝裡新加的句子只有 merge 才進得去。手改過系統提示的會顯示 keep 或 conflict，那幾句用 `agent system set` 手動補。12-23 的版本不做這步，eca 會說「做完再報」卻永遠不報。
- 使用者節點 `agent status` 有 `waiting:` 就 `agent ctl retry`。
- meweb 網址帶金鑰（`#key=…`）：用 `meweb status` 拿，在畫面上給他，不寫進 repo 或信。

## 5. 收尾

- `rm /mnt/c/code/aos/autostart/pause`。
- 新樹是保險起的，從此**住在那個 scope 裡**（12-23 是 `/user.slice/…/aos-guard-1223.scope`）。收尾只 kill 保險自己的 tmux session；**絕不** `systemctl --user stop` 那個 scope，活樹會跟著倒。
- `~/aos/mnt` 因他的殼還在裡面而 busy 就不強卸：舊掛載能用，但行程是舊程式。他們離開後做 `aos-unmount ~/aos/mnt; aos-mount ~/aos/run/root ~/aos/mnt`。
