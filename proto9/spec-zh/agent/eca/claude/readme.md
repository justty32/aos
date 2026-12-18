這份是 eca 的擴充 claude 的規範：CLI 是 Claude Code 的 eca，哪些 aos 的職責交給 Claude Code 自己的功能做，aos 怎麼還是作主。

# claude：擴充 claude

← [eca](../readme.md)

claude 只當 eca 的擴充存在。帶了它的 eca 宣告自己的 CLI 是 Claude Code。Claude Code 自己有記憶、skill、hook、壓縮、session 之間傳訊、目標與排程；這份把每一樣跟 aos 的職責對上：交給它做、兩邊接起來，還是照舊用 aos 的。

主線是當擴充的幾件事、誰管什麼（aos 管宣告、CLI 管做，不動使用者自己的設定，交出去的放本體，做不到時要說，agent 之間照舊走 aos）與職責一覽。支線一樣一份：記憶、skill、hook、壓縮、對話、留在 aos 的。

Claude Code 的功能怎麼用照它自己的文件；這份只寫 aos 這邊的規則。要拿 Claude Code 當 eca 的 CLI 的人，與做 CLI 轉接的人要讀。

## 由來

eca 把 CLI 當模型用，agent 的規則照舊。Claude Code 自己也會記事、壓對話、掛 hook、跟別的 session 說話：同一件事兩邊各做一次，或兩邊都以為對方做了。這份一樣一樣講定誰做；交出去的也留在 agent 自己的夾裡，換別的 CLI 時帶得走。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、跑 Claude Code 的預設帶、帶上與拿掉、這一級的項目、東西在哪、停與再起）、誰管什麼、職責一覽 |
| 支線 | [memory.md](memory.md) | 記憶：專案的指示不管、system 接在後面、預設關掉自動記憶、`memory` 項目 |
| 支線 | [skills.md](skills.md) | skill：工具照舊經 aos-mcp、skill 由原始碼帶、做成工具還是 skill、怎麼叫 |
| 支線 | [hook.md](hook.md) | hook：CLI 自己的工具用 CLI 的 hook 擋、沒有人能批准的那一步、CLI 的三件事轉成 aos 事件 |
| 支線 | [compact.md](compact.md) | 壓縮：CLI 自己會壓、`compact` 項目（預設帶著）、畫面開著時、失敗、自動壓、壓完要補的；細項在檔尾 |
| 支線 | [session.md](session.md) | 對話：內容在 CLI 那邊、接不上時換一段、人在畫面上換了對話；細項在檔尾 |
| 支線 | [keep.md](keep.md) | 留在 aos 的：信、收件口、subagent 與 agent team、goal、定時 |
| 實作 | [impl.md](impl.md) | 規範不要求：標準的轉接替每一條用了 Claude Code 的哪些旗標、設定、env 與 hook 事件 |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent/eca` 的 eca-llm（`claude` 那一支）與它掛的 hook。
