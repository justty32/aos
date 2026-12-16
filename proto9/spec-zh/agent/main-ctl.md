這份是 agent 規範的主線（ctl、status、history）：agent 自己的控制與狀態，對話紀錄與系統提示。

# agent：主線（ctl、status、history）

← [agent](readme.md)

proc 的 `ctl`、`state`、`ctl pause` 見 aos規範/proc；start、wake 見 aos規範/proc/kernel。一輪、返回碼 3、listen 見 [main.md](main.md)；沒問成見 [main-llm.md](main-llm.md)。下面的 X 是一隻跑著的 agent 的根基。

## agent ctl

### agent ctl 跟 proc 的 ctl 各管各的

`X agent ctl`：agent 自己的控制，跟 proc 的 `X ctl` 各管各的。`X ctl stop` 照樣是 proc 的；`X agent ctl` 沒有 stop。

下面幾個跑著時才用得到。把停掉的叫起來（start、wake）要碰 kernel，見 aos規範/proc/kernel 的「start」「sleep 與 wake」。

### ctl pause

`ctl pause`：在兩步之間停住，它還活著。改 history 前先 pause 就安全。

`-t S`（`--timeout S`）：最多等 S 秒，不給就不設上限。逾時返回碼 3：pause 的要求照留，之後照樣停住；stdout 用英文說明。

### ctl resume

`ctl resume`：從 pause 停住的地方接著做。

### ctl cancel

`ctl cancel` 不給 id：全丟。

- 正在做的這一輪：丟掉，回去等下一句。這一輪寫進 history 的全部拿掉，包括觸發這一輪的那幾句話，等於這一輪沒發生過。
- 這一輪已經停下（沒問成）時：丟掉停著的那幾句，從 history 拿掉。

### ctl cancel <id>

`ctl cancel <id>`：只丟停著的那一句，從 history 拿掉；其他停著的照留。

那句不是停著的（在正在跑的這一輪裡、還在排隊、已經答完，或沒有這個 id）：返回碼非 0，stdout 用英文說明。正在跑的那一輪要丟，用不給 id 的 `ctl cancel`。

### 被丟掉的話

被丟掉的話，`listen` 返回碼 1，stdout 是 `cancelled …`。

### ctl retry

`X agent ctl retry [<id>]`：重跑停著的輪。停著的輪是沒問成而停下的輪。

- 給 id：只重跑含那一句的那一輪。不給：全部，照停下的先後。
- 它正在跑別的輪時，排在那一輪後面、還沒收進來的話前面。重跑的那一輪不收新的話，新的話等下一輪。
- 返回碼 0 表示排上了，不等做完；答案照舊用 `listen <id>` 拿。
- 沒有停著的輪，或那個 id 不在停著的輪裡（沒有這個 id、還在排隊、正在跑、已經答完）：返回碼非 0，stdout 用英文說明。

### X ctl pause 不是 agent ctl pause

proc 的 `X ctl pause`、`X ctl resume`（可選）跟 `X agent ctl pause`、`X agent ctl resume` 是不同的東西。agent 不做前兩個：返回碼 2（叫法不對），不做任何事，stdout 一行英文（例子見細項）。

- 要停住 agent 的那一輪，用 `X agent ctl pause`。
- `X agent ctl pause` 停住的是 agent 的那一輪，不是 proc 的 pause：`X/state` 不因它改；paused 看 `X agent status`。

## status

### agent status

`X agent status`（＝`X agent state`）：agent 自己的狀態，跟 proc 的 `X/state` 各管各的。第一行是 `idle`、`busy`、`paused`、`stopping` 其中一個；後面怎麼寫不管。

agent 結束了（停完、被收掉）就跟 `X/state` 一起拿掉擺成檔的 `X/agent/status`。所以對結束了的 agent 叫 `X agent status` 叫不到，返回碼非 0。

### agent 的指令不往 stderr 印

agent 的指令一律不往 stderr 印東西：stderr 預設跟 stdout 混在一起，會混進答案。警告寫進 status 第二行之後；失敗的原因照「成敗看返回碼」寫在 stdout。

## history 與 system

### history

`X agent history`：它的對話。

- `ls`：一則一行（行號、角色、內容），行號從 1 算。
- `append`：在最後加一則，內容走 stdin，`--role` 指定角色（預設 user）。
- `rm <範圍>`：刪掉一段。
- `set <行號>`：換掉那一則，新內容走 stdin。換上去的是純文字。
- `summarize <範圍>`：把一段換成一則，內容走 stdin。

`ls` 的範圍、截字、`-j`、工具呼叫怎麼顯示見細項。

### history 被改時

被 `rm`、`set`、`summarize` 換掉的內容不留。它跑著時對話被改，從它下一次問模型起生效；改到一半接不上，自己處理。

### system

`X agent system`：它的系統提示文字，跟 history 放在一起。

- `X agent system`：印出來。
- `X agent system set`：整份換掉，新內容走 stdin。跑著時被改，同樣從它下一次問模型起生效。
