這份是 eca 規範的主線：eca 的 llm 是 CLI 轉接，畫面會在同一個對話裡跑同一個 CLI。

# eca：主線

← [eca](readme.md)

llm 的「stdin」、「stdout」和「返回碼」見 aos規範/llm。`"media"` 和「不准偷偷丟掉圖」見 aos規範/llm 的 media 支線。say、ask、history、status、`ctl cancel`、叫 llm 失敗、`AOS_AGENT_SELF`、`X agent tools`、`before_tool`、`tool` 見 aos規範/agent。`X agent compact` 見 aos規範/agent/compact。llm-self 見 aos規範/agent/llm-self。`X agent tools call` 見 aos規範/agent/tools-call。aos-mcp 見 aos規範/agent/aos-mcp。信箱見 aos規範/agent/mail。畫面、open、close 和「畫面不在了」見 [main-screen.md](main-screen.md)。哪個 agent 算 eca，見支線 [as-eca.md](as-eca.md)。接下來，X 是一個 eca 的根基。

## CLI 轉接

eca 的 llm（`X agent llm` 印出的那個）是 CLI 轉接：照 aos規範/llm 的「stdin」、「stdout」和「返回碼」來叫它。它把這次呼叫交給 CLI（例如 Claude Code），等 CLI 跑完才回覆。

- CLI 自己叫工具，所以回覆不帶工具呼叫；文字是 CLI 這次的最後回答。
- 要用 stdin 的 tools 裡的工具，CLI 會透過 aos-mcp 叫，aos-mcp 再透過 `X agent tools call` 叫。
- 如果 env 裡有 `AOS_ECA_KERNEL`，轉接每次起 CLI 前都要跟 eca kernel 拿一個名額，等那個 CLI 結束才放掉：不論是一輪的 CLI 回合、compact 呼叫，還是同一次呼叫裡再起的 CLI（見 aos規範/agent/eca/kernel）。沒拿到名額（被拒絕、被丟掉、eca kernel 正在停或連不上）就不起 CLI：這次叫 llm 算失敗，返回碼不是 0，也不是 3，stdout 印出 `no eca slot:` 和原因。沒有這個變數就不去要名額。

### CLI 轉接收圖

eca agent 只有帶 image 擴充才會收到圖（見 aos規範/agent/image）。這輪的訊息帶有 `"media"` 時，把每張圖的路徑寫在帶這張圖的訊息後面，一張圖一行（附上 mime 和原本的檔名）。CLI 用自己的讀檔工具讀圖。只有圖、沒有文字的訊息也要交給 CLI。每行怎麼寫、哪些 CLI 收圖，由實作決定。

- 把訊息交給 CLI 前，先確認每張圖都讀得到。只要有一張讀不到，或這種 CLI 不收圖，就照 aos規範/llm 的「不准偷偷丟掉圖」，什麼都不交給 CLI：返回碼是 2，stdout 用英文說明是哪則訊息、哪張圖，還有原因。
- 這項檢查要在檢查畫面有沒有開之前做：檢查沒過不算「畫面開著時擋掉」，「畫面不在了」也不會自動再跑這輪。檢查過了，畫面關著就照前面說的把訊息交給 CLI；畫面開著就照「畫面開著時擋掉」。
- 只交這輪訊息帶的圖，不交 history 裡先前的圖（CLI 還在同一個對話裡）。同一輪再跑時會再寫一次這些圖的路徑，所以 CLI 可能會讀兩次。
- 轉接在起 CLI 或開畫面時，要讓 CLI 有權限讀放圖的資料夾；怎麼做由實作決定。如果 CLI 拿到路徑卻沒讀圖，轉接能發現的話，就回傳不是 0 也不是 3 的返回碼；發現不了就不管。

## 同一個對話

畫面跑的是同一個 CLI，跟透過 llm 叫 CLI 用的是同一個對話。畫面關著時，訊息還是要回答（say 和 ask 照 agent 的規範）。

- 對話怎麼共用、轉接怎麼對上 history，由實作決定。
- 如果還沒有對話就先跑了 open，畫面裡的對話算不算同一個，由實作決定。從第一輪透過 llm 跑的對話開始，才保證是同一個。

### 畫面開著時擋掉

畫面開著時，透過 llm 的呼叫會立刻被擋掉，不會另起 CLI：回傳不是 0 也不是 3 的返回碼（見 aos規範/llm 的「返回碼」），在 stdout 用一句英文說畫面開著。對 agent 來說，這次叫 llm 失敗了：這輪停下來，訊息留下。信照樣進信箱。

- 只要 open 印出的 screen xxx 還在，畫面就算開著。有沒有人接上都沒差。
- eca 擴充可以照自己的規範，先把訊息送進開著的畫面。只有送不進去時，才照這條擋掉呼叫。

## 中途接進正在跑的一輪

一輪的呼叫沒用畫面、正在跑時，這段時間用 say 送來的訊息可以接進這次呼叫：轉接把訊息交給 CLI，CLI 在下次向模型發請求前，把訊息收進同一個回合。這就是 aos規範/agent 的「一輪收幾句」：對 CLI 轉接來說，CLI 下次向模型發請求，就是下一次叫模型。

- 只有用 say 送出時沒帶 `--queue`、沒帶圖，而且不是以 `/` 開頭的訊息才能接進來。`ctl retry` 放回去的一輪不收任何新訊息；`ctl pause` 還在等著生效時用 say 送來的也不收（在那之前已經交給 CLI 的，還是照接下來的規則收進去）。
- 要等 CLI 真的收進去才算收到，不是交過去就算。從那時起，它就跟兩次叫模型之間收進來的訊息一樣，算在這輪裡：跟這輪共用同一個回答，取消這輪會一起丟掉它，叫 llm 失敗則會把它跟這輪一起留下。
- CLI 沒收進去的訊息會等到下一輪再一起處理。同一則訊息不會回答兩次。
- 已經交給 CLI 的訊息不能收回，就算 CLI 還沒收進去也一樣。`ask` 的 `-t` 到時也不會撤回這則訊息：`ask` 回傳返回碼 3，跟訊息已經收進去時一樣。對這則訊息下 `ctl cancel <id>`，會跟其他還沒收進去的訊息一樣被拒絕（返回碼不是 0，什麼都不變），所以擋不住 CLI 把它收進去。
- 如果 CLI 在同一次呼叫裡另開一個回合回答某則訊息，轉接還是只回覆一次：把回答照順序放在一起，用量加總。
- `before_received` 照常跑。不會再問 `before_llm`：沒有另外叫一次模型。
- 哪些 CLI 能這樣做、怎麼做，由實作決定。用其他 CLI 時，訊息會等到下一輪。

## 不管的三樣

這三樣不管：

- 人在畫面上打的東西：這不算一輪，status、history 和事件都不會反映這些內容。例外是，擴充把一輪的訊息送進畫面後（見「畫面開著時擋掉」），如果有人在畫面裡停掉 CLI 正在回答這輪的回合，這輪就結束，跟用 `ctl cancel` 一樣丟掉這輪。
- CLI 自己的工具（例如 Bash、Write）：這些工具不走 agent，不檢查參數，也不會觸發 `before_tool` 和 `tool`。要擋這些工具，就用 CLI 自己的 hook；eca 自己的 guard 會擋住 Bash 的三種疏漏（guard）。
- CLI 改了自己的對話（例如自行壓縮，或有人打了 `/clear` 或 `/compact`）：history 不會跟著變。

## history rm、set、summarize 拒絕

CLI 保管 eca 的對話，aos 不會去改。在 eca 上，`X agent history rm`、`set` 和 `summarize` 不管收到什麼參數和 stdin，都不會改任何東西：返回碼是 2，stdout 用一行英文說明為什麼拒絕、什麼都沒改，以及可以改用什麼。`ls` 和 `append` 跟在其他 agent 上一樣。

- 每個宣告成 eca 的 agent 都照這條，不管 llm 跑的是哪個 CLI，就算 llm 現在不是 CLI 轉接也一樣。跑 CLI 轉接但沒宣告成 eca 的 agent 不算 eca，不會被拒絕。
- `X agent compact` 和 `ctl cancel` 還是跟在其他 agent 上一樣會改 history：compact 用摘要換掉較早的紀錄，`ctl cancel` 會丟掉不要的那一輪。

## 轉接靠 AOS_AGENT_SELF

CLI 轉接從 env 裡的 `AOS_AGENT_SELF` 知道自己是替哪個 agent 做事（這個變數由 llm-self 擴充提供）。
