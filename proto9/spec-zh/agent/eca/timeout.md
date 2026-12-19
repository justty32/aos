這份是 eca 規範的支線「llm 的上限」：CLI 轉接問一次有自己比較長的預設上限。

# eca：llm 的上限

← [eca](readme.md)

「llm timeout」「到了上限」「再送時的提醒」「別人問模型也用這個上限」、沒問成見 aos規範/agent；擴充 compact 見 aos規範/agent/compact。CLI 轉接見主線；哪一隻是 eca 見支線 [as-eca.md](as-eca.md)。

## CLI 轉接的上限

eca 的 llm（CLI 轉接）問一次的上限有自己的預設，比 agent 的預設長得多：CLI 在那一次裡自己做完整件事（叫工具、改檔），常常超過幾分鐘。

- 是不是 eca 照支線 [as-eca.md](as-eca.md) 的「哪一隻是 eca」（照它自己的宣告，不看 llm 是不是 CLI 轉接）。
- 要改照 aos規範/agent 的「llm timeout」（`X agent llm timeout`、`S/agent/llm-timeout`），設了的優先。
- 逾時照 aos規範/agent 的「到了上限」：連 CLI 整組殺掉、算沒問成、寫 log；再送時前面加那行提醒（見 aos規範/agent 的「再送時的提醒」）。CLI 那邊的對話裡可能已經做了一半，提醒就是叫它先查。投進開著的畫面的一輪，也停下它在畫面裡的那一輪：見 aos規範/agent/eca/eca-a2a/interrupt。
- 上限算的是整次：中途接進這一輪的話（見主線的「中途接進正在跑的一輪」）不會把它拉長。
- 一次問模型在 eca kernel 的隊伍裡等名額的時間，算在上限裡（見 aos規範/agent/eca/kernel 的「沒有空名額時」）。
- compact 寫摘要那一次也用這個上限，同 aos規範/agent 的「別人問模型也用這個上限」。
