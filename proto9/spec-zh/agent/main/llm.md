這份是 agent 規範的主線（llm、tools、cwd）：它用的模型怎麼設、怎麼問、沒問成時怎樣，它能用的工具，與它在哪個 cwd 跑東西。

# agent：主線（llm、tools、cwd）

← [agent](../readme.md)

llm 的「stdin」「stdout」「返回碼」「回覆可以多帶別的鍵」見 aos規範/llm，llm kernel 見 aos規範/llm/kernel；exec、「檔名與找法」見 aos規範/base；「之後要跑的程式」「帶 $ 的字」「登記的一律是跑」見 aos規範/base/req；cwd、「絕對路徑怎麼認」見 aos規範/proc；tooldef 見 aos規範/llm 的支線 tooldef。一輪、返回碼 3、ask、chat、listen 見 [main.md](main.md)；ctl retry、status 見 [ctl.md](ctl.md)。下面的 X 是一隻跑著的 agent 的根基。

## 模型

### llm

`X agent llm`：它用的模型，照 aos規範/llm。

- `X agent llm`：印出現在用的 llm（路徑與帶的參數）。
- `X agent llm set <路徑> [參數與修正...]`：換一個；後面的參數一起記下，每次呼叫都帶上。換 model、effort 就是同一個路徑換參數。

`<路徑> [參數與修正...]` 是要跑的程式與每次都帶上的參數，照 aos規範/base/req 的「之後要跑的程式」寫。每次問模型，就跑一次 `<路徑> [參數...]`（exec）。

- `set` 自己沒有旗標：`<路徑>` 後面全部是參數，不用寫 `--`。在 `<路徑>` 前面寫了 `--` 也收。
- 要對收請求的 llm（例如 llm kernel）發請求，就登記一支會發請求的程式（例子見細項）。
- `<路徑>` 只收絕對路徑（照 aos規範/proc 的「絕對路徑怎麼認」認），或「帶 $ 的字」裡會換的字。

### 呼叫 llm

呼叫 llm 時的 stdin、stdout、返回碼，照 aos規範/llm 的「stdin」「stdout」「返回碼」。

### 沒問成

沒問成：這次呼叫 llm 沒拿到能用的回覆，例如 llm 回非 0、回覆讀不懂、llm 跑不起來。

- 這一輪停下、回到 idle，觸發的那幾句留在 history 裡，下次有人說話時一起送。
- `listen` 那幾句會一直等到被答到。

### 沒問成時的 ask

正在 ask 的人不乾等：ask 碰到這一輪沒問成，馬上以返回碼 3 結束（已收下，不要重送）。stdout 用英文寫原因，說明這句還留著、下一輪會一起答、之後可以 `listen <id>`，最後一行是這句的 id（細項）。`listen` 照樣一直等。

ask 加 `-k`（`--keep-waiting`）就不馬上結束：照樣等到被答到或 `-t` 逾時。

### 沒問成時的 chat

正在 chat 的人也不乾等：chat 碰到這一輪沒問成，印一行 `(llm failed: <原因>)`，接著讀下一句。下一句送出時，停下的那句跟著一起送，共用一個回答。

chat 加 `-k`（`--keep-waiting`）就照樣等，同 ask。

### llm 回覆多帶的鍵

llm 的回覆可以多帶別的鍵（見 aos規範/llm 的「回覆可以多帶別的鍵」）。回覆裡 agent 不認得的鍵一律不理，不算錯。

### 不自動重試

agent 不自動重試問模型。沒問成照「沒問成」：這一輪停下，等下一句話來時一起送，或有人叫 `ctl retry`。

agent 本身不分 llm 回的是哪一種非 0（例如接 llm kernel 時的 1 與 5）：那一輪照「沒問成」停下，下一句話來時照樣一起再送。

## 工具

### tools

`X agent tools`：它能用的工具。工具就是函數，註冊工具就是註冊函數。

- `add [--] <target> [argv...]`：加一支。名字取自 tooldef 的 name，撞名就失敗；要換名用 `--name N`。記的是 target 的路徑，不複製。`<target> [argv...]` 照 aos規範/base/req 的「之後要跑的程式」寫；要帶 argv，就在 target 前面寫 `--`。
- `rm <名字>`：拿掉。
- `ls`：一行一支（名字 TAB 說明）。
- `get <名字>`：印那份 tooldef。

`add` 的條件與 `--desc` 見細項。

### 叫工具

叫工具就是跑一次 `<target> [argv...]`（exec）。要發請求的工具，登記一支會發請求的程式，例如 `aos req`（見 aos規範/base/req 的「登記的一律是跑」）。

- 叫之前，先拿 inputSchema 驗參數；驗不過，把錯誤當這次的結果回給模型，不執行。
- 叫工具時，env 多一個 `AOS_AGENT_SELF`，值是這隻的根基（絕對路徑）。工具要回頭找它就用這個。這是 agent 規範自己加的，不是 exec 的預設。
- 呼叫 llm 時，stdin 的 tools 就是各支的 tooldef。

### tools ls -j

`tools ls -j`：一行一份 tooldef 的 JSON，就是送給模型的那份：name 是登記的名字，description 是 `--desc` 蓋過的。讀不到的那支不列，警告寫進 status。

## cwd

### agent 沒有自己的 cwd

agent 沒有自己的 cwd。`X cwd`、`X cwd set <絕對路徑>` 就是 aos規範/proc 的 cwd，是 proc 的子指令，不在 agent 子領域裡；agent 是一個 proc，所以收。

- 起來時的 cwd：kernel exec 給了 `--cwd` 就用它；沒給，是本體夾（見 aos規範/proc/kernel 的「exec --cwd」）。agent 不另定，也不看原始碼。
- agent 跑（exec）的工具、hook、llm，都在它這個 proc 的 cwd 跑。

### agent 自身靠 AOS_AGENT_SELF

agent 自身（它的本體）靠 `AOS_AGENT_SELF` 找（見「叫工具」），不靠 cwd。工具執行的所在是 proc 的 cwd，agent 自身是 `AOS_AGENT_SELF`。
