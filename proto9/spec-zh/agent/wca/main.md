這份是 wca 規範的主線：wca 的 llm 是一支 webchat 轉接，轉接靠 `AOS_AGENT_SELF` 知道替誰做事，工具經頁面回的字叫。

# wca：主線

← [wca](readme.md)

llm 的「stdin」「stdout」「返回碼」見 aos規範/llm，`"media"` 與「不准偷偷丟掉圖」見 aos規範/llm 的支線 media；exec 見 aos規範/base；「請求過去的只有 argv 與 stdin」見 aos規範/base/req；「llm」、`llm set`、`AOS_AGENT_SELF`、`tools`、「叫工具」「agent status」、`before_tool`、`tool`、一次性的 `agent ask` 見 aos規範/agent；llm kernel 見 aos規範/llm/kernel；llm-self 見 aos規範/agent/llm-self；aos-mcp 見 aos規範/agent/aos-mcp；`goal set`、`goal clear` 見 aos規範/agent/goal。webchat proc、`send`（`--session`、`--new`、`--throwaway`、`--keep`、`--from`）、排隊、hook 見 aos規範/webchat。整段貼、換一段見 [main-session.md](main-session.md)。下面的 X 是一隻 wca 的根基，W 是它用的 webchat proc 的根基。

## webchat 轉接

wca 的 llm（`X agent llm` 印的那個）是一支 webchat 轉接（webchat-llm）：照 aos規範/llm 的「stdin」「stdout」「返回碼」被叫，把這一次交給 W 上的一段對話（webchat 的 `send`），頁面答完才回。

- `X agent llm` 印的是：轉接的路徑、W 的絕對路徑、帶的參數（`--model`、`--effort`、`-t`、`--keep`）。換 W、換模型、換思考程度，就是 `X agent llm set` 同一支轉接換參數（見 aos規範/agent 的「llm」）。
- 轉接是一支程式（agent 跑它，exec），它直接對 W 發請求，不經 llm kernel。往頁面送話的排隊由 W 管；要擋誰能用，hook 掛在 W。
- 轉接不收圖（webchat 介面是純文字）：stdin 的 history 裡有帶 `"media"` 的一則，就照 aos規範/llm 的「不准偷偷丟掉圖」不送，回返回碼 5（再試也沒用），不回 6（不觸發強制壓）。wca 用不著擴充 image（見 aos規範/agent/image）：沒帶時圖在門口就退回。

### 模型與思考程度

模型與思考程度就設在那一行：`--model <名字>`、`--effort <程度>`，值照頁面上自己的字給（思考程度在有的站是中文）。沒寫的，轉接不帶，照頁面自己的預設。

換了從下一次問模型起生效，那一次照「對不上就換一段」換一段。思考程度在一段對話中間能不能改，一律當成不能。

### 對 W 送話報名字

轉接對 W 送話一律報名字：`--from` 寫這隻 wca 的根基。所以 W 上這隻 wca 現用的那一段只有它自己會接到，W 也才會替它收舊的那一段。

## 轉接靠 AOS_AGENT_SELF

轉接從 env 的 `AOS_AGENT_SELF` 知道自己替哪隻 agent 做事（擴充 llm-self 給的），照它找到這隻 wca 對著的那一段對話（見「一隻 wca 對著一段對話」）。

### 沒有 AOS_AGENT_SELF 時

沒有 `AOS_AGENT_SELF` 時（沒帶擴充 llm-self、原始碼的一次性 `agent ask`、轉接被擺在 llm kernel 後面），轉接不知道替誰做事。擺在 llm kernel 後面時 env 過不去，見 aos規範/base/req 的「請求過去的只有 argv 與 stdin」。

- 每次都用用完就丟的送法（`send --throwaway`）、整段貼，不接著誰。
- 答完那一段由 W 刪掉；轉接帶 `--keep` 的才留（照 `send --throwaway --keep`）。
- 這是可以用的另一種做法，不是 wca 主要的。這樣用的 agent 通常不宣告 wca；宣告了還是算 wca，只是那些功能對它不能用。

## 工具

頁面叫不到 aos 的工具（走不了擴充 aos-mcp）。轉接把 stdin 的 tools 寫成一段說明，貼給頁面，約好頁面要叫工具時回一段固定格式的字。約定的格式是實作；頁面照不照約定回，不保證。

### 工具的說明什麼時候貼

整段貼的時候跟著貼。之後工具清單變了（`tools add`、`rm`，擴充 goal 的 `goal set`、`goal clear`…），不換段：轉接在下一次送的那一句前面放一份新的說明，講明前一份作廢。

### 頁面回的字怎麼讀

- 算叫工具的有兩種形狀：回覆裡有一段 `aos-calls` 圍欄；或沒有圍欄時，回覆以一行 `aos-calls`（不分大小寫）接一個 JSON 陣列結尾、讀得出來且名字都在現在的清單裡。不合這些就不算叫工具，整段是回答、不留警告；下面講的名字不在清單、讀不出來，說的是圍欄那種。
- 說明裡把這兩種都跟頁面講明，並講明只是提到、解釋、引用或舉例時不要寫成這兩種。
- 沒有那一段固定格式的字：整段是最後的回答。
- 格式讀得出來：回 `{"text", "calls"}`，calls 的 id 由轉接編。名字不在現在的清單裡的也照樣回，不由轉接擋：agent 找不到那支工具，把錯誤當這次的結果回給它，這一輪不算失敗；參數不合的照 aos規範/agent 的「叫工具」。它看得到錯在哪，可以改了再叫。
- 看得出是要叫工具、內容卻讀不出來（例如 JSON 壞了）：整段當最後的回答，並在 status 第二行之後留一行警告（見 aos規範/agent 的「agent status」）。轉接不自己再問一次。

### 叫了之後照 agent 走

之後照 agent 原樣走：驗 inputSchema、`before_tool`、執行、`tool` 事件（見 aos規範/agent 的「叫工具」）。工具的結果在下一次問模型時，轉接當成新的一句送進同一段對話（見「一隻 wca 對著一段對話」）。
