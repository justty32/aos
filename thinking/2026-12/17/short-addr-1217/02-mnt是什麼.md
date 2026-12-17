這份講 `~/aos/mnt` 是什麼、路徑在那裡長怎樣、哪些指令拿它當位址行得通，以及沒掛時會怎樣。

# 02 mnt 是什麼

← [入口](README.md)｜上一份 [01-通知怎麼組的](01-通知怎麼組的.md)｜下一份 [03-方案](03-方案.md)

## 它是什麼

- `aos-mount [--view <view>] <root> [<掛載點>]`：程式在 `proto9/tool/p9ft/aos-mount`，裝好後在 `$AOS_HOME/bin/aos-mount`。它叫旁邊的 p9ft（FUSE），把一棵 kernel 樹攤平、唯讀掛起來。不在任何規範裡，是這份安裝自己的工具。
- 攤平：`root/kernel/procs/guanyu/kernel/procs/ops` 在掛載裡就是 `guanyu/ops`。每一隻一個夾，夾裡有子 proc 的夾，再加三樣：
  - `@real`：連到真的夾。
  - `@state`：真的 `state` 的唯讀副本，不在表示停了。
  - `.sock`：連到真的 `.sock`。
- `--view normal`（預設）是整棵樹。給介面名（`agent`、`eca`）就只留合那個介面的，不合的那隻拿掉、底下的往上提，撞名改叫 `名@上層`。所以只有 normal 的路徑能一對一換回真路徑。
- 沒給掛載點時掛在 `$XDG_RUNTIME_DIR/aos-mount/<root 名>-<view>`。卸載是 `fusermount3 -u <掛載點>`。

## 公司這台現在

- kernel 07:58 起（`~/aos/run/root`）。p9ft 08:11 起：`--root /home/guanyu/aos/run/root --view normal /home/guanyu/aos/mnt`。使用者說是他 boot 完手動掛的。
- aos-boot 不碰掛載；kernel 的環境變數裡只有 `AOS_HOME` 開頭的那個（今天看 `/proc/<pid>/environ`）。
- `~/aos/mnt` 頂層：`guanyu`、`llm-proxy`、`repo-aos`、`webchats-maigpt`，加 `@real`、`@state`、`.sock`。
- `~/aos/mnt/guanyu/ops/@real` 連到 `/home/guanyu/aos/run/root/kernel/procs/guanyu/kernel/procs/ops`。

## 路徑對照

| 寫法 | 例 | 能不能當位址 |
|---|---|---|
| 真路徑 | `/home/guanyu/aos/run/root/kernel/procs/guanyu/kernel/procs/ops` | 什麼都行 |
| 掛載路徑 | `/home/guanyu/aos/mnt/guanyu/ops` | `aos req` 可以；`mail send --to` 現在不行（見下），推薦做完後行 |
| 掛載路徑寫 `~` | `~/aos/mnt/guanyu/ops` | 殼會展開就行；但 `--from`、`--to` 只收 `/` 開頭（`proc/main-detail.md`「How absolute paths are recognized」），要先展開 |
| 短名 | `root/guanyu/ops` | 不行：不是絕對路徑；而且丟掉了 `/home/guanyu/aos/run` 這段，換不回來 |

注意：短名的頭一段是 `root`（第一個 `kernel/procs` 前面那段），掛載路徑沒有這段，因為掛載點本身就是 root。家機的 root 是 `~/aos/run`，短名會是 `run/…`。

## 今天實測（唯讀）

```
aos req ~/aos/mnt/guanyu/ops state          → running
aos req ~/aos/mnt/guanyu/ops src            → /home/guanyu/aos/home/src/eca-claude
aos req ~/aos/mnt/guanyu/ops agent status   → idle
```

行得通，因為 `aos req` 找位址時會跟著 `X/.sock` 這條連結（`proto9/lib/base/req/aosreq.py` 的 `find`）。

## 會失敗的

`mail send --to /home/guanyu/aos/mnt/guanyu/ops`：寄信是寄件那一側直接把信放進 `R/agent/mail/door/`（`proto9/lib/agent/mail/mailput.py` 的 `put_to`），而掛載裡沒有 `agent/`。現行的 `mailput.py` 第 80 行會回 `has no mail door (<路徑>/agent is not there): it does not look like an agent; not sent`。這份沒實際寄；[exec-real-1217](../exec-real-1217/README.md) 在暫存樹實測過，就是退 1、回這一句。

這條對沒有殼的 wca、fsm，和用 MCP `mail_send` 的 eca 是常見的路：窗口用 `agent say --from` 派工叫它寄回，或者信沒 `--keep` 已經讀掉、不能 `--re`，它就會拿畫面上的路徑直接 `mail_send(to=…)`。所以畫面上一旦印掛載路徑，`--to` 就得認得它（見 04「反方向」）。

## 沒掛、掛壞、在籠子裡

| 狀況 | 會怎樣 |
|---|---|
| 沒掛（重開機、卸了） | `~/aos/mnt` 是空夾，裡面沒有 `@real`。拿它當位址的 `aos req` 會找不到 |
| p9ft 死了沒卸 | 讀它回 `Transport endpoint is not connected`，很快就錯 |
| p9ft 卡住 | 讀它可能卡住。少見，但印字的地方要小心別被卡住（見 04） |
| `--ns` 關著、fs 預設 hidden | `~/aos/mnt` 不在「總是給」的清單（`proc/ns/main.md`）裡，看不到；`env` 有列表時，沒列的環境變數也不會給 |
| 另一棵樹（另一個 root、另一台） | 那棵不在這個掛載裡 |

所以印字時每次都要先確認：掛著、看得到、這隻在裡面。不成立就退回絕對路徑。
