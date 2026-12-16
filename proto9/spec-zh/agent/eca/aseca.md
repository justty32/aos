這份是 eca 規範的支線「as-eca」：agent 的 X 這一級怎樣算帶了 eca、eca 的東西在哪、被停時怎樣、eca 這一級帶哪些擴充。

# eca：as-eca

← [eca](readme.md)

`ext`、清單、「原始碼夾裡怎麼寫」「清單是登記」見 aos規範/base/ext；被停、「被停時還在等的」「停時沒答完的話」「X 這一級能帶上、拿掉的」「原始碼帶哪些擴充」見 aos規範/agent。CLI 轉接、open、close、「畫面開著時擋掉」「畫面不在了」見主線。下面的 X 是那隻 agent 的根基，S 是它的原始碼。

## 哪一隻是 eca

一隻 agent 的 X 這一級帶 eca。是不是 eca 以實際為準，不是純看清單（見 aos規範/base/ext 的「清單是登記」）：llm（`X agent llm` 印的那個）是 CLI 轉接的 agent 就算 eca，原始碼夾最上層清單沒寫 eca 也算，起來後照實際登記。

- 要它起來就是 eca，就把 eca 寫進原始碼夾的最上層清單（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），跟 agent 同一套；本體的清單是登記。
- 清單寫了 eca、llm 卻不是 CLI 轉接：不算 eca、不登記，警告一行。對不是 eca 的 agent 叫 `X eca …`，返回碼非 0。
- 跑著時不能 `X ext add eca`、`X ext rm eca`，見 aos規範/agent 的「X 這一級能帶上、拿掉的」。要它不是 eca，換掉 llm。

## eca 的東西在哪

- 收請求：只在 X，字以 `eca` 開頭。
- `X/eca/.exec`：`open -a` 跑的那支附的程式，見主線「open -a」。
- `X/eca/usage.jsonl`：見支線 [ledger.md](ledger.md)。
- `X/eca/steps/`：見支線 [events.md](events.md)。

## eca 被停

eca 被停（見 aos規範/agent 的「被停時還在等的」那幾種：`ctl stop`，或被 kernel 收掉時讓它自己停）時，畫面開著就跟著關：做法同主線的 close，連那一台 tmux 伺服器整個收掉，對話保留。

- 正在回答時照樣停、照樣關，不照 close 拒絕。那一輪照 aos規範/agent 的「停時沒答完的話」：留著，再起後跟下一句一起送。
- 再起時不自動開畫面，要畫面自己 open。
- 畫面開著時照「畫面開著時擋掉」擋下而停著的輪：再起時畫面不在，照「畫面不在了」自動重跑；畫面還在（停的時候沒關成，例如被 SIGKILL 收掉），照「畫面不在了」等畫面不在了再重跑。

## 帶哪些 eca 的擴充

eca 那一級照 aos規範/base/ext 接上 ext：`X eca ext ls`、`X eca ext add <名字>`、`X eca ext rm <名字>` 看、當場帶上、當場拿掉 eca 自己的擴充。帶上、拿掉時連帶做什麼，由那個擴充的規範寫。

- 一開始帶哪些，寫在 eca 那一級自己的 meta：預設 `S/eca/meta.json`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）；列了的才帶，沒列的不帶。agent 的擴充寫在 agent 那一級的（見 aos規範/agent 的「原始碼帶哪些擴充」）。
- 要它起來就帶 eca，寫進最上層清單；是不是 eca 以實際為準（見「哪一隻是 eca」）。
