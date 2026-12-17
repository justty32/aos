這份是 agent 的子領域 wca 的規範：一隻腦在網頁聊天頁面上的 agent，把 webchat proc 上的一段對話當 llm 用。

# wca：wca 規範

← [agent](../readme.md)

wca（webchat agent）問模型，就是往一隻 webchat proc（W）上自己的那一段對話送一句、等頁面答完。wca 的領域名是 `wca`，只在 X 收請求（字以 `wca` 開頭），自己的東西放 `X/wca/` 底下。

agent 規範每一條在 wca 上照舊，不換讀法；只有返回碼 6 時自己壓再重跑，是 agent「不自動重試」的例外（見支線 long）。這份只加 wca 自己的。

- agent 該做的（收話、記 history、狀態、hook、信、timer、叫工具）都在 aos 這邊做，頁面只負責一輪出字。
- 前文留在頁面那邊、aos 看不到頁面記得的全部，是 wca 接受的前提。
- wca 不是 eca：沒有畫面、沒有 CLI。頁面叫不到 aos 的工具，工具由轉接把頁面回的字讀成 calls。

主線是 webchat 轉接與對上頁面上的那一段對話；支線有 as-wca、太長、轉接的返回碼、不管的與沒有的。

要把網頁聊天頁面接成 agent 的人要讀。

## 由來

有的模型只在網頁聊天頁面上用得到。wca 把頁面上的一段對話當 agent 的模型用：對話、工具、信、timer 照舊在 aos 這邊，頁面只負責出字。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | webchat 轉接（模型、報名字、不收圖）、`AOS_AGENT_SELF`、工具 |
| 主線 | [main-session.md](main-session.md) | 對上那一段對話：只送新的、換一段、整段貼、`wca session`、`wca new`、舊的不留 |
| 支線 | [as-wca.md](as-wca.md) | as-wca：哪一隻是 wca、東西在哪、被停時、帶哪些擴充 |
| 支線 | [long.md](long.md) | 太長：強制壓、強制截斷前面的 |
| 支線 | [exit.md](exit.md) | 轉接的返回碼 |
| 支線 | [scope.md](scope.md) | 不管的與沒有的 |
| 實作 | [impl.md](impl.md) | 規範不要求：貼上去的版面、工具的說明與叫法怎麼讀、那句提醒、壓與截的英文字 |

會跑的：沒有。實作在夾外，是 `proto9/experiments/agent-1207` 的 wca（webchat-llm 等）。
