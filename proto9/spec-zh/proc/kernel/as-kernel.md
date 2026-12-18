這份是 kernel 規範的支線「as-kernel」：X 這一級多帶一個 kernel 領域；帶了的 agent 也是一個 kernel，它起的子 agent 掛在它自己底下；細項在檔尾。

# kernel：as-kernel

← [kernel](readme.md)

agent 見 aos規範/agent；`ext`、平級領域、原始碼夾的 meta 見 aos規範/base/ext。下面的 X 是那隻 agent 的根基。

## 帶法

kernel 是 X 這一級的平級領域（見 aos規範/base/ext 的「每一級各管自己底下的」），不是 agent 的擴充。任何一級都能帶，沒有前提。

- 原始碼夾的最上層 meta 列了 `kernel`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），就一開始帶。
- 跑著時 `X ext add kernel` 當場帶上（見 aos規範/base/ext 的「當場帶上：add」），不重起。

帶了 kernel 的 agent，執行中的本體也合 kernel 規範：

- 收請求的路徑跟 kernel 一樣（見主線「在哪收請求」）。`X/kernel` 是 X 的 kernel 面向夾：開 `X/kernel/.sock`，沒有 `X/kernel/.exec`；拿掉時 `X/kernel/.sock` 跟著拿掉（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。
- 它起的子 agent（或任何 proc）掛在 `X/kernel/procs/<proc id>`，也就是 `$AOS_AGENT_SELF/kernel/procs/<proc id>`。
- 它起的 proc 拿到的 `AOS_KERNEL` 就是它自己的根基。
- agent 停時，它起的一起停。這就是主線「kernel 停時與再起時」的 kernel 停時：還在跑的收掉、記 `sleeping`，agent 再起時叫醒。

## 停與再起的順序多一步

agent 規範的停與再起順序，各多一步：

- agent 停時（`ctl stop`、被 kernel `kill`、被 `sleep`）：先停 timer，再照「帶法」停它起的 proc。
- 再起時的順序：能收話、叫醒它起的 proc、發 `started`、開 timer。所以 `started` 在它起的 proc 叫醒之後才發。

## 拿掉

跑著時 `X ext rm kernel` 當場拿掉（見 aos規範/base/ext 的「當場拿掉：rm」），不重起，agent 照跑。

- 做的就是主線「kernel 停時與再起時」的 kernel 停時：不再收 kernel 的請求；它起的、還在跑的 proc 一起收掉、記 `sleeping`。
- `X/kernel/`（名單與每隻 proc 的本體）留著不刪。add 進來的 proc 不受影響。
- 再 `X ext add kernel` 帶回來，就是 kernel 再起時：名單照舊，記 `sleeping` 的自動叫醒，`stopped` 的照舊停著。

## 它起的 proc 一樣收拾

帶了 kernel 領域的 agent 也是 kernel：它起的 proc 一樣照主線「proc 結束時收拾」「add 進來的不收拾」「kernel 自己沒來得及收就死了」收。

## 細項

### 帶法

名單存檔的開關（見支線 [registry.md](registry.md)）在 `X/kernel/conf.json`。它在 agent 的 kernel 那部分做出來時讀：帶著 kernel 起來時，或跑著時第一次 `X ext add kernel`。

關掉時（寫 `{"registry": "off"}`）：agent 再起後不認得它以前起的 proc，一隻也不叫醒。它們的本體夾照留在 `X/kernel/procs/` 底下。

### 停與再起的順序多一步

整個停照 aos規範/proc 的「停之前先回完手上的呼叫」與主線「kill 先讓它自己停」：收它起的每一隻最多等 5 秒，那一隻本身也是 kernel 時照那條多等。它自己本身也是 kernel，被收時照同一條多等，不限 5 秒。

### 拿掉

- 收法照主線「kill 先讓它自己停」，所以 `X ext rm kernel` 最多要等 5 秒多；它起的 proc 本身也是 kernel 時照那條多等。
- 拿掉之後它叫工具，拿到的 `AOS_KERNEL` 回到管它的那個 kernel（它起來時拿到的，見主線「AOS_KERNEL」）；沒有就不給。
- 拿掉之後停了再起：沒帶 kernel，`X/kernel/` 照樣留著，裡面的不叫醒。哪一次再帶上 kernel 才叫醒。

名單存檔關掉時（見支線 [registry.md](registry.md)）：

- 同一次跑著時 `rm` 再 `add` 回來：名單在記憶體裡照舊，記 `sleeping` 的照樣叫醒。
- 拿掉之後 agent 停了再起，再帶上 kernel 時：名單是空的，以前的一隻也不叫醒。
