這份是 agent 的擴充 llm-self 的規範：agent 叫 llm 時，env 也給 `AOS_AGENT_SELF` 與 `AOS_KERNEL`。

# llm-self：擴充 llm-self

← [agent](../readme.md)

llm-self 只當 agent 的擴充存在。帶了它，agent 跑 llm 時 env 多兩個變數，跟它的工具拿到的一樣，llm 那支程式就找得到這隻 agent 與管它的 kernel。

要寫 llm 程式、要它回頭找 agent 的人要讀。

## 主線

`ext`、原始碼夾的 meta 見 aos規範/base/ext；`AOS_KERNEL` 見 aos規範/proc/kernel。跑 llm、叫工具、`AOS_AGENT_SELF`、`--from` 見 aos規範/agent。下面的 X 是一隻 agent 的根基。

### 誰能帶 llm-self

一隻 agent 的 agent 這一級能帶 llm-self（`X agent ext`），沒有別的前提。

### llm-self 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `llm-self`。
- 跑著時 `X agent ext add llm-self` 當場帶上，下一次跑 llm 起就給。
- `X agent ext rm llm-self` 當場拿掉，下一次跑 llm 起就不給；正在問的那一次照樣做完。沒有要收的東西。

### llm-self 的東西在哪

沒有要存的東西，不收請求。

### X 停與再起時的 llm-self

沒有要接著的：帶著就照樣給。

### 叫 llm 時的 env

agent 跑 llm 時，env 也多：

- `AOS_AGENT_SELF`：這隻的根基（絕對路徑），跟叫工具時給的是同一個。
- `AOS_KERNEL`：管它的 kernel 的根基；它自己帶了 kernel 這個領域時就是它自己。跟它的工具拿到的是同一個；沒有 kernel 管它時不給。

### llm 發話時自己帶 from

所以 llm 那支程式有 `AOS_AGENT_SELF`；它發出的 say、ask、chat 要帶 from，就自己寫 `--from`：沒寫就沒有，沒有人替它補。
