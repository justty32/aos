這份是 agent 規範的支線「接上 ext」：agent 照擴充通用規範用兩級 `ext`，X 這一級帶哪些平級領域，agent 這一級帶哪些擴充。

# agent：接上 ext

← [agent](readme.md)

`ext`、`ls`、`add`、`rm`、本體裡的清單見 aos規範/base/ext；「物件具備領域」見 aos規範/base；帶上 kernel 見 aos規範/proc/kernel 的 as-kernel；llm 見主線。下面的 X 是一隻 agent 的根基。

## 兩級 ext

agent 照 aos規範/base/ext 接上 `ext`，兩級：

- `X ext ls`、`X ext add <名字>`、`X ext rm <名字>`：X 這個根基帶了哪些平級的領域，例如 agent 本身、照它實際做的事算上的領域、帶了 kernel 領域時的 kernel。
- `X agent ext ls`、`X agent ext add <名字>`、`X agent ext rm <名字>`：agent 自己的擴充。

## X 這一級能帶上、拿掉的

跑著時帶上、拿掉什麼都隨它自己，例如 kernel（見 aos規範/proc/kernel 的 as-kernel）、llm（見 aos規範/llm/kernel 的 as-llm）、eca、wca。只有 agent 本身拿不掉，返回碼非 0：agent 就是這個本體。

帶上、拿掉是它自己的宣告。收不收那個領域的字（例如 `X eca …`）看宣告；真的有沒有那個領域，還是以實際為準。宣告跟它實際做不做得到合不合，沒人檢查；信不信由看的那方，做不到的風險自己承擔（見 aos規範/base 的「物件具備領域」）。

## agent 這一級的擴充

帶上之後，下一個呼叫起就算；拿掉之後，下一個呼叫起就不算，正在做的那一次照樣做完（例如正在壓的摘要、正在跑的外面叫的工具、正在問的 llm）。

拿掉時連帶做什麼，由那個擴充的規範寫。
