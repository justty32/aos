這份是 llm kernel 規範的支線「as-llm」：X 這一級多帶一個 llm 領域；同一個物件於是也是一個 llm kernel，跟它原本是的東西並排；細項在檔尾。

# kernel：as-llm

← [kernel](readme.md)

agent、它的 timer 與 `started` 見 aos規範/agent；`ext`、平級領域、原始碼夾的 meta、「當場帶上：add」「當場拿掉：rm」「本體裡的清單」見 aos規範/base/ext；「不認得的呼叫」見 aos規範/proc。下面的 X 是帶著它的本體；主線的 L 在這裡就是 X。

## 帶法

llm 是 X 這一級的平級領域（見 aos規範/base/ext 的「每一級各管自己底下的」），不是 agent 的擴充。X 是一個物件，兩個領域都有：是 agent，也是 llm kernel。agent 帶得動；一次性的 agent 帶不動（它沒有根基）。

- 原始碼夾的最上層 meta 列了 `llm`，就一開始帶。
- 跑著時 `X ext add llm` 當場帶上（見 aos規範/base/ext 的「當場帶上：add」），不重起。
- 帶上就是 llm kernel 起來：這時讀它的模型名單（見 [impl/main.md](impl/main.md) 的「模型名單」）。讀不到名單時 `add` 失敗、說原因、什麼都不登記。

## 歸 X 的

X 收 `X llm …` 與 `X/llm/.sock`，字、檔、返回碼都跟自己一隻 proc 的 llm kernel 一樣。它的檔在 `X/llm/` 底下。

- `X/llm` 是 X 的 llm 面向夾：開 `X/llm/.sock`，沒有 `X/llm/.exec`；拿掉時 `X/llm/.sock` 跟著拿掉（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。
- `X state`、`X ctl stop` 歸 X 這個物件，不歸 llm 領域，也不歸 agent 領域。停 X，llm kernel 跟著停。
- `llm status` 與 `X/llm/status` 照舊是 llm kernel 自己的（見主線「llm status」），不說 agent 是不是正在跑一輪（`X agent status`）。
- X 只有一份 log。llm kernel 寫的行以 `llm:` 開頭（見主線「llm kernel 的 log」），跟帶上的 kernel 寫的行以 `kernel:` 開頭一樣（aos規範/proc/kernel/log）。
- X 自己用的模型（`X agent llm`）與 X 當 llm kernel（`X llm …`）互不影響。
- agent 正在跑一輪時 llm kernel 照樣答，X 自己那一輪對 X 下的請求也是。

## 停與起

X 記著自己帶 llm（見 aos規範/base/ext 的「本體裡的清單」）。停了再起，照舊帶上，不用再 `add`。

- X 停時（`ctl stop`、被 kernel `kill`、被 `sleep`）：先停 timer，再照主線「llm kernel 停時」停 llm kernel，再做 agent 自己的收尾。
- X 起來時：llm kernel 讀名單、能答了，才發 `started`。
- 起來時讀不到名單：X 不帶 llm 照跑，一條提醒（在 `X agent status` 與 log），llm 不登記。

## 拿掉

跑著時 `X ext rm llm` 當場拿掉（見 aos規範/base/ext 的「當場拿掉：rm」），不重起。做的就是主線「llm kernel 停時」：排著的與新來的回 `stopping`、返回碼 1，在送的送完。然後 `X/llm/.sock` 與 `X/llm/status` 拿掉。

- `X/llm/`（名單或它的連結、hook、流水帳、停線狀態）留著，不刪。
- agent 照跑；它的對話與信箱不受影響。
- 再 `X ext add llm`，llm kernel 再起來一次：名單重讀，流水帳接著記。
- 停線狀態跨過 `ext rm llm` 與 `ext add llm` 留著，跟重起一樣（見 [queue.md](queue.md) 的「停線跨重起」）；號碼從 1 重來。
- 跑著時要換名單，就拿掉再帶上。

## X 沒帶 llm

X 在跑、但沒帶 llm：從沒帶過，或拿掉了、在送的也送完了。這時 `X llm …` 是不認得的呼叫：返回碼 2，什麼都不做（見 aos規範/proc 的「不認得的呼叫」）。stdout 說 X 沒帶 llm，`X ext add llm` 可以帶上。

## 告訴誰

X 也具備 agent 時，llm kernel 這條線出狀況，就對 X 自己說；X 沒有 agent 時，只記在 log。標準的怎麼說、還告訴誰，見 [impl/notify.md](impl/notify.md) 的「通知誰」。

## 自己的模型不走這條線

X 自己用的模型（`X agent llm`）不能指到 X 自己。

## 不為省錢停它

帶著 llm 的物件不為了省錢、也不因為它的 agent 閒著而被停或被 sleep：停 X 就是停了所有叫它的人的線。要停之前先看 `X llm queue`。

## 細項

### 帶法

前一次 `X ext rm llm` 還在等在送的送完時來了 `X ext add llm`，它等幾秒。到時還沒完，`add` 失敗並說明；`X llm queue` 看得到是哪幾個。

### 停與起

kernel 的 `kill` 照主線「llm kernel 停時」，最多幾秒就切斷在送的。它們照樣回 `stopping`、返回碼 1。

### 拿掉

在送的還沒送完之前，X 照樣答 `X llm …`：`llm call` 回 `stopping`、返回碼 1，其他的字照常答。

### 自己的模型不走這條線

X 自己的模型要是經過 X，X 想事情就得走自己這條線。線一停，X 的模型跟著停，X 裡面沒有東西能把它再開起來。
