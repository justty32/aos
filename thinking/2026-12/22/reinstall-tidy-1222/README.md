線 reinstall-tidy-1222：對過兩台安裝與公司活樹（唯讀），「等換版」的程式兩台都裝了、公司該看的都過；進度刪五條（含 audit-tails：他 12-22 裁 abstract socket 選 A）、縮六條，剩的只有窗口的幾個活樹動作。

# reinstall-tidy-1222

← [日索引](../README.md)

- 起因：進度 `next-reinstall` 自 12-20 越長越多，另有十條寫「等換版」。他 12-22「都派出去」，alt 派本線整理。
- 安裝：公司 12-22 08:08 裝 `5770aa8e0`（`~/aos/home/doc/installed-from`，dirty no）；家機 12-21 19:11 裝 `57bd13459`。
- 程式：各條列的 commit 逐一 `git merge-base --is-ancestor`，全是 `5770aa8e0` 的祖先；`57bd13459` 只缺 `cf583838b`（decl-exec-1221，規範）與 `0cd336bb4`（chores-move-1221，文件），兩筆都寫「換完不必另看」。`5770aa8e0..HEAD` 的 proto9 只有文件與規範。
- 怎麼查：公司活樹全用唯讀指令（`kernel ls`、`agent llm`、`agent status`、`agent timer ls`、`agent hook ls`、`eca peek status`、`llm presets`、`aos help`、讀檔）；沒寫、沒 exec／kill、沒寄信、沒叫模型。家機只看 HANDOFF 與 aos-private 的 git。

## 各條：之前 → 之後

| 條 | 之前 | 之後 | 憑據（公司活樹，12-22 08:50 前後） |
|---|---|---|---|
| `llm-kernel-tails` | 等換版看 presets 第四欄 | 刪 | `llm-proxy/llm presets` 每行四欄（about 在） |
| `decl-require` | 等換版：aos decl 退 2、bin 沒 aos-decl-check／aos-inst | 刪 | `aos decl` 印 unknown subcommand、退 2；`$AOS_HOME/bin` 沒那兩支 |
| `agent-clear` | 等換版 | 刪 | `help agent` 有 clear、listen 不給 id；`help agent history` 有 `rm <range> \| --all`、summarize 寫不叫模型 |
| `compact-fix` | 換完看 compacting 行、wca 警告；中文規範 | 刪 | 程式在安裝（`agent_state.py` 有 `compacting:`）；那行只在 compact 跑時出現，不必專門看；中文頁不進 repo，要時他跑 spec-zh |
| `next-reinstall` | 22 條 what、10 條 next、(1)～(14) 換完看 | 縮成三件剩的 | 見下節 |
| `llm-iface-3` | 等換版 | 縮：只剩 proto9/README.md 的 src 清單補 fsm-image-gen、status-pictures 第 3 步可接 | `$AOS_HOME/lib/llm/openai-image-gen`、`src/fsm-image-gen` 在；lib/llm/README、handbook/source.md、docs/modules.md 已補 |
| `aspect-build` | 「提示字沒實打，未驗證」 | 那句改成驗過 | `aos req …/llm-proxy/eca` 照舊退回並多一行「is the eca aspect of … aos req … eca」 |
| `ns-blockers` | 1、3 等換版 | 標題拿掉等換版 | ada71a8f8 兩台都裝了；公司沒有用 --ns 的 proc，spec-translator 在家機 |
| `audit-tails` | 小尾巴等換版；abstract socket 待他裁 | 刪 | audit-tails2-1221 五筆都在兩台安裝裡；abstract socket 他 12-22 在 alt 畫面裁「abstract socket 選 A，結掉」（audit-tails2-1221/abstract-socket.md 的 A：不動，規範的界線照舊，只有 net:"off" 擋 abstract socket）；其他沒有還開著的 |
| `webchat-pageerr-1221` | 等載入 0.3.13 與換版重起 W | 縮：W 已用新碼與 gap 5（08:08 隨換版重起）；剩 W、test 帶 --log 重起，與他載入 0.3.13 | `kernel ls` W、test 沒有 log 欄；conf.json gap 5；W status「offline / no tab has polled since W started」 |
| `chores-live` | 等窗口換 | 縮：兩台都換好，剩跑一週看 | 公司 chores 的 target 是 `aos-private/chores-wsl`、三個鐘（morning 08:00、wrapup 16:30、scratch 7d）與 timer_failed hook mail-window 都在；家機 HANDOFF 記 12-21 晚換好 |

`next-reinstall` 的 (1)～(14) 在公司：(2) alt、butler 的 peek status 有 `a2a: on`，從 `~/aos/mnt/repo-aos/alt` 打 `aos call eca peek status` 也對；(3)(8) 全部 proc running、沒有 timer 警告，log 只有正常的 restored；(5) chores 的 hook 帶在 chores-wsl 夾裡；(6)(13) aos-private 已套（2d1b089、5225eb9）；(9) eca-kernel limits claude 10、agy 3；(10) 每隻 eca 的 llm 行都有 `--eca-kernel`；(11) 沒有一隻帶 `--from`；(12) 每隻的 `agent/mail/.exec` 是 `#!/bin/sh` 小程式；沒有剩下的 `X/.decl`；peer-manjaro 的 root 裡 stub 都是小程式、沒有連結。(1)(4)(7) 作廢。家機的 (1)～(14) HANDOFF 記 12-21 晚做完。

## 還要活樹動作的（窗口）

- 公司（alt）：webchats-maigpt 的 W 與 test 帶 `--log` 重起（webchat-pageerr-1221）。另外 W 現在 offline、換版後沒分頁輪詢過：他得開著 MaiGPT 分頁（並載入 0.3.13）。
- 家機（main）：peer-comp-wsl 的 a2a、timer 抽看（12-21 晚留下的）。
- 公司（可不做）：`aos-peer-setup` 重跑才會把 `~/aos/peer/.src/eca-peer-manjaro` 與 `peer-manjaro/peer/.exec` 的絕對連結換成小程式；現在照常能用。

## 看到的問題

- qwen4 兩則訊息（m4、m5）停在 llm-local 上游 ConnectionResetError；不是本線的事（llm-local）。
- 進度 `eca-kernel` 寫「剩活樹哪幾隻寫上 K，要他說」，但兩台每隻 eca 都已寫上；不在本線清單，沒改，給窗口看。
