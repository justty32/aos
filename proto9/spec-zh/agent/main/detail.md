這份是 agent 規範主線的細項：話跟旗標怎麼分、各處英文說明的例子、返回碼 3 的清單、history ls 的格式、llm set 與 tools add 的邊角；每一節的標題就是主線那一條的標題。

# agent：細項

← [agent](../readme.md)

## say

話寫在 argv 後面時，話跟旗標這樣分：

- 從第一個不是旗標的字起算話，好幾個字用空白接回一句。
- 話後面又碰到 `-` 開頭的字，就當旗標讀（帶值的旗標吃掉後面那個字當值），其餘不是旗標的字都是話。例：`X agent ask hi -t 5`，話是 `hi`，`-t 5` 是旗標。旗標寫在話前面也一樣。

話裡要有 `-` 開頭的字：

- 整句加引號成一個參數：`X agent ask "fix the -t bug"`，一個參數裡面的 `-t` 不算旗標。走 `.sock`、`.in`／`.out` 時，發起端照 aos規範/base/req 的「轉發 argv」把引號加回去。
- 或在話前面寫 `--`：`X agent ask -- fix the -t bug`，`--` 之後全算話。

## ask 等太久

還沒收進去、自動退回的，stdout 例如：

```
ask timed out after 600s. The message (id 42) had not been taken in yet, so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still want an answer.
```

已經收進這一輪、退不了的，stdout 例如：

```
ask timed out after 600s. The message (id 42) was already taken into the current round, so it could not be withdrawn: the agent may still answer it. Use "X agent listen 42" to get the answer later.
42
```

## 返回碼 3 只用在寫明的地方

返回碼 3 只用在這幾處：

- ask：沒問成（主線「沒問成時的 ask」，含支線 [../hook.md](../hook.md) 的被 before_llm 擋下）、「ask 等太久」的退不了、llm 回 3（支線 [../park.md](../park.md)）、「被停時的 ask」。
- chat：最後一句停在沒問成的那輪（含支線 [../park.md](../park.md) 的擱著）、「被停時的 chat」。
- `ctl pause -t` 逾時。

## X ctl pause 不是 agent ctl pause

stdout 那行英文例如：

```
ctl pause is not supported by this agent; "agent ctl pause" is a different thing
```

## history

`ls`：

- 預設印最後 20 則；`-a` 全部、`-n K` 最後 K 則，或給範圍 `N`、`A-B`、`A-`。
- 太長的一則截到 200 字；`-l` 不截。
- `-j` 輸出 JSON，一則的格式照 aos規範/llm 的「stdin」。
- 工具呼叫有三種顯示：跳過、濃縮（一行，只說用了哪支工具、成功與否）、完整。預設濃縮，用 `--tools skip|brief|full` 設定。

## llm

- 對收請求的 llm 發請求的例子：`X agent llm set $AOS_HOME/bin/aos req /abs/L llm call fast`。在殼裡這樣打，殼會先把 `$AOS_HOME` 換掉，記下的是換過的路徑；要記下沒換的樣子，寫成 `'$AOS_HOME/bin/aos'`。
- `X agent llm` 印的是沒換的樣子，照 aos規範/base/req 細項的「帶 $ 的字」印。
- llm 叫不起來（見 aos規範/base/req 的「叫不起來與跑了失敗」）算主線的沒問成。
- 接 llm kernel 時沒有人替 agent 補 `--from`：要帶就寫在 `llm set` 那行。
- `<路徑>` 是 unix 路徑卻是相對路徑時：返回碼非 0，stdout 用英文說明，並提醒改用絕對路徑（例如 `$(realpath x)`）。

## 沒問成時的 ask

stdout 的原因寫 `llm failed` 或 `blocked`，後面接原因原樣，幾行都可以。

## tools

`add [--] <target> [argv...]`：

- `add` 自己有旗標：要帶 argv，就在 target 前面寫 `--`；不帶 argv 可以不寫。
- 帶了 argv、target 是檔的：讀描述是跑 `<target> [argv...] tooldef`，agent 加的 `tooldef` 接在登記的 argv 後面。target 是資料夾的照舊讀它的 `tooldef.json`。
- target 要合 tooldef 介面，而且要跑得動（可執行檔，或照 aos規範/base 的「檔名與找法」找得到 exec 的 metatable 的資料夾），否則加不進去。
- `<target>` 只收絕對路徑，或 aos規範/base/req 的「帶 $ 的字」裡會換的字：是 unix 路徑卻是相對路徑時，返回碼非 0，stdout 用英文說明並提醒改用絕對路徑（例如 `$(realpath x)`）。
- 送給模型的說明預設照 tooldef 的 description 原樣；`--desc TEXT` 改用加的人自己寫的，不信任那支工具的說明時用。

## 被停時的 ask

stdout 例如：

```
agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
42
```
