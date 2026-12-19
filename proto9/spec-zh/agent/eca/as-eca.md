這份是 eca 規範的支線「as-eca」：agent 的 X 這一級怎樣算帶了 eca、eca 的東西在哪、宣告一次呼叫的成本、被停時怎樣、eca 這一級帶哪些擴充。

# eca：as-eca

← [eca](readme.md)

`ext`、清單、「原始碼夾裡怎麼寫」「清單是登記」見 aos規範/base/ext；被停、「被停時還在等的」「停時沒答完的話」「X 這一級能帶上、拿掉的」「原始碼帶哪些擴充」見 aos規範/agent。CLI 轉接、open、close、「畫面開著時擋掉」「畫面不在了」見主線。下面的 X 是那隻 agent 的根基，S 是它的原始碼。

## 哪一隻是 eca

一隻 agent 的 X 這一級帶 eca。算不算 eca 由它自己宣告：清單寫了 eca 就算，沒寫就不算。收不收 `X eca …` 看宣告；真的有沒有 eca 領域，還是以實際為準（見 aos規範/base 的「物件具備領域」）。不檢查 llm（`X agent llm` 印的那個）是不是 CLI 轉接；不是的話 eca 的功能可能用不了，風險自己承擔（見 aos規範/agent 的「X 這一級能帶上、拿掉的」）。

- 要它起來就是 eca，就把 eca 寫進原始碼夾的最上層清單（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），跟 agent 同一套。
- 跑著時也可以 `X ext add eca`、`X ext rm eca`。
- 畫面開著時 `X ext rm eca`：畫面不關，拿掉只是改宣告。返回碼 0，stdout 多一行英文提醒，說畫面還開著、怎麼關。之後 `X eca close` 跟沒宣告 eca 時的 `X eca …` 一樣返回碼非 0；畫面在 agent 停的時候關（見「eca 被停」），或先 `X ext add eca` 再 `X eca close`。
- 跑著時 `llm set` 換成不是 CLI 轉接的：還是 eca，`X/eca/` 留著，功能可能失效。
- 對沒宣告 eca 的 agent 叫 `X eca …`，返回碼非 0；llm 是 CLI 轉接也一樣。

## eca 的東西在哪

- 收請求：只在 X，字以 `eca` 開頭。沒有 `X/eca/.sock`。
- `X/eca/.exec`：`aos exec X eca …` 跑的那支附的程式。`open -a` 它在叫的人這邊做，eca 別的字它原樣轉成對 X 的請求，`help` 除外（它自己答）；見主線「open -a」。
- `X/eca` 是 X 的 eca 面向夾，所以 `aos exec X/eca …` 跟 `aos exec X eca …` 是同一個呼叫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。`X ext rm eca` 之後 `X/eca/.exec` 留著；它先問 X，X 拒絕。
- `X/eca/usage.jsonl`：見支線 [ledger.md](ledger.md)。
- `X/eca/steps/`：見支線 [events.md](events.md)。
- `X/eca/guard/`：見支線 [guard.md](guard.md)。

## eca 宣告一次呼叫的成本

X 的宣告（`X/.decl/`，見 aos規範/base/decl 的「跑著的物件怎麼寫」）在可能起 CLI 的呼叫上帶 `"cost"`（見 aos規範/base/cost 的「一條成本」）。種類 `slot` 是這次呼叫佔 eca kernel 幾個名額（見 aos規範/agent/eca/kernel）。有沒有 `AOS_ECA_KERNEL` 都這樣宣告。

- `req eca open`：`{"slot": 1, "mem": null}`：畫面裡的 CLI 跑著時佔一個名額；記憶體不說多少。它的 `"exit"` 把 1 寫成 `not opened: no screen for this llm, a model call running without it, or no slot free`。
- 在 eca 上，`req agent say` 與 `req agent ask`：`{"slot": [0, 1], "sec": [0, <llm 的上限>]}`：一輪可能起 CLI（那時佔一個名額），也可能不用它就答；秒數在 llm 的上限內（見支線 [timeout.md](timeout.md)）。

## eca 被停

eca 被停（見 aos規範/agent 的「被停時還在等的」那幾種：`ctl stop`，或被 kernel 收掉時讓它自己停）時，畫面開著就跟著關：做法同主線的 close，對話保留。

- 正在回答時照樣停、照樣關，不照 close 拒絕。那一輪照 aos規範/agent 的「停時沒答完的話」：留著，再起後跟下一句一起送。
- 它的 CLI 跟著結束，所以它們佔著的 eca kernel 名額自己會還；不用告訴 eca kernel（見 aos規範/agent/eca/kernel 的「名額佔多久」）。
- 再起時不自動開畫面，要畫面自己 open。
- 畫面開著時照「畫面開著時擋掉」擋下而停著的輪：再起時畫面不在，照「畫面不在了」自動重跑；畫面還在（停的時候沒關成，例如被 SIGKILL 收掉），照「畫面不在了」等畫面不在了再重跑。

## 帶哪些 eca 的擴充

eca 那一級照 aos規範/base/ext 接上 ext：`X eca ext ls`、`X eca ext add <名字>`、`X eca ext rm <名字>` 看、當場帶上、當場拿掉 eca 自己的擴充。帶上、拿掉時連帶做什麼，由那個擴充的規範寫。

- 一開始帶哪些，寫在 eca 那一級自己的 meta：預設 `S/eca/meta.json`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）；列了的才帶，沒列的不帶；例外是跑 Claude Code 的 eca 的 claude（見 aos規範/agent/eca/claude 的「跑 Claude Code 的 eca 預設帶 claude」）。agent 的擴充寫在 agent 那一級的（見 aos規範/agent 的「原始碼帶哪些擴充」）。
- 要它起來就帶 eca，寫進最上層清單；是不是 eca 照它自己的宣告（見「哪一隻是 eca」）。
