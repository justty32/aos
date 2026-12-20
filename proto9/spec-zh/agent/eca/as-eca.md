這份是 eca 規範的「as-eca」支線：在 X 這一級宣告 eca、它的檔、它宣告一次呼叫的成本、被停，以及 eca 這一級的擴充。

# eca：as-eca

← [eca](readme.md)

`ext`、清單、「原始碼夾裡怎麼寫」和「清單是登記」：見 aos規範/base/ext。被停、「被停時還在等的」、「停時沒答完的話」、「X 這一級能帶上、拿掉的」和「原始碼帶哪些擴充」：見 aos規範/agent。CLI adapter、open、close、「畫面開著時擋掉」和「畫面不在了」：見主線。下面的 X 是那隻 agent 的根基，S 是它的原始碼。

## 哪一隻是 eca

agent 在 X 這一級帶 eca 是靠宣告：清單裡寫了 eca 就是 eca，沒寫就不是。宣告決定 `X eca …` 收不收；X 是不是真的有 eca 領域，還是看它實際的行為（見 aos規範/base 的「物件具備領域」）。沒人檢查它的 llm（`X agent llm` 印出來的）是不是 CLI adapter。如果不是，eca 的功能可能會壞；這個風險由 agent 自己承擔（見 aos規範/agent 的「X 這一級能帶上、拿掉的」）。

- 要一起頭就是 eca，就把 eca 寫進原始碼夾最上層的清單（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），跟 agent 一樣。
- 跑著的時候，也可以用 `X ext add eca` 和 `X ext rm eca`。
- 用 `X ext rm eca` 拿掉 eca，只改宣告，不會關掉已開的畫面。返回 0，並在 stdout 多印一行英文，說畫面還開著，以及怎麼關。拿掉之後，`X eca close` 就像每個打在沒宣告 eca 上的 `X eca …` 一樣失敗。畫面會在 agent 停的時候關掉（見「eca 被停」），或是用 `X ext add eca` 把 eca 加回來之後，再叫 `X eca close`。
- 用 `llm set` 把 llm 換成不是 CLI adapter 的，不會拿掉 eca 或 `X/eca/`；功能可能會失靈。
- 沒有 eca 宣告的 agent，就算它的 llm 是 CLI adapter，`X eca …` 也返回非 0。

## eca 的東西在哪

- 請求：只打在 X，字以 `eca` 開頭。沒有 `X/eca/.sock`。
- `X/eca/.exec`：`aos exec X eca …` 跑的內建程式。`open -a` 在叫的人這邊由它處理。其他 eca 的字原樣變成給 X 的請求，只有 `help` 例外，它自己答；見主線的「open -a」。
- `X/eca` 是 X 的 eca 面夾，所以 `aos exec X/eca …` 跟 `aos exec X eca …` 是同一個呼叫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。`X ext rm eca` 之後，`X/eca/.exec` 還在；它先問 X，X 會拒絕。
- `X/eca/usage.jsonl`：見支線 [ledger.md](ledger.md)。
- `X/eca/steps/`：見支線 [events.md](events.md)。
- `X/eca/guard/`：見支線 [guard.md](guard.md)。

## eca 宣告一次呼叫的成本

X 的 `.cost`（見 aos規範/base/cost 的「成本表」和「一條成本」）給可能起一個 CLI 的呼叫定成本。種類 `slot` 是這個呼叫佔 eca kernel 幾個名額（見 aos規範/agent/eca/kernel）。有沒有 `AOS_ECA_KERNEL` 都照樣宣告。

- `req eca open`：`{"slot": 1, "mem": null}`：畫面的 CLI 跑著的時候佔一個名額；記憶體不說。它的 `"exit"` 給 1，意思是 `not opened: no screen for this llm, a model call running without it, or no slot free`。
- 在 eca 上，`req agent say` 和 `req agent ask`：`{"slot": [0, 1], "sec": [0, <the llm time limit>]}`：一輪可能起 CLI，那就佔一個名額；也可能不靠它就答了，都在 llm 的時間上限內（單位秒，見支線 [timeout.md](timeout.md)）。

## eca 被停

eca 停的時候（情況見 aos規範/agent 的「被停時還在等的」：`ctl stop`，或 kernel 讓它自己停、再不停就殺掉），要把開著的畫面關掉，做法跟主線的 close 一樣。對話留著。

- 就算正在答也要停、要關；close 的拒絕在這裡不適用。那一輪照 aos規範/agent 的「停時沒答完的話」留著，等再起後跟下一則訊息一起送。
- 它的 CLI 跟著它結束，所以佔著的 eca kernel 名額會自己回來；不用通知 eca kernel（見 aos規範/agent/eca/kernel 的「名額佔多久」）。
- 再起時不要自動開畫面；要自己用 open。
- 因「畫面開著時擋掉」而停下的輪，再起時如果畫面不在了，就照「畫面不在了」自動重跑。如果畫面還在（例如 eca 被 SIGKILL 殺掉，沒來得及關），就等到畫面不在了，再照那一條重跑。

## 帶哪些 eca 的擴充

eca 這一級照 aos規範/base/ext 用 ext：`X eca ext ls`、`X eca ext add <name>` 和 `X eca ext rm <name>` 分別列出、加上、拿掉它的擴充。每個擴充的規範會說加上或拿掉時還會發生什麼事。

- eca 這一級的 meta 列出一開始就要帶的擴充：預設是 `S/eca/meta.json`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）。只帶列出來的擴充，唯一例外是跑 Claude Code 的 eca 上的 claude（見 aos規範/agent/eca/claude 的「跑 Claude Code 的 eca 預設帶 claude」）。agent 這一級列 agent 的擴充（見 aos規範/agent 的「原始碼帶哪些擴充」）。
- 要一起頭就帶 eca，就把它放進最上層的清單；eca 是一個宣告（見「哪一隻是 eca」）。
