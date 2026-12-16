這份是 agent 規範的支線「發話者 --from」：說話的人自己報這句話是誰說的，記在哪、怎麼帶。

# agent：發話者 --from

← [agent](readme.md)

「絕對路徑怎麼認」見 aos規範/proc；env 過不了請求見 aos規範/base/req 的「請求過去的只有 argv 與 stdin」。say、ask、chat、listen、history、`AOS_AGENT_SELF` 見主線；`received`、`before_received`、事件 JSON 的 `"agent"` 見支線 [hook.md](hook.md)；`"round"` 見支線 [park.md](park.md)。下面的 X 是一隻 agent 的根基。

## --from

say、ask、chat 可加 `--from <根基>`：自己報這句話是誰說的，不驗。只收絕對路徑，照 aos規範/proc 的「絕對路徑怎麼認」認。chat 的 `--from` 套在它讀的每一句。

say、ask 的回答照舊順著這次呼叫（與之後的 `listen <id>`）回去，不靠 from。from 是讓看的人、要另外回覆（例如寄信）的人知道是誰說的。

## 沒寫就沒有 from

沒寫 `--from` 就沒有 from：收話的 agent 不補，發請求的那一方也不替人補。要讓對方知道是誰說的，自己寫 `--from`。沒寫的，收話的一方就當沒有 from，不算錯。

- env 過不了請求，收話的 agent 看不到發話那一方的 env。
- agent 的工具（env 有 `AOS_AGENT_SELF`）對別隻說話時，要帶就自己寫 `--from "$AOS_AGENT_SELF"`。
- hook、llm、人的殼沒有 `AOS_AGENT_SELF`；hook 要帶，就從事件 JSON 的 `"agent"` 拿，自己寫 `--from`。

## from 記在哪

- history 那一則的 `"from"`：`history ls -j`、呼叫 llm 時 history 裡的那一則也帶。
- `received` 與 `before_received` 事件 JSON 的 `"from"`。
- 呼叫 llm 時 `"round"` 那一項的 `"from"`。

沒有 from 就沒有這一欄；llm 用不到就不理。`history ls` 在角色後面多印 from。
