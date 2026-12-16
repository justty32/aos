這份是擴充 tools-call 的主線：當擴充的四件事，與 `tools call`、返回碼 4、跟一輪各跑各的、取消、誰能叫、事件與 id。

# tools-call：主線

← [tools-call](readme.md)

`ext`、原始碼夾的 meta 見 aos規範/base/ext；`ctl stop`、「停之前先回完手上的呼叫」見 aos規範/proc；kill 最多等幾秒見 aos規範/proc/kernel 的「kill 先讓它自己停」；`.sock`、`.in`／`.out` 見 aos規範/base/req。tools、叫工具、inputSchema、`AOS_AGENT_SELF`、cwd、「成敗看返回碼」、返回碼 3、`before_tool`、`tool` 事件、「被擋下時」、emit、`ctl cancel`、`ctl retry`、原始碼見 aos規範/agent。下面的 X 是一隻 agent 的根基。

## 當擴充

### 誰能帶 tools-call

一隻 agent 的 agent 這一級能帶 tools-call（`X agent ext`），沒有別的前提。

### tools-call 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `tools-call`。
- 跑著時 `X agent ext add tools-call` 當場帶上。
- `X agent ext rm tools-call` 當場拿掉：之後不收 `tools call`；正在跑的那幾次照樣做完。沒有要收的東西。

### tools-call 的東西在哪

收請求：`X agent tools call …`，是對 agent 的請求。沒有要存的東西。原始碼上沒有 call：原始碼只能看。

### X 停與再起時的 tools-call

`ctl stop` 時照 aos規範/proc 的「停之前先回完手上的呼叫」：開始停之後不收新的；正在跑的收掉那支工具，照「tools call 的返回碼」回 4、送完收尾再停（kernel kill 最多給 5 秒）。再起之後沒有要接著的。

## tools call

### tools call

`X agent tools call <名字>`：外面的人經它叫它的一支工具。參數 JSON 走 stdin，空的當 `{}`，原樣交給工具；`before_tool` 的 `-b` 改過，就交改過的。

- 跟模型叫的走同一條路：找工具 → 驗 inputSchema → `before_tool`（`-b` 能擋、能改參數）→ 執行 → `tool` 事件。一步不少，也不多。
- env、cwd、逾時都跟模型叫的一樣（`AOS_AGENT_SELF`、proc 的 cwd）；呼叫的人的 env、cwd 不帶。
- 只能叫 `tools add` 進來的，名字照 `tools ls` 印的。

### tools call 的返回碼

- 0：工具跑了，它回 0。stdout 就是工具的 stdout，原樣，不加東西。
- 4：工具跑了，但失敗（它回非 0、逾時、跑到一半被收掉）。stdout 是工具已經印的；是 agent 收掉的，後面另起一行用英文說明。可能已經做了一部分，要不要再送看那支工具。
- 其他非 0：工具沒跑（沒有這支、參數不是 JSON 物件、驗不過、被 hook 擋）。stdout 用英文說明原因；被擋的寫出是哪個 hook，後面接它的理由。可以再送。

agent 說驗不過、被擋時把理由當結果回給模型的：外面叫的不回給模型，回給呼叫的人，返回碼照這條。

### 返回碼 4

agent 的「成敗看返回碼」多一種：返回碼 4 只用在 tools call，工具跑了但失敗，可能已經做了一部分。那條的「其他非 0：沒收下或沒做，要的話可以再送一次」指 3、4 以外。

### 跟一輪各跑各的

tools call 跟它自己的一輪各跑各的：不等它閒，busy、paused 時照樣叫得到，同時可以有好幾個。

不進 history，不算進 `done` 的 `"tools"`，status 不變。`ctl cancel`、`ctl retry` 只管它自己的輪，不碰外面叫的。

### 取消 tools call

走 `.sock` 的，呼叫的人在回覆收完之前把連線整個關掉，agent 就收掉那支工具，照樣發 `tool` 事件。只關寫的那一半（stdin 送完）不算。走 `.in`／`.out` 的取消不了。

### 誰能叫 tools call

誰能對它 say，誰就能 call，同 agent 的 emit。

### 外面叫的事件與 id

`before_tool`、`tool` 的事件：模型叫的與外面叫的，事件長得一樣，不分是誰叫的。

外面叫的，id 由 agent 自己編，外面叫的之間不重複。建議避開這隻 agent 正在跑的工具呼叫的 id（模型叫的、外面叫的都算）；只是建議，撞了不算錯。
