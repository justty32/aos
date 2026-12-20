這份是 eca 規範的「as-eca」支線：在 X 這一級宣告 eca、它的檔、停，以及 eca 這一級的擴充。

# eca: as-eca

← [eca](readme.md)

`ext`、清單、「原始碼夾裡怎麼寫」、「清單是登記」：見 aos規範/base/ext。被停、「被停時還在等的」、「停時沒答完的話」、「X 這一級能帶上、拿掉的」、「原始碼帶哪些擴充」：見 aos規範/agent。CLI adapter、open、close、「畫面開著時擋掉」、「畫面不在了」：見主線。下面的 X 是那隻 agent 的根基，S 是它的原始碼。

## 哪隻 agent 是 eca

agent 在 X 這一級帶 eca，靠宣告：清單裡寫了 eca 就是 eca，沒寫就不是。宣告決定 `X eca …` 收不收；X 到底有沒有 eca 領域，還是看它實際的行為（見 aos規範/base 的「物件具備領域」）。沒有人檢查它的 llm（`X agent llm` 印出來的）是不是 CLI adapter。不是的話，eca 的功能可能會壞；這個風險由 agent 自己扛（見 aos規範/agent 的「X 這一級能帶上、拿掉的」）。

- 要一起頭就是 eca，就把 eca 寫進原始碼夾最上層的清單（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），跟 agent 一樣。
- 跑著的時候，也可以用 `X ext add eca` 和 `X ext rm eca`。
- 用 `X ext rm eca` 拿掉 eca，只改宣告，不會關掉開著的畫面。返回 0，並在 stdout 多印一行英文，說畫面還開著，以及怎麼關。拿掉之後，`X eca close` 會失敗，跟沒宣告 eca 時每個 `X eca …` 一樣。畫面會在 agent 停的時候關（見「eca 被停」），或是用 `X ext add eca` 把 eca 加回來後，再叫 `X eca close`。
- 用 `llm set` 把 llm 換成不是 CLI adapter 的，不會拿掉 eca 或 `X/eca/`；功能可能會不能用。
- 沒有宣告 eca 的 agent，`X eca …` 返回非 0，就算它的 llm 是 CLI adapter 也一樣。

## eca 的東西放哪

- 請求：只送到 X，字以 `eca` 開頭。沒有 `X/eca/.sock`。
- `X/eca/.exec`：`aos exec X eca …` 跑的內附程式。它在叫的人這邊處理 `open -a`。其他 eca 的字原封不動變成給 X 的請求，只有 `help` 例外，那是它自己答；見主線的「open -a」。
- `X/eca` 是 X 的 eca 面向夾，所以 `aos exec X/eca …` 跟 `aos exec X eca …` 是同一個呼叫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。`X ext rm eca` 之後，`X/eca/.exec` 還在；它先問 X，X 會拒絕。
- `X/eca/usage.jsonl`：見支線 [ledger.md](ledger.md)。
- `X/eca/steps/`：見支線 [events.md](events.md)。
- `X/eca/guard/`：見支線 [guard.md](guard.md)。

## eca 被停

eca 被停的時候（情況見 aos規範/agent 的「被停時還在等的」：`ctl stop`，或 kernel 讓它自己停、再殺它），開著的畫面要關，做法跟主線的 close 一樣。對話留著。

- 就算正在答也要停、要關；close 的拒絕在這裡不適用。那一輪照 aos規範/agent 的「停時沒答完的話」留著，再起後隨下一則訊息送出。
- 它的 CLI 跟著結束，所以它們佔的 eca kernel 名額會自己回來；不用通知 eca kernel（見 aos規範/agent/eca/kernel 的「名額佔多久」）。
- 再起時不要自動開畫面；要自己用 open。
- 因「畫面開著時擋掉」而停下的輪，再起時如果畫面不在了，就照「畫面不在了」自動重跑。如果畫面還在（例如 eca 被 SIGKILL 殺掉，沒來得及關），就等到畫面不在了，再照那一條重跑。

## 原始碼帶哪些擴充

eca 這一級照 aos規範/base/ext 用 ext：`X eca ext ls`、`X eca ext add <name>`、`X eca ext rm <name>` 分別列出、加上、拿掉它的擴充。每個擴充的規範會寫加上或拿掉時還會發生什麼事。

- eca 這一級的 meta 列出一開始就要帶的擴充：預設是 `S/eca/meta.json`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）。只帶列出的擴充，只有跑 Claude Code 的 eca 上的 claude 例外（見 aos規範/agent/eca/claude 的「跑 Claude Code 的 eca 預設帶 claude」）。agent 這一級列的是 agent 的擴充（見 aos規範/agent 的「原始碼帶哪些擴充」）。
- 要一起頭就帶 eca，就把它放進最上層的清單；eca 是一個宣告（見「哪隻 agent 是 eca」）。
